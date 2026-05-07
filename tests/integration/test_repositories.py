from __future__ import annotations

import inspect
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.infrastructure.database import Base
from app.infrastructure.models import Book, Customer, Order, OrderItem
from app.infrastructure.repositories.book_repository import BookRepository
from app.infrastructure.repositories.customer_repository import CustomerRepository
from app.infrastructure.repositories.export_repository import ExportRepository
from app.infrastructure.repositories.order_repository import OrderRepository
from app.infrastructure.repositories.revenue_repository import RevenueRepository


def _get_value(record: Any, keys: tuple[str, ...], default: Any = None) -> Any:
    if record is None:
        return default

    if isinstance(record, dict):
        for key in keys:
            if key in record:
                return record[key]
        return default

    mapping = getattr(record, "_mapping", None)
    if mapping is not None:
        for key in keys:
            if key in mapping:
                return mapping[key]

    for key in keys:
        if hasattr(record, key):
            return getattr(record, key)

    return default


def _to_decimal(value: Any) -> Decimal:
    if isinstance(value, Decimal):
        return value

    return Decimal(str(value))


def _extract_record_id(record: Any, fallback: int | None = None) -> int | None:
    value = _get_value(record, ("id", "book_id", "customer_id", "order_id"), default=fallback)
    return int(value) if value is not None else None


def _extract_detail_items(detail: Any) -> list[Any]:
    items = _get_value(detail, ("items", "order_items"), default=None)
    if items is not None:
        return list(items)

    attr_items = getattr(detail, "items", None)
    if attr_items is not None:
        return list(attr_items)

    return []


def _call_repo_method(obj: Any, candidates: tuple[str, ...]) -> Any:
    for name in candidates:
        if hasattr(obj, name):
            return getattr(obj, name)

    raise AttributeError(
        f"Không tìm thấy method phù hợp trong {obj.__class__.__name__}. "
        f"Đã thử: {', '.join(candidates)}"
    )


def _create_book(book_repository: BookRepository, payload: dict[str, Any]) -> Any:
    method = _call_repo_method(book_repository, ("add", "create"))

    try:
        return method(**payload)
    except TypeError:
        return method(payload)


def _create_customer(customer_repository: CustomerRepository, payload: dict[str, Any]) -> Any:
    method = _call_repo_method(customer_repository, ("add", "create"))

    try:
        return method(**payload)
    except TypeError:
        return method(payload)


def _save_order_with_items(
    order_repository: OrderRepository,
    *,
    customer_id: int,
    order_date: date,
    total_amount: Decimal,
    note: str,
    items: list[dict[str, Any]],
) -> Any:
    method = _call_repo_method(
        order_repository,
        ("save_order_with_items", "create_order"),
    )

    try:
        return method(
            customer_id=customer_id,
            order_date=order_date,
            total_amount=total_amount,
            note=note,
            items=items,
        )
    except TypeError:
        try:
            return method(
                customer_id=customer_id,
                order_date=order_date,
                total_amount=total_amount,
                note=note,
                order_items=items,
            )
        except TypeError:
            return method(customer_id, order_date, total_amount, note, items)


def _list_books(book_repository: BookRepository) -> list[Any]:
    method = _call_repo_method(book_repository, ("list_all", "list_books"))
    return list(method())


def _list_customers(customer_repository: CustomerRepository) -> list[Any]:
    method = _call_repo_method(customer_repository, ("list_all", "list_customers"))
    return list(method())


def _get_book_by_id(book_repository: BookRepository, book_id: int) -> Any:
    method = _call_repo_method(book_repository, ("get_by_id", "find_by_id"))
    return method(book_id)


def _get_customer_by_id(customer_repository: CustomerRepository, customer_id: int) -> Any:
    method = _call_repo_method(customer_repository, ("get_by_id", "find_by_id"))
    return method(customer_id)


def _list_orders(order_repository: OrderRepository) -> list[Any]:
    method = _call_repo_method(order_repository, ("list_orders",))
    return list(method())


def _get_order_detail(order_repository: OrderRepository, order_id: int) -> Any:
    method = _call_repo_method(order_repository, ("get_order_detail",))
    return method(order_id)


def _latest_order_id(session) -> int:
    return int(session.execute(select(func.max(Order.id))).scalar_one())


def _seed_basic_order_graph(session):
    book_repository = BookRepository(session)
    customer_repository = CustomerRepository(session)
    order_repository = OrderRepository(session)

    customer = _create_customer(
        customer_repository,
        {
            "full_name": "Nguyễn Văn A",
            "phone": "0901234567",
            "email": "a@example.com",
            "address": "Hà Nội",
            "note": "Khách thân thiết",
        },
    )
    customer_id = _extract_record_id(customer)

    book_1 = _create_book(
        book_repository,
        {
            "title": "Nhà Giả Kim",
            "author": "Paulo Coelho",
            "category": "Tiểu thuyết",
            "selling_price": Decimal("79000"),
            "status": "active",
            "note": "Bản phổ thông",
        },
    )
    book_2 = _create_book(
        book_repository,
        {
            "title": "Clean Code",
            "author": "Robert C. Martin",
            "category": "Programming",
            "selling_price": Decimal("189000"),
            "status": "active",
            "note": "Sách kỹ thuật",
        },
    )

    book_1_id = _extract_record_id(book_1)
    book_2_id = _extract_record_id(book_2)

    saved_order = _save_order_with_items(
        order_repository,
        customer_id=customer_id,
        order_date=date(2026, 5, 6),
        total_amount=Decimal("457000"),
        note="Đóng gói cẩn thận",
        items=[
            {
                "book_id": book_1_id,
                "quantity": 1,
                "unit_price": Decimal("79000"),
                "line_total": Decimal("79000"),
            },
            {
                "book_id": book_2_id,
                "quantity": 2,
                "unit_price": Decimal("189000"),
                "line_total": Decimal("378000"),
            },
        ],
    )

    order_id = _extract_record_id(saved_order, fallback=None)
    if order_id is None:
        order_id = _latest_order_id(session)

    return {
        "customer_id": customer_id,
        "book_1_id": book_1_id,
        "book_2_id": book_2_id,
        "order_id": order_id,
    }


