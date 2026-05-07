from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.infrastructure.models import Customer, Order, OrderItem


class OrderRepository:
    """
    Repository for accessing orders and order_items tables.

    This repository only handles database operations.
    It does not validate business rules and does not render UI.
    """

    def __init__(self, session: Session) -> None:
        self.session = session

    def add_order_header(
        self,
        *,
        customer_id: int,
        order_date: datetime,
        total_amount: Decimal,
        note: str | None = None,
    ) -> Order:
        """
        Add an order header to the current database session.

        This method only creates a row in the orders table.
        It does not create order_items.

        The caller is responsible for committing or rolling back the transaction.
        """

        order = Order(
            customer_id=customer_id,
            order_date=order_date,
            total_amount=total_amount,
            note=note,
        )

        self.session.add(order)
        self.session.flush()

        return order

    def add_order_items(
        self,
        *,
        order_id: int,
        items: list[dict[str, int | Decimal]],
    ) -> list[OrderItem]:
        """
        Add multiple order item rows to the current database session.

        Expected item format:
        {
            "book_id": 1,
            "quantity": 2,
            "unit_price": Decimal("79000"),
            "line_total": Decimal("158000"),
        }

        The caller is responsible for validating business rules before calling this method.
        The caller is responsible for committing or rolling back the transaction.
        """

        order_items: list[OrderItem] = []

        for item in items:
            order_item = OrderItem(
                order_id=order_id,
                book_id=int(item["book_id"]),
                quantity=int(item["quantity"]),
                unit_price=Decimal(str(item["unit_price"])),
                line_total=Decimal(str(item["line_total"])),
            )

            self.session.add(order_item)
            order_items.append(order_item)

        self.session.flush()

        return order_items

    def save_order_with_items(
        self,
        *,
        customer_id: int,
        order_date: datetime,
        total_amount: Decimal,
        items: list[dict[str, int | Decimal]],
        note: str | None = None,
    ) -> Order:
        """
        Save an order header and its order items as one atomic unit.

        If any item fails to save, the whole session transaction is rolled back.
        This prevents partial data such as:
        - order exists but order_items do not exist
        - some order_items exist but not all

        This method does not commit on success.
        The caller/service decides when to commit.
        """

        try:
            order = self.add_order_header(
                customer_id=customer_id,
                order_date=order_date,
                total_amount=total_amount,
                note=note,
            )

            self.add_order_items(
                order_id=order.id,
                items=items,
            )

            self.session.flush()

            return order

        except Exception:
            self.session.rollback()
            raise

    def list_orders(
        self,
        *,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        keyword: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Return order summaries for the order list screen.
        """

        statement = (
            select(
                Order.id.label("order_id"),
                Order.order_date.label("order_date"),
                Customer.id.label("customer_id"),
                Customer.full_name.label("customer_name"),
                Customer.phone.label("customer_phone"),
                Order.total_amount.label("total_amount"),
                Order.note.label("note"),
            )
            .join(Customer, Order.customer_id == Customer.id)
        )

        if date_from is not None:
            statement = statement.where(Order.order_date >= date_from)

        if date_to is not None:
            statement = statement.where(Order.order_date <= date_to)

        if keyword is not None and keyword.strip():
            keyword_pattern = f"%{keyword.strip()}%"
            statement = statement.where(
                or_(
                    Customer.full_name.ilike(keyword_pattern),
                    Customer.phone.ilike(keyword_pattern),
                )
            )

        statement = statement.order_by(Order.order_date.desc(), Order.id.desc())

        rows = self.session.execute(statement).mappings().all()

        return [dict(row) for row in rows]

    def get_order_detail(self, order_id: int) -> dict[str, Any] | None:
        """
        Return full detail of one order.

        Result format:
        {
            "order": {...},
            "customer": {...},
            "items": [...],
            "total_quantity": 2,
        }

        Returns None if the order does not exist.
        """

        statement = (
            select(Order)
            .options(
                selectinload(Order.customer),
                selectinload(Order.items).selectinload(OrderItem.book),
            )
            .where(Order.id == order_id)
        )

        order = self.session.scalars(statement).one_or_none()

        if order is None:
            return None

        items: list[dict[str, Any]] = []

        for item in order.items:
            items.append(
                {
                    "order_item_id": item.id,
                    "book_id": item.book_id,
                    "book_title": item.book.title,
                    "book_author": item.book.author,
                    "book_category": item.book.category,
                    "quantity": item.quantity,
                    "unit_price": item.unit_price,
                    "line_total": item.line_total,
                }
            )

        total_quantity = sum(item["quantity"] for item in items)

        return {
            "order": {
                "order_id": order.id,
                "order_date": order.order_date,
                "total_amount": order.total_amount,
                "note": order.note,
            },
            "customer": {
                "customer_id": order.customer.id,
                "full_name": order.customer.full_name,
                "phone": order.customer.phone,
                "email": order.customer.email,
                "address": order.customer.address,
                "note": order.customer.note,
            },
            "items": items,
            "total_quantity": total_quantity,
        }