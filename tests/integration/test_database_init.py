from sqlalchemy import inspect

from app.infrastructure.database import engine, init_db


def test_init_db_creates_required_tables() -> None:
    init_db()

    table_names = set(inspect(engine).get_table_names())

    assert "books" in table_names
    assert "customers" in table_names
    assert "orders" in table_names
    assert "order_items" in table_names