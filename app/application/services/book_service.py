from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.infrastructure.database import SessionLocal
from app.infrastructure.models import Book
from app.infrastructure.repositories.book_repository import BookRepository
from app.shared.constants import BOOK_STATUS_ACTIVE, BOOK_STATUS_OPTIONS
from app.shared.exceptions import NotFoundError, ValidationError
from app.shared.validators import (
    validate_non_negative_money,
    validate_required_text,
)


@contextmanager
def _session_scope(session: Session | None = None) -> Iterator[Session]:
    """
    Provide a database session for service functions.

    If a session is passed in:
    - Use that session.
    - Do not commit/rollback/close automatically.

    If no session is passed in:
    - Create a new session.
    - Commit on success.
    - Rollback on error.
    - Close at the end.
    """

    if session is not None:
        yield session
        return

    local_session = SessionLocal()

    try:
        yield local_session
        local_session.commit()
    except Exception:
        local_session.rollback()
        raise
    finally:
        local_session.close()


def validate_book_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """
    Validate and normalize book input data.

    Expected input:
    {
        "title": "Nhà Giả Kim",
        "author": "Paulo Coelho",
        "category": "Tiểu thuyết",
        "selling_price": "79000",
        "note": "Bản phổ thông",
        "status": "active",
    }

    Returns normalized payload:
    {
        "title": "Nhà Giả Kim",
        "author": "Paulo Coelho",
        "category": "Tiểu thuyết",
        "selling_price": Decimal("79000"),
        "note": "Bản phổ thông",
        "status": "active",
    }

    Raises:
        ValidationError: If any field is invalid.
    """

    title = validate_required_text(payload.get("title"), "Tên sách")
    author = validate_required_text(payload.get("author"), "Tác giả")
    category = validate_required_text(payload.get("category"), "Thể loại")

    selling_price: Decimal = validate_non_negative_money(
        payload.get("selling_price"),
        "Giá bán",
    )

    raw_note = payload.get("note")
    note = str(raw_note).strip() if raw_note is not None and str(raw_note).strip() else None

    status = payload.get("status") or BOOK_STATUS_ACTIVE
    status = str(status).strip()

    if status not in BOOK_STATUS_OPTIONS:
        raise ValidationError("Trạng thái sách không hợp lệ.")

    return {
        "title": title,
        "author": author,
        "category": category,
        "selling_price": selling_price,
        "note": note,
        "status": status,
    }


def create_book(
    payload: dict[str, Any],
    *,
    session: Session | None = None,
) -> Book:
    """
    Create a new book after validating input payload.
    """

    clean_payload = validate_book_payload(payload)

    with _session_scope(session) as db_session:
        repository = BookRepository(db_session)

        return repository.add(
            title=clean_payload["title"],
            author=clean_payload["author"],
            category=clean_payload["category"],
            selling_price=clean_payload["selling_price"],
            note=clean_payload["note"],
            status=clean_payload["status"],
        )


def update_book(
    book_id: int,
    payload: dict[str, Any],
    *,
    session: Session | None = None,
) -> Book:
    """
    Update an existing book.

    Raises:
        NotFoundError: If the book does not exist.
        ValidationError: If payload is invalid.
    """

    clean_payload = validate_book_payload(payload)

    with _session_scope(session) as db_session:
        repository = BookRepository(db_session)
        book = repository.get_by_id(book_id)

        if book is None:
            raise NotFoundError("Không tìm thấy sách.")

        return repository.update(
            book,
            title=clean_payload["title"],
            author=clean_payload["author"],
            category=clean_payload["category"],
            selling_price=clean_payload["selling_price"],
            note=clean_payload["note"],
            status=clean_payload["status"],
        )


def list_books(*, session: Session | None = None) -> list[Book]:
    """
    Return all books.
    """

    with _session_scope(session) as db_session:
        repository = BookRepository(db_session)
        return repository.list_all()


def list_active_books(*, session: Session | None = None) -> list[Book]:
    """
    Return books that are currently available for sale.
    """

    with _session_scope(session) as db_session:
        repository = BookRepository(db_session)
        return repository.list_active()