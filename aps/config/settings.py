"""Application settings and configuration loaded from environment variables."""
import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Central configuration for APS platform."""
    # Environment
    app_env: str = "development"
    app_name: str = "APS - Automated Price Scraping"
    debug: bool = True

    # Database: Supports SQLite (local dev/PoC) or PostgreSQL (Production)
    database_url: str = f"sqlite+aiosqlite:///{BASE_DIR / 'aps_local.db'}"

    # Redis (Optional in local single-worker mode)
    redis_url: Optional[str] = "redis://localhost:6379/0"

    # Snapshots Storage Directory
    snapshots_dir: Path = BASE_DIR / "snapshots"

    # Scraping Defaults
    default_rate_limit_delay_ms: int = 4000
    scrape_timeout_seconds: int = 45

    # Default API Key for local development/testing (SHA-256 verified)
    default_api_key: str = "aps_live_dev_test_key_1234567890abcdef"
    api_rate_limit_per_minute: int = 60

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()

# Ensure snapshots directory exists
settings.snapshots_dir.mkdir(parents=True, exist_ok=True)
