from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import delete, text

from app.infrastructure.database import SessionLocal, init_db
from app.infrastructure.models import Book, Customer, Order, OrderItem


INTEGRATION_TEST_FOLDER = "tests/integration"


def _is_integration_test(request: pytest.FixtureRequest) -> bool:
    test_path = str(Path(str(request.fspath)).as_posix())
    return INTEGRATION_TEST_FOLDER in test_path


def _clear_database() -> None:
    """
    Clear data from all MVP tables.

    Delete order matters because of foreign keys:
    - order_items depends on orders/books
    - orders depends on customers
    - books/customers are parent tables
    """
    init_db()

    with SessionLocal() as session:
        session.execute(delete(OrderItem))
        session.execute(delete(Order))
        session.execute(delete(Book))
        session.execute(delete(Customer))

        # Reset SQLite autoincrement counters when sqlite_sequence exists.
        # Safe to ignore if the table does not exist.
        try:
            session.execute(
                text(
                    """
                    DELETE FROM sqlite_sequence
                    WHERE name IN ('books', 'customers', 'orders', 'order_items')
                    """
                )
            )
        except Exception:
            pass

        session.commit()


@pytest.fixture(autouse=True)
def clean_database_for_integration_tests(request: pytest.FixtureRequest):
    """
    Automatically isolate integration tests.

    Unit tests are not affected.
    Integration tests get a clean DB before and after each test, preventing
    revenue tests from reading data created by order/export tests.
    """
    if not _is_integration_test(request):
        yield
        return

    _clear_database()

    try:
        yield
    finally:
        _clear_database()