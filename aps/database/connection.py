"""Database connection management and initialization helper."""
import hashlib
import os
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import NullPool
from sqlalchemy import select

from aps.config.settings import settings
from aps.database.models import Base, Role, User, ApiKey, Marketplace, UserSession  # noqa: F401
from aps.database.security import hash_password

# Use NullPool only for SQLite / pytest to avoid closed-loop errors across test loops;
# use persistent QueuePool for MySQL/PostgreSQL so web requests reuse warm connections.
_use_null_pool = settings.database_url.startswith("sqlite") or bool(os.environ.get("PYTEST_CURRENT_TEST"))
_engine_kwargs = {
    "echo": False,
    "future": True,
    "pool_pre_ping": True,
}
if _use_null_pool:
    _engine_kwargs["poolclass"] = NullPool
else:
    _engine_kwargs["pool_size"] = 10
    _engine_kwargs["max_overflow"] = 20
    _engine_kwargs["pool_recycle"] = 1800

engine = create_async_engine(settings.database_url, **_engine_kwargs)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


def hash_api_key(raw_key: str) -> str:
    """Hash API key using SHA-256 (NFR-SEC-002)."""
    return hashlib.sha256(raw_key.strip().encode("utf-8")).hexdigest()


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency for providing database sessions."""
    async with async_session_maker() as session:
        try:
            yield session
        finally:
            await session.close()


async def _ensure_role(session: AsyncSession, name: str, description: str, permissions: dict) -> Role:
    role = (await session.execute(select(Role).where(Role.name == name))).scalars().first()
    if not role:
        role = Role(name=name, description=description, permissions=permissions)
        session.add(role)
        await session.flush()
    return role


def _needs_password_upgrade(stored_hash: str) -> bool:
    if not stored_hash or "$mock$" in stored_hash or "exampleHash" in stored_hash:
        return True
    parts = stored_hash.split("$")
    return len(parts) != 4 or parts[0] != "pbkdf2_sha256"


async def init_db() -> None:
    """Initialize database tables and seed baseline reference data (ADMIN & SALES only)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_maker() as session:
        # 1. Marketplaces
        res_mp = await session.execute(select(Marketplace).limit(1))
        if not res_mp.scalars().first():
            marketplaces = [
                Marketplace(
                    name="Tokopedia",
                    slug="tokopedia",
                    base_url="https://www.tokopedia.com",
                    adapter_status="ACTIVE",
                    rate_limit_delay_ms=4000,
                ),
                Marketplace(
                    name="Shopee Indonesia",
                    slug="shopee",
                    base_url="https://shopee.co.id",
                    adapter_status="ACTIVE",
                    rate_limit_delay_ms=5000,
                ),
                Marketplace(
                    name="PIHPS Nasional (Pangan)",
                    slug="pihps",
                    base_url="https://www.bi.go.id/hargapangan",
                    adapter_status="ACTIVE",
                    rate_limit_delay_ms=3000,
                ),
            ]
            session.add_all(marketplaces)

        # 2. Roles: strictly ADMIN and SALES
        admin_role = await _ensure_role(
            session,
            name="ADMIN",
            description="Administrator sistem dengan akses penuh termasuk konfigurasi jadwal, API docs, dan setup user.",
            permissions={"all": True},
        )
        sales_role = await _ensure_role(
            session,
            name="SALES",
            description="Tim Sales & Market Intelligence Jalanin Web (riset pasar, SKU komparasi, kompetitor, alert, export).",
            permissions={
                "sales": True,
                "comparator": True,
                "research": True,
                "watch_items": ["read", "create", "scrape"],
                "export": True,
            },
        )

        # Migrate/clean up any legacy roles (CLIENT_USER, VIEWER) so only ADMIN & SALES remain
        legacy_roles = (
            await session.execute(select(Role).where(Role.name.notin_(["ADMIN", "SALES"])))
        ).scalars().all()
        for lr in legacy_roles:
            linked_users = (await session.execute(select(User).where(User.role_id == lr.id))).scalars().all()
            for lu in linked_users:
                lu.role_id = sales_role.id
            await session.flush()
            await session.delete(lr)

        # 3. Seed strictly 2 accounts: Admin & Sales
        admin_user = (
            await session.execute(select(User).where(User.email == "admin@jalaninweb.com"))
        ).scalars().first()
        if not admin_user:
            admin_user = User(
                role_id=admin_role.id,
                email="admin@jalaninweb.com",
                name="Admin Procurement",
                password_hash=hash_password("admin123"),
                organization_name="Jalanin Web Procurement",
                max_watch_items=100,
                is_active=True,
            )
            session.add(admin_user)
            await session.flush()
        else:
            admin_user.role_id = admin_role.id
            admin_user.is_active = True
            if _needs_password_upgrade(admin_user.password_hash):
                admin_user.password_hash = hash_password("admin123")

        sales_user = (
            await session.execute(select(User).where(User.email == "sales@jalaninweb.com"))
        ).scalars().first()
        if not sales_user:
            sales_user = User(
                role_id=sales_role.id,
                email="sales@jalaninweb.com",
                name="Tim Sales Jalanin Web",
                password_hash=hash_password("sales123"),
                organization_name="Jalanin Web Sales Intelligence",
                max_watch_items=50,
                is_active=True,
            )
            session.add(sales_user)
            await session.flush()
        else:
            sales_user.role_id = sales_role.id
            sales_user.is_active = True
            if _needs_password_upgrade(sales_user.password_hash):
                sales_user.password_hash = hash_password("sales123")

        # 4. Seed Default API Key for Admin if not exists
        hashed_key = hash_api_key(settings.default_api_key)
        existing_key = (
            await session.execute(select(ApiKey).where(ApiKey.key_hash == hashed_key))
        ).scalars().first()
        if not existing_key:
            session.add(
                ApiKey(
                    user_id=admin_user.id,
                    name="ERP Jalanin Web Development Key",
                    key_hash=hashed_key,
                    prefix="aps_live_",
                    is_active=True,
                )
            )

        await session.commit()
