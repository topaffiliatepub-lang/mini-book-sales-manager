from datetime import datetime
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.infrastructure.database import SessionLocal, init_db
from app.infrastructure.models import Order
from app.infrastructure.repositories.book_repository import BookRepository
from app.infrastructure.repositories.customer_repository import CustomerRepository
from app.infrastructure.repositories.order_repository import OrderRepository


def test_add_order_header() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        order_repository = OrderRepository(session)

        customer = customer_repository.add(
            full_name="Nguyễn Văn An",
            phone="0901234567",
            email="an@example.com",
            address="Quận 1, TP.HCM",
            note="Khách quen",
        )

        order = order_repository.add_order_header(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 3, 14, 30),
            total_amount=Decimal("268000"),
            note="Test order header",
        )

        assert order.id is not None
        assert order.customer_id == customer.id
        assert order.order_date == datetime(2026, 1, 3, 14, 30)
        assert order.total_amount == Decimal("268000")
        assert order.note == "Test order header"

    finally:
        session.rollback()
        session.close()


def test_add_order_items() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)

        customer = customer_repository.add(
            full_name="Nguyễn Văn An",
            phone="0901234567",
            email=None,
            address=None,
            note=None,
        )

        book_1 = book_repository.add(
            title="Nhà Giả Kim",
            author="Paulo Coelho",
            category="Tiểu thuyết",
            selling_price=Decimal("79000"),
            note=None,
            status="active",
        )

        book_2 = book_repository.add(
            title="Atomic Habits",
            author="James Clear",
            category="Kỹ năng",
            selling_price=Decimal("189000"),
            note=None,
            status="active",
        )

        order = order_repository.add_order_header(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 3, 14, 30),
            total_amount=Decimal("268000"),
            note="Test order with items",
        )

        order_items = order_repository.add_order_items(
            order_id=order.id,
            items=[
                {
                    "book_id": book_1.id,
                    "quantity": 1,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("79000"),
                },
                {
                    "book_id": book_2.id,
                    "quantity": 1,
                    "unit_price": Decimal("189000"),
                    "line_total": Decimal("189000"),
                },
            ],
        )

        assert len(order_items) == 2

        first_item = order_items[0]
        second_item = order_items[1]

        assert first_item.id is not None
        assert first_item.order_id == order.id
        assert first_item.book_id == book_1.id
        assert first_item.quantity == 1
        assert first_item.unit_price == Decimal("79000")
        assert first_item.line_total == Decimal("79000")

        assert second_item.id is not None
        assert second_item.order_id == order.id
        assert second_item.book_id == book_2.id
        assert second_item.quantity == 1
        assert second_item.unit_price == Decimal("189000")
        assert second_item.line_total == Decimal("189000")

    finally:
        session.rollback()
        session.close()


def test_save_order_with_items_creates_order_and_items() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)

        customer = customer_repository.add(
            full_name="Nguyễn Văn An",
            phone="0901234567",
            email=None,
            address=None,
            note=None,
        )

        book_1 = book_repository.add(
            title="Nhà Giả Kim",
            author="Paulo Coelho",
            category="Tiểu thuyết",
            selling_price=Decimal("79000"),
            note=None,
            status="active",
        )

        book_2 = book_repository.add(
            title="Atomic Habits",
            author="James Clear",
            category="Kỹ năng",
            selling_price=Decimal("189000"),
            note=None,
            status="active",
        )

        order = order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 3, 14, 30),
            total_amount=Decimal("268000"),
            note="Test atomic order",
            items=[
                {
                    "book_id": book_1.id,
                    "quantity": 1,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("79000"),
                },
                {
                    "book_id": book_2.id,
                    "quantity": 1,
                    "unit_price": Decimal("189000"),
                    "line_total": Decimal("189000"),
                },
            ],
        )

        assert order.id is not None
        assert order.customer_id == customer.id
        assert order.total_amount == Decimal("268000")
        assert order.note == "Test atomic order"
        assert len(order.items) == 2

        item_book_ids = {item.book_id for item in order.items}

        assert book_1.id in item_book_ids
        assert book_2.id in item_book_ids

    finally:
        session.rollback()
        session.close()


