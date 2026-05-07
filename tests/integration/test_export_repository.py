from datetime import datetime
from decimal import Decimal

from app.infrastructure.database import SessionLocal, init_db
from app.infrastructure.repositories.book_repository import BookRepository
from app.infrastructure.repositories.customer_repository import CustomerRepository
from app.infrastructure.repositories.export_repository import ExportRepository
from app.infrastructure.repositories.order_repository import OrderRepository


def test_get_orders_for_export_returns_order_rows() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)
        export_repository = ExportRepository(session)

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
            note="Export order test",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 1,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("79000"),
                }
            ],
        )

        orders = export_repository.get_orders_for_export()

        matching_orders = [
            item for item in orders if item["order_id"] == order.id
        ]

        assert len(matching_orders) == 1

        order_row = matching_orders[0]

        assert order_row["order_id"] == order.id
        assert order_row["customer_id"] == customer.id
        assert order_row["order_date"] == datetime(2026, 1, 3, 14, 30)
        assert order_row["total_amount"] == Decimal("79000")
        assert order_row["note"] == "Export order test"
        assert order_row["created_at"] is not None
        assert order_row["updated_at"] is not None

    finally:
        session.rollback()
        session.close()


def test_get_orders_for_export_filters_by_date_range() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)
        export_repository = ExportRepository(session)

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
            note="Old export order",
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
            total_amount=Decimal("158000"),
            note="New export order",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 2,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("158000"),
                }
            ],
        )

        orders = export_repository.get_orders_for_export(
            date_from=datetime(2026, 1, 4, 0, 0),
            date_to=datetime(2026, 1, 6, 23, 59),
        )

        order_ids = {item["order_id"] for item in orders}

        assert new_order.id in order_ids
        assert old_order.id not in order_ids

    finally:
        session.rollback()
        session.close()


def test_get_order_items_for_export_returns_items_for_order_ids() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)
        export_repository = ExportRepository(session)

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
            note="Export items test",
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

        order_items = export_repository.get_order_items_for_export(
            order_ids=[order.id]
        )

        assert len(order_items) == 2

        item_book_ids = {item["book_id"] for item in order_items}

        assert book_1.id in item_book_ids
        assert book_2.id in item_book_ids

        first_item = next(
            item for item in order_items if item["book_id"] == book_1.id
        )

        assert first_item["order_id"] == order.id
        assert first_item["quantity"] == 1
        assert first_item["unit_price"] == Decimal("79000")
        assert first_item["line_total"] == Decimal("79000")
        assert first_item["created_at"] is not None

    finally:
        session.rollback()
        session.close()


def test_get_order_items_for_export_returns_empty_list_when_order_ids_empty() -> None:
    init_db()

    session = SessionLocal()

    try:
        export_repository = ExportRepository(session)

        order_items = export_repository.get_order_items_for_export(order_ids=[])

        assert order_items == []

    finally:
        session.rollback()
        session.close()

def test_get_customers_for_export_returns_customers_by_ids() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        export_repository = ExportRepository(session)

        customer_1 = customer_repository.add(
            full_name="Nguyễn Văn An",
            phone="0901234567",
            email="an@example.com",
            address="Quận 1, TP.HCM",
            note="Khách quen",
        )

        customer_2 = customer_repository.add(
            full_name="Trần Thị Bình",
            phone="0912345678",
            email=None,
            address="Hà Nội",
            note="Hay mua sách kỹ năng",
        )

        customers = export_repository.get_customers_for_export(
            customer_ids=[customer_1.id, customer_2.id, customer_1.id]
        )

        assert len(customers) == 2

        customer_ids = {item["customer_id"] for item in customers}

        assert customer_1.id in customer_ids
        assert customer_2.id in customer_ids

        first_customer = next(
            item for item in customers if item["customer_id"] == customer_1.id
        )

        assert first_customer["full_name"] == "Nguyễn Văn An"
        assert first_customer["phone"] == "0901234567"
        assert first_customer["email"] == "an@example.com"
        assert first_customer["address"] == "Quận 1, TP.HCM"
        assert first_customer["note"] == "Khách quen"
        assert first_customer["created_at"] is not None
        assert first_customer["updated_at"] is not None

    finally:
        session.rollback()
        session.close()


def test_get_customers_for_export_returns_empty_list_when_customer_ids_empty() -> None:
    init_db()

    session = SessionLocal()

    try:
        export_repository = ExportRepository(session)

        customers = export_repository.get_customers_for_export(customer_ids=[])

        assert customers == []

    finally:
        session.rollback()
        session.close()


def test_get_books_for_export_returns_books_by_ids() -> None:
    init_db()

    session = SessionLocal()

    try:
        book_repository = BookRepository(session)
        export_repository = ExportRepository(session)

        book_1 = book_repository.add(
            title="Nhà Giả Kim",
            author="Paulo Coelho",
            category="Tiểu thuyết",
            selling_price=Decimal("79000"),
            note="Bản phổ thông",
            status="active",
        )

        book_2 = book_repository.add(
            title="Atomic Habits",
            author="James Clear",
            category="Kỹ năng",
            selling_price=Decimal("189000"),
            note="Sách bán chạy",
            status="active",
        )

        books = export_repository.get_books_for_export(
            book_ids=[book_1.id, book_2.id, book_1.id]
        )

        assert len(books) == 2

        book_ids = {item["book_id"] for item in books}

        assert book_1.id in book_ids
        assert book_2.id in book_ids

        first_book = next(
            item for item in books if item["book_id"] == book_1.id
        )

        assert first_book["title"] == "Nhà Giả Kim"
        assert first_book["author"] == "Paulo Coelho"
        assert first_book["category"] == "Tiểu thuyết"
        assert first_book["selling_price"] == Decimal("79000")
        assert first_book["note"] == "Bản phổ thông"
        assert first_book["status"] == "active"
        assert first_book["created_at"] is not None
        assert first_book["updated_at"] is not None

    finally:
        session.rollback()
        session.close()


def test_get_books_for_export_returns_empty_list_when_book_ids_empty() -> None:
    init_db()

    session = SessionLocal()

    try:
        export_repository = ExportRepository(session)

        books = export_repository.get_books_for_export(book_ids=[])

        assert books == []

    finally:
        session.rollback()
        session.close()