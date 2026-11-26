"""Database module initialization."""
from aps.database.connection import engine, async_session_maker, get_db_session, init_db, hash_api_key
from aps.database.models import (
    Base,
    Role,
    User,
    ApiKey,
    Marketplace,
    WatchItem,
    ScrapeJob,
    ScrapeResult,
    PriceHistory,
)

__all__ = [
    "engine",
    "async_session_maker",
    "get_db_session",
    "init_db",
    "hash_api_key",
    "Base",
    "Role",
    "User",
    "ApiKey",
    "Marketplace",
    "WatchItem",
    "ScrapeJob",
    "ScrapeResult",
    "PriceHistory",
]
