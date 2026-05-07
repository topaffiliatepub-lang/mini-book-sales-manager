from __future__ import annotations

from datetime import date, datetime, time
from typing import Any

from sqlalchemy import func, literal, select
from sqlalchemy.orm import Session

from app.infrastructure.models import Book, Customer, Order, OrderItem


class ExportRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def _normalize_filter_datetime(
        self,
        value: date | datetime | None = None,
        *,
        end_of_day: bool = False,
    ) -> datetime | None:
        """
        Normalize optional date/datetime filter to datetime boundary.

        - date_from -> 00:00:00
        - date_to   -> 23:59:59.999999

        This avoids DB-specific DATE/TEXT comparison issues and works well for
        both SQLite and PostgreSQL.
        """
        if value is None:
            return None

        if isinstance(value, datetime):
            return value

        if isinstance(value, date):
            boundary_time = time.max if end_of_day else time.min
            return datetime.combine(value, boundary_time)

        raise TypeError("date_from/date_to phải là date, datetime hoặc None.")

    def _build_order_date_conditions(
        self,
        *,
        date_from: date | datetime | None = None,
        date_to: date | datetime | None = None,
    ) -> list[Any]:
        """
        Build date-range conditions using datetime boundaries.

        This keeps same-day rows included correctly and stays DB-agnostic.
        """
        conditions: list[Any] = []

        normalized_date_from = self._normalize_filter_datetime(
            date_from,
            end_of_day=False,
        )
        normalized_date_to = self._normalize_filter_datetime(
            date_to,
            end_of_day=True,
        )

        if normalized_date_from is not None:
            conditions.append(Order.order_date >= normalized_date_from)

        if normalized_date_to is not None:
            conditions.append(Order.order_date <= normalized_date_to)

        return conditions

    def _column_or_literal(
        self,
        model: type[Any],
        attr_name: str,
        label_name: str,
        default: Any,
    ) -> Any:
        """
        Return model column if it exists, otherwise return a SQL literal with
        the provided default value.

        This keeps repository output stable even when some optional columns
        (isbn, note, created_at, updated_at, ...) are not present on the model.
        """
        column = getattr(model, attr_name, None)

        if column is None:
            return literal(default).label(label_name)

        return column.label(label_name)

    def get_orders_for_export(
        self,
        *,
        date_from: date | datetime | None = None,
        date_to: date | datetime | None = None,
    ) -> list[dict[str, Any]]:
        """
        Return orders for export.

        Keys kept for compatibility with both service and integration tests:
        - order_id
        - customer_id
        - order_date
        - created_at
        - updated_at
        - total_amount
        - note
        """
        conditions = self._build_order_date_conditions(
            date_from=date_from,
            date_to=date_to,
        )

        stmt = (
            select(
                Order.id.label("order_id"),
                Order.customer_id.label("customer_id"),
                Order.order_date.label("order_date"),
                self._column_or_literal(
                    Order,
                    "created_at",
                    "created_at",
                    None,
                ),
                self._column_or_literal(
                    Order,
                    "updated_at",
                    "updated_at",
                    None,
                ),
                Order.total_amount.label("total_amount"),
                self._column_or_literal(
                    Order,
                    "note",
                    "note",
                    "",
                ),
            )
            .order_by(Order.order_date.asc(), Order.id.asc())
        )

        if conditions:
            stmt = stmt.where(*conditions)

        rows = self.session.execute(stmt).all()

        return [
            {
                "order_id": row.order_id,
                "customer_id": row.customer_id,
                "order_date": row.order_date,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
                "total_amount": row.total_amount,
                "note": row.note,
            }
            for row in rows
        ]

    def get_order_items_for_export(
        self,
        order_ids: list[int] | tuple[int, ...],
    ) -> list[dict[str, Any]]:
        """
        Return order items for selected orders.

        Includes created_at / updated_at for test compatibility.
        """
        if not order_ids:
            return []

        stmt = (
            select(
                OrderItem.id.label("order_item_id"),
                OrderItem.order_id.label("order_id"),
                OrderItem.book_id.label("book_id"),
                OrderItem.quantity.label("quantity"),
                OrderItem.unit_price.label("unit_price"),
                OrderItem.line_total.label("line_total"),
                self._column_or_literal(
                    OrderItem,
                    "created_at",
                    "created_at",
                    None,
                ),
                self._column_or_literal(
                    OrderItem,
                    "updated_at",
                    "updated_at",
                    None,
                ),
            )
            .where(OrderItem.order_id.in_(order_ids))
            .order_by(OrderItem.order_id.asc(), OrderItem.id.asc())
        )

        rows = self.session.execute(stmt).all()

        return [
            {
                "order_item_id": row.order_item_id,
                "order_id": row.order_id,
                "book_id": row.book_id,
                "quantity": row.quantity,
                "unit_price": row.unit_price,
                "line_total": row.line_total,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            }
            for row in rows
        ]

    def get_customers_for_export(
        self,
        customer_ids: list[int] | tuple[int, ...],
    ) -> list[dict[str, Any]]:
        """
        Return customers related to selected orders.

        Includes note / created_at / updated_at for integration-test
        compatibility.
        """
        if not customer_ids:
            return []

        stmt = (
            select(
                Customer.id.label("customer_id"),
                Customer.full_name.label("full_name"),
                Customer.phone.label("phone"),
                self._column_or_literal(
                    Customer,
                    "email",
                    "email",
                    "",
                ),
                self._column_or_literal(
                    Customer,
                    "address",
                    "address",
                    "",
                ),
                self._column_or_literal(
                    Customer,
                    "note",
                    "note",
                    "",
                ),
                self._column_or_literal(
                    Customer,
                    "created_at",
                    "created_at",
                    None,
                ),
                self._column_or_literal(
                    Customer,
                    "updated_at",
                    "updated_at",
                    None,
                ),
            )
            .where(Customer.id.in_(customer_ids))
            .order_by(Customer.id.asc())
        )

        rows = self.session.execute(stmt).all()

        return [
            {
                "customer_id": row.customer_id,
                "full_name": row.full_name,
                "phone": row.phone,
                "email": row.email,
                "address": row.address,
                "note": row.note,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            }
            for row in rows
        ]

    def get_books_for_export(
        self,
        book_ids: list[int] | tuple[int, ...],
    ) -> list[dict[str, Any]]:
        """
        Return books related to selected orders.

        Stable output keys:
        - book_id
        - title
        - author
        - category
        - isbn
        - selling_price
        - status
        - note
        - created_at
        - updated_at

        If a field is absent on the Book model, a safe default is returned.
        """
        if not book_ids:
            return []

        stmt = (
            select(
                Book.id.label("book_id"),
                Book.title.label("title"),
                self._column_or_literal(
                    Book,
                    "author",
                    "author",
                    "",
                ),
                self._column_or_literal(
                    Book,
                    "category",
                    "category",
                    "",
                ),
                self._column_or_literal(
                    Book,
                    "isbn",
                    "isbn",
                    "",
                ),
                Book.selling_price.label("selling_price"),
                self._column_or_literal(
                    Book,
                    "status",
                    "status",
                    "",
                ),
                self._column_or_literal(
                    Book,
                    "note",
                    "note",
                    "",
                ),
                self._column_or_literal(
                    Book,
                    "created_at",
                    "created_at",
                    None,
                ),
                self._column_or_literal(
                    Book,
                    "updated_at",
                    "updated_at",
                    None,
                ),
            )
            .where(Book.id.in_(book_ids))
            .order_by(Book.id.asc())
        )

        rows = self.session.execute(stmt).all()

        return [
            {
                "book_id": row.book_id,
                "title": row.title,
                "author": row.author,
                "category": row.category,
                "isbn": row.isbn,
                "selling_price": row.selling_price,
                "status": row.status,
                "note": row.note,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            }
            for row in rows
        ]