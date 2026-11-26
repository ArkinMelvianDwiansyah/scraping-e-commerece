"""Authentication, web session verification, and role-based access utilities."""
from datetime import datetime, timezone
from typing import Optional

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from aps.config.settings import settings
from aps.database.connection import get_db_session, hash_api_key
from aps.database.models import ApiKey, User, UserSession
from aps.database.security import hash_session_token

SESSION_COOKIE_NAME = "aps_session"


def _is_expired(expires_at: Optional[datetime]) -> bool:
    if expires_at is None:
        return True
    exp_utc = expires_at if expires_at.tzinfo is not None else expires_at.replace(tzinfo=timezone.utc)
    return exp_utc <= datetime.now(timezone.utc)


async def get_session_user(request: Request, session: AsyncSession) -> Optional[User]:
    """Resolve authenticated User (with Role loaded) from `aps_session` HTTPOnly cookie."""
    raw_token = request.cookies.get(SESSION_COOKIE_NAME)
    if not raw_token:
        return None

    token_h = hash_session_token(raw_token)
    stmt = (
        select(UserSession)
        .options(joinedload(UserSession.user).joinedload(User.role))
        .where(UserSession.token_hash == token_h, UserSession.is_active == True)
    )
    sess_row = (await session.execute(stmt)).scalars().first()
    if not sess_row or _is_expired(sess_row.expires_at):
        return None

    user = sess_row.user
    if not user or not user.is_active:
        return None
    return user


async def verify_api_key(
    request: Request,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
    session: AsyncSession = Depends(get_db_session),
) -> Optional[User]:
    """Verify caller identity via X-API-Key header, active web session cookie, or local dev fallback."""
    if x_api_key:
        hashed = hash_api_key(x_api_key)
        stmt = select(ApiKey).where(ApiKey.key_hash == hashed, ApiKey.is_active == True)
        key_record = (await session.execute(stmt)).scalars().first()
        if not key_record:
            raise HTTPException(
                status_code=401,
                detail={"status": "error", "message": "API Key tidak valid atau telah dinonaktifkan.", "code": "INVALID_API_KEY"},
            )
        user_stmt = (
            select(User)
            .options(joinedload(User.role))
            .where(User.id == key_record.user_id, User.is_active == True)
        )
        user = (await session.execute(user_stmt)).scalars().first()
        if not user:
            raise HTTPException(
                status_code=403,
                detail={"status": "error", "message": "Akun pengguna pemilik API Key tidak aktif.", "code": "USER_INACTIVE"},
            )
        return user

    # 2. Check logged-in Web Dashboard session cookie
    session_user = await get_session_user(request, session)
    if session_user:
        return session_user

    # 3. Local dev fallback for automated unit tests & non-cookie dev calls
    if settings.debug:
        stmt = (
            select(User)
            .options(joinedload(User.role))
            .where(User.email == "admin@jalaninweb.com")
        )
        admin_u = (await session.execute(stmt)).scalars().first()
        if admin_u:
            return admin_u
        return (await session.execute(select(User).options(joinedload(User.role)).limit(1))).scalars().first()

    raise HTTPException(
        status_code=401,
        detail={"status": "error", "message": "Sesi login atau Header 'X-API-Key' wajib disertakan.", "code": "UNAUTHORIZED"},
    )


async def require_admin_user(user: User = Depends(verify_api_key)) -> User:
    """Restrict endpoint exclusively to users with ADMIN role."""
    role_name = user.role.name if user and user.role else ""
    if role_name != "ADMIN":
        raise HTTPException(
            status_code=403,
            detail={"status": "error", "message": "Akses ditolak: fitur ini hanya untuk role ADMIN.", "code": "FORBIDDEN"},
        )
    return user