def test_save_order_with_items_rolls_back_when_item_invalid() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)

        customer = customer_repository.add(
            full_name="Rollback Customer",
            phone="0900000000",
            email=None,
            address=None,
            note=None,
        )

        book = book_repository.add(
            title="Rollback Book",
            author="Test Author",
            category="Test Category",
            selling_price=Decimal("50000"),
            note=None,
            status="active",
        )

        with pytest.raises(IntegrityError):
            order_repository.save_order_with_items(
                customer_id=customer.id,
                order_date=datetime(2026, 1, 4, 10, 0),
                total_amount=Decimal("50000"),
                note="Invalid order should rollback",
                items=[
                    {
                        "book_id": book.id,
                        "quantity": 0,
                        "unit_price": Decimal("50000"),
                        "line_total": Decimal("50000"),
                    }
                ],
            )

        order_count = session.scalar(
            select(func.count())
            .select_from(Order)
            .where(Order.note == "Invalid order should rollback")
        )

        assert order_count == 0

    finally:
        session.rollback()
        session.close()

def test_list_orders_returns_order_summaries() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)

        customer = customer_repository.add(
            full_name="Nguyễn Văn An",
            phone="0901234567",
            email=None,
            address=None,
            note=None,
        )

        book = book_repository.add(
            title="Nhà Giả Kim",
            author="Paulo Coelho",
            category="Tiểu thuyết",
            selling_price=Decimal("79000"),
            note=None,
            status="active",
        )

        order = order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 3, 14, 30),
            total_amount=Decimal("79000"),
            note="Test list orders",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 1,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("79000"),
                }
            ],
        )

        orders = order_repository.list_orders()

        matching_orders = [
            item for item in orders if item["order_id"] == order.id
        ]

        assert len(matching_orders) == 1

        order_summary = matching_orders[0]

        assert order_summary["order_id"] == order.id
        assert order_summary["customer_id"] == customer.id
        assert order_summary["customer_name"] == "Nguyễn Văn An"
        assert order_summary["customer_phone"] == "0901234567"
        assert order_summary["total_amount"] == Decimal("79000")
        assert order_summary["note"] == "Test list orders"

    finally:
        session.rollback()
        session.close()


def test_list_orders_filters_by_keyword() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)

        customer_an = customer_repository.add(
            full_name="Nguyễn Văn An",
            phone="0901234567",
            email=None,
            address=None,
            note=None,
        )

        customer_binh = customer_repository.add(
            full_name="Trần Thị Bình",
            phone="0912345678",
            email=None,
            address=None,
            note=None,
        )

        book = book_repository.add(
            title="Atomic Habits",
            author="James Clear",
            category="Kỹ năng",
            selling_price=Decimal("189000"),
            note=None,
            status="active",
        )

        order_an = order_repository.save_order_with_items(
            customer_id=customer_an.id,
            order_date=datetime(2026, 1, 3, 14, 30),
            total_amount=Decimal("189000"),
            note="Order An",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 1,
                    "unit_price": Decimal("189000"),
                    "line_total": Decimal("189000"),
                }
            ],
        )

        order_repository.save_order_with_items(
            customer_id=customer_binh.id,
            order_date=datetime(2026, 1, 4, 10, 15),
            total_amount=Decimal("189000"),
            note="Order Binh",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 1,
                    "unit_price": Decimal("189000"),
                    "line_total": Decimal("189000"),
                }
            ],
        )

        orders = order_repository.list_orders(keyword="Văn An")
        order_ids = {item["order_id"] for item in orders}

        assert order_an.id in order_ids
        assert all("An" in item["customer_name"] for item in orders)

    finally:
        session.rollback()
        session.close()


