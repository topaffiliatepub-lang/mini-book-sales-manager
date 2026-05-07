from decimal import Decimal

from app.infrastructure.database import SessionLocal, init_db
from app.infrastructure.repositories.book_repository import BookRepository
from app.shared.constants import BOOK_STATUS_ACTIVE, BOOK_STATUS_INACTIVE


def test_add_book_and_list_all() -> None:
    init_db()

    session = SessionLocal()

    try:
        repository = BookRepository(session)

        book = repository.add(
            title="Nhà Giả Kim",
            author="Paulo Coelho",
            category="Tiểu thuyết",
            selling_price=Decimal("79000"),
            note="Test book",
            status=BOOK_STATUS_ACTIVE,
        )

        books = repository.list_all()

        assert book.id is not None
        assert any(item.id == book.id for item in books)
        assert any(item.title == "Nhà Giả Kim" for item in books)

    finally:
        session.rollback()
        session.close()


def test_get_by_id_returns_book_when_exists() -> None:
    init_db()

    session = SessionLocal()

    try:
        repository = BookRepository(session)

        book = repository.add(
            title="Atomic Habits",
            author="James Clear",
            category="Kỹ năng",
            selling_price=Decimal("189000"),
            note=None,
            status=BOOK_STATUS_ACTIVE,
        )

        found_book = repository.get_by_id(book.id)

        assert found_book is not None
        assert found_book.id == book.id
        assert found_book.title == "Atomic Habits"

    finally:
        session.rollback()
        session.close()


def test_get_by_id_returns_none_when_not_exists() -> None:
    init_db()

    session = SessionLocal()

    try:
        repository = BookRepository(session)

        found_book = repository.get_by_id(999999)

        assert found_book is None

    finally:
        session.rollback()
        session.close()


def test_update_book() -> None:
    init_db()

    session = SessionLocal()

    try:
        repository = BookRepository(session)

        book = repository.add(
            title="Old Title",
            author="Old Author",
            category="Old Category",
            selling_price=Decimal("100000"),
            note="Old note",
            status=BOOK_STATUS_ACTIVE,
        )

        updated_book = repository.update(
            book,
            title="New Title",
            author="New Author",
            category="New Category",
            selling_price=Decimal("120000"),
            note="New note",
            status=BOOK_STATUS_INACTIVE,
        )

        assert updated_book.id == book.id
        assert updated_book.title == "New Title"
        assert updated_book.author == "New Author"
        assert updated_book.category == "New Category"
        assert updated_book.selling_price == Decimal("120000")
        assert updated_book.note == "New note"
        assert updated_book.status == BOOK_STATUS_INACTIVE

    finally:
        session.rollback()
        session.close()


def test_list_active_only_returns_active_books() -> None:
    init_db()

    session = SessionLocal()

    try:
        repository = BookRepository(session)

        active_book = repository.add(
            title="Active Book",
            author="Author A",
            category="Category A",
            selling_price=Decimal("50000"),
            note=None,
            status=BOOK_STATUS_ACTIVE,
        )

        inactive_book = repository.add(
            title="Inactive Book",
            author="Author B",
            category="Category B",
            selling_price=Decimal("60000"),
            note=None,
            status=BOOK_STATUS_INACTIVE,
        )

        active_books = repository.list_active()
        active_book_ids = {book.id for book in active_books}

        assert active_book.id in active_book_ids
        assert inactive_book.id not in active_book_ids
        assert all(book.status == BOOK_STATUS_ACTIVE for book in active_books)

    finally:
        session.rollback()
        session.close()