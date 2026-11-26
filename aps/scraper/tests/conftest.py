"""Pytest configuration: isolate tests from live production MySQL database."""
import os
import tempfile
from pathlib import Path

_TEST_DB_PATH = Path(tempfile.gettempdir()) / "aps_pytest_isolated.db"
if _TEST_DB_PATH.exists():
    try:
        _TEST_DB_PATH.unlink()
    except OSError:
        pass

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TEST_DB_PATH.as_posix()}"
