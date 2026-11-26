"""Database Setup & Migration CLI for APS Platform (MySQL & SQLite).

Creates the database if missing (when using MySQL), builds all ORM tables
including `user_sessions`, seeds `ADMIN` and `SALES` roles + users, and
verifies table row counts.
"""
import asyncio
import sys
from pathlib import Path
from urllib.parse import urlparse

from sqlalchemy import text

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from aps.config.settings import settings
from aps.database.connection import engine, init_db, async_session_maker
from aps.database.models import Role, User, Marketplace, UserSession
from sqlalchemy import select


def ensure_mysql_database_exists() -> None:
    """Create MySQL schema `scraping_aps` if it does not exist yet."""
    if not settings.database_url.startswith("mysql"):
        return
    import pymysql

    clean_url = settings.database_url.replace("mysql+aiomysql://", "mysql://").replace("mysql+pymysql://", "mysql://")
    parsed = urlparse(clean_url)
    db_name = (parsed.path or "/scraping_aps").lstrip("/") or "scraping_aps"
    conn = pymysql.connect(
        host=parsed.hostname or "127.0.0.1",
        port=parsed.port or 3306,
        user=parsed.username or "root",
        password=parsed.password or "",
        charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.commit()
        print(f"[OK] Database MySQL `{db_name}` siap.")
    finally:
        conn.close()


async def run_setup() -> None:
    print("=" * 64)
    print("   APS PLATFORM - DATABASE SETUP & SEED (ADMIN & SALES)")
    print("=" * 64)
    print(f"[*] Target DB Driver : {settings.database_url.split('://')[0]}")

    ensure_mysql_database_exists()
    await init_db()

    async with async_session_maker() as session:
        roles = (await session.execute(select(Role).order_by(Role.name))).scalars().all()
        users = (await session.execute(select(User).order_by(User.email))).scalars().all()
        role_map = {r.id: r.name for r in roles}
        mps = (await session.execute(select(Marketplace))).scalars().all()
        sess_count = len((await session.execute(select(UserSession))).scalars().all())

        # Count all tables in metadata
        table_names = sorted(t.name for t in Base_tables())
        print(f"[OK] Tabel terdaftar ({len(table_names)}): {', '.join(table_names)}")
        print(f"[OK] Marketplace aktif ({len(mps)}): {', '.join(m.slug for m in mps)}")
        print(f"[OK] Roles ({len(roles)}): {', '.join(r.name for r in roles)}")
        print(f"[OK] Sesi aktif tersimpan: {sess_count}")
        print("\n--- AKUN LOGIN TERDAFTAR ---")
        for u in users:
            rname = role_map.get(u.role_id, "-")
            pw_hint = "admin123" if rname == "ADMIN" else ("sales123" if rname == "SALES" else "(custom)")
            print(f"  - Role: {rname:<6} | Email: {u.email:<24} | Nama: {u.name} | Password default: {pw_hint}")
    print("=" * 64)


def Base_tables():
    from aps.database.models import Base
    return Base.metadata.tables.values()


if __name__ == "__main__":
    asyncio.run(run_setup())