@pytest.fixture()
def test_session(tmp_path):
    db_path = tmp_path / "repositories_test.sqlite3"

    engine = create_engine(
        f"sqlite:///{db_path}",
        future=True,
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        future=True,
    )

    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_book_and_customer_repositories_add_list_get_with_temp_sqlite_db(test_session):
    book_repository = BookRepository(test_session)
    customer_repository = CustomerRepository(test_session)

    book = _create_book(
        book_repository,
        {
            "title": "Nhà Giả Kim",
            "author": "Paulo Coelho",
            "category": "Tiểu thuyết",
            "selling_price": Decimal("79000"),
            "status": "active",
            "note": "Bản phổ thông",
        },
    )

    customer = _create_customer(
        customer_repository,
        {
            "full_name": "Nguyễn Văn A",
            "phone": "0901234567",
            "email": "a@example.com",
            "address": "Hà Nội",
            "note": "Khách thân thiết",
        },
    )

    book_id = _extract_record_id(book)
    customer_id = _extract_record_id(customer)

    listed_books = _list_books(book_repository)
    listed_customers = _list_customers(customer_repository)

    assert len(listed_books) == 1
    assert len(listed_customers) == 1

    fetched_book = _get_book_by_id(book_repository, book_id)
    fetched_customer = _get_customer_by_id(customer_repository, customer_id)

    assert _get_value(fetched_book, ("title",), default="") == "Nhà Giả Kim"
    assert _to_decimal(_get_value(fetched_book, ("selling_price",), default=0)) == Decimal("79000")

    assert _get_value(fetched_customer, ("full_name", "name"), default="") == "Nguyễn Văn A"
    assert _get_value(fetched_customer, ("phone",), default="") == "0901234567"


def test_order_repository_save_list_and_get_detail_with_items(test_session):
    seed = _seed_basic_order_graph(test_session)
    order_repository = OrderRepository(test_session)

    orders = _list_orders(order_repository)

    assert len(orders) == 1

    listed_order = orders[0]
    assert _to_decimal(_get_value(listed_order, ("total_amount",), default=0)) == Decimal("457000")

    detail = _get_order_detail(order_repository, seed["order_id"])
    detail_items = _extract_detail_items(detail)

    assert detail is not None
    assert len(detail_items) == 2

    first_item = detail_items[0]
    second_item = detail_items[1]

    assert _get_value(first_item, ("book_id",), default=None) == seed["book_1_id"]
    assert _to_decimal(_get_value(first_item, ("unit_price",), default=0)) == Decimal("79000")
    assert _to_decimal(_get_value(first_item, ("line_total",), default=0)) == Decimal("79000")

    assert _get_value(second_item, ("book_id",), default=None) == seed["book_2_id"]
    assert _to_decimal(_get_value(second_item, ("unit_price",), default=0)) == Decimal("189000")
    assert _to_decimal(_get_value(second_item, ("line_total",), default=0)) == Decimal("378000")


def test_revenue_repository_returns_summary_best_selling_and_daily_revenue(test_session):
    _seed_basic_order_graph(test_session)

    revenue_repository = RevenueRepository(test_session)

    summary = revenue_repository.get_revenue_summary()
    assert _to_decimal(_get_value(summary, ("total_revenue",), default=0)) == Decimal("457000")
    assert _get_value(summary, ("total_orders", "order_count"), default=0) == 1
    assert _get_value(summary, ("total_quantity", "total_books_sold"), default=0) == 3

    best_selling_books = revenue_repository.get_best_selling_books()
    assert len(best_selling_books) >= 2

    first_book = best_selling_books[0]
    assert _get_value(first_book, ("title", "book_title"), default="") == "Clean Code"
    assert _get_value(first_book, ("total_quantity", "quantity_sold"), default=0) == 2

    daily_revenue = revenue_repository.get_daily_revenue()
    assert len(daily_revenue) == 1

    first_day = daily_revenue[0]
    assert _to_decimal(_get_value(first_day, ("total_revenue",), default=0)) == Decimal("457000")
    assert _get_value(first_day, ("total_orders", "order_count"), default=0) == 1


def test_export_repository_returns_related_rows_from_temp_sqlite_db(test_session):
    seed = _seed_basic_order_graph(test_session)

    export_repository = ExportRepository(test_session)

    orders = export_repository.get_orders_for_export(
        date_from=date(2026, 5, 6),
        date_to=date(2026, 5, 6),
    )
    assert len(orders) == 1

    order_items = export_repository.get_order_items_for_export([seed["order_id"]])
    assert len(order_items) == 2

    customers = export_repository.get_customers_for_export([seed["customer_id"]])
    assert len(customers) == 1
    assert _get_value(customers[0], ("full_name",), default="") == "Nguyễn Văn A"

    books = export_repository.get_books_for_export([seed["book_1_id"], seed["book_2_id"]])
    assert len(books) == 2

    first_book_ids = {_get_value(book, ("book_id", "id"), default=None) for book in books}
    assert seed["book_1_id"] in first_book_ids
    assert seed["book_2_id"] in first_book_ids