def test_list_orders_filters_by_date_range() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)

        customer = customer_repository.add(
            full_name="Nguyễn Văn An",
            phone="0901234567",
            email=None,
            address=None,
            note=None,
        )

        book = book_repository.add(
            title="Nhà Giả Kim",
            author="Paulo Coelho",
            category="Tiểu thuyết",
            selling_price=Decimal("79000"),
            note=None,
            status="active",
        )

        old_order = order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 1, 9, 0),
            total_amount=Decimal("79000"),
            note="Old order",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 1,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("79000"),
                }
            ],
        )

        new_order = order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 5, 9, 0),
            total_amount=Decimal("79000"),
            note="New order",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 1,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("79000"),
                }
            ],
        )

        orders = order_repository.list_orders(
            date_from=datetime(2026, 1, 4, 0, 0),
            date_to=datetime(2026, 1, 6, 23, 59),
        )

        order_ids = {item["order_id"] for item in orders}

        assert new_order.id in order_ids
        assert old_order.id not in order_ids

    finally:
        session.rollback()
        session.close()

def test_get_order_detail_returns_full_order_detail() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)

        customer = customer_repository.add(
            full_name="Nguyễn Văn An",
            phone="0901234567",
            email="an@example.com",
            address="Quận 1, TP.HCM",
            note="Khách quen",
        )

        book_1 = book_repository.add(
            title="Nhà Giả Kim",
            author="Paulo Coelho",
            category="Tiểu thuyết",
            selling_price=Decimal("79000"),
            note=None,
            status="active",
        )

        book_2 = book_repository.add(
            title="Atomic Habits",
            author="James Clear",
            category="Kỹ năng",
            selling_price=Decimal("189000"),
            note=None,
            status="active",
        )

        order = order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 3, 14, 30),
            total_amount=Decimal("268000"),
            note="Test order detail",
            items=[
                {
                    "book_id": book_1.id,
                    "quantity": 1,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("79000"),
                },
                {
                    "book_id": book_2.id,
                    "quantity": 1,
                    "unit_price": Decimal("189000"),
                    "line_total": Decimal("189000"),
                },
            ],
        )

        detail = order_repository.get_order_detail(order.id)

        assert detail is not None

        assert detail["order"]["order_id"] == order.id
        assert detail["order"]["order_date"] == datetime(2026, 1, 3, 14, 30)
        assert detail["order"]["total_amount"] == Decimal("268000")
        assert detail["order"]["note"] == "Test order detail"

        assert detail["customer"]["customer_id"] == customer.id
        assert detail["customer"]["full_name"] == "Nguyễn Văn An"
        assert detail["customer"]["phone"] == "0901234567"
        assert detail["customer"]["email"] == "an@example.com"
        assert detail["customer"]["address"] == "Quận 1, TP.HCM"
        assert detail["customer"]["note"] == "Khách quen"

        assert len(detail["items"]) == 2
        assert detail["total_quantity"] == 2

        item_book_ids = {item["book_id"] for item in detail["items"]}

        assert book_1.id in item_book_ids
        assert book_2.id in item_book_ids

        first_item = next(
            item for item in detail["items"] if item["book_id"] == book_1.id
        )

        assert first_item["book_title"] == "Nhà Giả Kim"
        assert first_item["book_author"] == "Paulo Coelho"
        assert first_item["book_category"] == "Tiểu thuyết"
        assert first_item["quantity"] == 1
        assert first_item["unit_price"] == Decimal("79000")
        assert first_item["line_total"] == Decimal("79000")

    finally:
        session.rollback()
        session.close()


def test_get_order_detail_returns_none_when_order_not_exists() -> None:
    init_db()

    session = SessionLocal()

    try:
        order_repository = OrderRepository(session)

        detail = order_repository.get_order_detail(999999)

        assert detail is None

    finally:
        session.rollback()
        session.close()