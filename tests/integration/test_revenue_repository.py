from datetime import datetime
from decimal import Decimal

from app.infrastructure.database import SessionLocal, init_db
from app.infrastructure.repositories.book_repository import BookRepository
from app.infrastructure.repositories.customer_repository import CustomerRepository
from app.infrastructure.repositories.order_repository import OrderRepository
from app.infrastructure.repositories.revenue_repository import RevenueRepository


def test_get_revenue_summary_returns_zero_when_no_orders() -> None:
    init_db()

    session = SessionLocal()

    try:
        revenue_repository = RevenueRepository(session)

        summary = revenue_repository.get_revenue_summary()

        assert summary["total_revenue"] == Decimal("0")
        assert summary["total_orders"] == 0
        assert summary["total_books_sold"] == 0

    finally:
        session.rollback()
        session.close()


def test_get_revenue_summary_returns_totals() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)
        revenue_repository = RevenueRepository(session)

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

        order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 3, 14, 30),
            total_amount=Decimal("268000"),
            note="Revenue order 1",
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

        order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 4, 10, 15),
            total_amount=Decimal("158000"),
            note="Revenue order 2",
            items=[
                {
                    "book_id": book_1.id,
                    "quantity": 2,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("158000"),
                }
            ],
        )

        summary = revenue_repository.get_revenue_summary()

        assert summary["total_revenue"] == Decimal("426000")
        assert summary["total_orders"] == 2
        assert summary["total_books_sold"] == 4

    finally:
        session.rollback()
        session.close()


def test_get_revenue_summary_filters_by_date_range() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)
        revenue_repository = RevenueRepository(session)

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

        order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 1, 9, 0),
            total_amount=Decimal("79000"),
            note="Old revenue order",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 1,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("79000"),
                }
            ],
        )

        order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 5, 9, 0),
            total_amount=Decimal("158000"),
            note="New revenue order",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 2,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("158000"),
                }
            ],
        )

        summary = revenue_repository.get_revenue_summary(
            date_from=datetime(2026, 1, 4, 0, 0),
            date_to=datetime(2026, 1, 6, 23, 59),
        )

        assert summary["total_revenue"] == Decimal("158000")
        assert summary["total_orders"] == 1
        assert summary["total_books_sold"] == 2

    finally:
        session.rollback()
        session.close()

def test_get_best_selling_books_orders_by_quantity_desc() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)
        revenue_repository = RevenueRepository(session)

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

        order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 3, 14, 30),
            total_amount=Decimal("426000"),
            note="Best selling test",
            items=[
                {
                    "book_id": book_1.id,
                    "quantity": 3,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("237000"),
                },
                {
                    "book_id": book_2.id,
                    "quantity": 1,
                    "unit_price": Decimal("189000"),
                    "line_total": Decimal("189000"),
                },
            ],
        )

        best_selling_books = revenue_repository.get_best_selling_books()

        assert len(best_selling_books) >= 2

        first_book = best_selling_books[0]

        assert first_book["book_id"] == book_1.id
        assert first_book["title"] == "Nhà Giả Kim"
        assert first_book["author"] == "Paulo Coelho"
        assert first_book["category"] == "Tiểu thuyết"
        assert first_book["total_quantity"] == 3
        assert first_book["total_revenue"] == Decimal("237000")

    finally:
        session.rollback()
        session.close()


def test_get_best_selling_books_filters_by_date_range() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)
        revenue_repository = RevenueRepository(session)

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

        order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 1, 9, 0),
            total_amount=Decimal("79000"),
            note="Old best selling order",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 1,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("79000"),
                }
            ],
        )

        order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 5, 9, 0),
            total_amount=Decimal("158000"),
            note="New best selling order",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 2,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("158000"),
                }
            ],
        )

        best_selling_books = revenue_repository.get_best_selling_books(
            date_from=datetime(2026, 1, 4, 0, 0),
            date_to=datetime(2026, 1, 6, 23, 59),
        )

        assert len(best_selling_books) == 1
        assert best_selling_books[0]["book_id"] == book.id
        assert best_selling_books[0]["total_quantity"] == 2
        assert best_selling_books[0]["total_revenue"] == Decimal("158000")

    finally:
        session.rollback()
        session.close()


def test_get_daily_revenue_groups_orders_by_day() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)
        revenue_repository = RevenueRepository(session)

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

        order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 3, 9, 0),
            total_amount=Decimal("79000"),
            note="Daily revenue order 1",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 1,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("79000"),
                }
            ],
        )

        order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 3, 15, 0),
            total_amount=Decimal("158000"),
            note="Daily revenue order 2",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 2,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("158000"),
                }
            ],
        )

        order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 4, 10, 0),
            total_amount=Decimal("79000"),
            note="Daily revenue order 3",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 1,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("79000"),
                }
            ],
        )

        daily_revenue = revenue_repository.get_daily_revenue()

        day_2026_01_03 = next(
            item for item in daily_revenue if item["order_day"] == "2026-01-03"
        )

        day_2026_01_04 = next(
            item for item in daily_revenue if item["order_day"] == "2026-01-04"
        )

        assert day_2026_01_03["total_revenue"] == Decimal("237000")
        assert day_2026_01_03["total_orders"] == 2

        assert day_2026_01_04["total_revenue"] == Decimal("79000")
        assert day_2026_01_04["total_orders"] == 1

    finally:
        session.rollback()
        session.close()


def test_get_daily_revenue_filters_by_date_range() -> None:
    init_db()

    session = SessionLocal()

    try:
        customer_repository = CustomerRepository(session)
        book_repository = BookRepository(session)
        order_repository = OrderRepository(session)
        revenue_repository = RevenueRepository(session)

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

        order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 1, 9, 0),
            total_amount=Decimal("79000"),
            note="Old daily revenue order",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 1,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("79000"),
                }
            ],
        )

        order_repository.save_order_with_items(
            customer_id=customer.id,
            order_date=datetime(2026, 1, 5, 9, 0),
            total_amount=Decimal("158000"),
            note="New daily revenue order",
            items=[
                {
                    "book_id": book.id,
                    "quantity": 2,
                    "unit_price": Decimal("79000"),
                    "line_total": Decimal("158000"),
                }
            ],
        )

        daily_revenue = revenue_repository.get_daily_revenue(
            date_from=datetime(2026, 1, 4, 0, 0),
            date_to=datetime(2026, 1, 6, 23, 59),
        )

        assert len(daily_revenue) == 1
        assert daily_revenue[0]["order_day"] == "2026-01-05"
        assert daily_revenue[0]["total_revenue"] == Decimal("158000")
        assert daily_revenue[0]["total_orders"] == 1

    finally:
        session.rollback()
        session.close()