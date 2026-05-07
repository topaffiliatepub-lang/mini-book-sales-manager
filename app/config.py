from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


APP_NAME = "Mini Book Sales Manager"

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATABASE_FILE = DATA_DIR / "mini_book_sales.db"

EXPORT_FILENAME_PREFIX = "mini_book_sales_orders"
DEFAULT_PAGE_SIZE = 50


def _str_to_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def ensure_data_dir() -> None:
    """
    Ensure the data folder exists before SQLite creates the database file.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _normalize_database_url(raw_url: str | None) -> str:
    """
    Normalize DB URL for local SQLite and Render Postgres.

    Supported:
    - None / empty -> local SQLite
    - sqlite:///...
    - postgres://...
    - postgresql://...
    - postgresql+psycopg://...
    """
    if not raw_url or not raw_url.strip():
        ensure_data_dir()
        return f"sqlite:///{DATABASE_FILE.as_posix()}"

    url = raw_url.strip()

    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)

    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)

    return url


def get_database_url() -> str:
    """
    Return the SQLAlchemy database URL.

    Priority:
    1. DATABASE_URL environment variable
    2. local SQLite fallback
    """
    return _normalize_database_url(os.getenv("DATABASE_URL"))


@dataclass(frozen=True)
class Settings:
    app_env: str
    debug: bool
    database_url: str
    port: int
    init_db_on_startup: bool
    streamlit_server_headless: bool
    streamlit_browser_gather_usage_stats: bool


def load_settings() -> Settings:
    app_env = os.getenv("APP_ENV", "development").strip().lower()

    return Settings(
        app_env=app_env,
        debug=_str_to_bool(os.getenv("DEBUG"), default=(app_env != "production")),
        database_url=get_database_url(),
        port=int(os.getenv("PORT", "8501")),
        init_db_on_startup=_str_to_bool(
            os.getenv("INIT_DB_ON_STARTUP"),
            default=True,
        ),
        streamlit_server_headless=_str_to_bool(
            os.getenv("STREAMLIT_SERVER_HEADLESS"),
            default=(app_env == "production"),
        ),
        streamlit_browser_gather_usage_stats=_str_to_bool(
            os.getenv("STREAMLIT_BROWSER_GATHER_USAGE_STATS"),
            default=False,
        ),
    )


settings = load_settings()