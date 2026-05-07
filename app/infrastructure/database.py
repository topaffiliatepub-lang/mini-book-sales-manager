from __future__ import annotations

from collections.abc import Generator
import importlib
import importlib.util

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_database_url, settings


class Base(DeclarativeBase):
    """
    Base class for all SQLAlchemy ORM models.

    All database models such as Book, Customer, Order, and OrderItem
    will inherit from this class.
    """


def _build_engine():
    database_url = get_database_url()

    engine_kwargs: dict = {
        "echo": False,
        "future": True,
    }

    if database_url.startswith("sqlite"):
        engine_kwargs["connect_args"] = {"check_same_thread": False}
    else:
        engine_kwargs["pool_pre_ping"] = True

    return create_engine(database_url, **engine_kwargs)


engine = _build_engine()

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    future=True,
)


def get_session() -> Generator[Session, None, None]:
    """
    Provide a SQLAlchemy session.

    The session is closed automatically after use.
    """
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def init_db() -> None:
    """
    Initialize database tables.

    This function imports app.infrastructure.models if it exists,
    so SQLAlchemy can register all model classes before creating tables.
    """
    models_module = "app.infrastructure.models"

    if importlib.util.find_spec(models_module) is not None:
        importlib.import_module(models_module)

    Base.metadata.create_all(bind=engine)


def init_db_if_enabled() -> None:
    """
    Initialize DB only when config allows it.
    """
    if settings.init_db_on_startup:
        init_db()