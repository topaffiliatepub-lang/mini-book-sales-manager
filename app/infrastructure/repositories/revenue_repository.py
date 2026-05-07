from __future__ import annotations

from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.infrastructure.models import Book, Order, OrderItem


class RevenueRepository:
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

        This is database-agnostic and avoids comparing DATE/TEXT values when
        switching from SQLite to PostgreSQL.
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
        date_from: date | datetime | None = None,
        date_to: date | datetime | None = None,
    ) -> list[Any]:
        """
        Build order_date filter conditions using datetime boundaries.

        This keeps filtering consistent across SQLite and PostgreSQL.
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

    def get_revenue_summary(
        self,
        date_from: date | datetime | None = None,
        date_to: date | datetime | None = None,
    ) -> dict[str, Any]:
        """
        Return revenue summary.

        Expected integration-test output:
        - total_revenue: Decimal
        - total_orders: int
        - total_quantity: int

        Extra aliases for service/UI compatibility:
        - order_count
        - total_books_sold
        """
        order_conditions = self._build_order_date_conditions(
            date_from=date_from,
            date_to=date_to,
        )

        revenue_stmt = select(
            func.coalesce(
                func.sum(Order.total_amount),
                Decimal("0"),
            ).label("total_revenue"),
            func.count(Order.id).label("total_orders"),
        )

        if order_conditions:
            revenue_stmt = revenue_stmt.where(*order_conditions)

        revenue_row = self.session.execute(revenue_stmt).one()

        quantity_stmt = (
            select(
                func.coalesce(
                    func.sum(OrderItem.quantity),
                    0,
                ).label("total_quantity")
            )
            .join(Order, Order.id == OrderItem.order_id)
        )

        if order_conditions:
            quantity_stmt = quantity_stmt.where(*order_conditions)

        total_quantity = self.session.execute(quantity_stmt).scalar_one()

        total_revenue = revenue_row.total_revenue or Decimal("0")
        total_orders = int(revenue_row.total_orders or 0)
        total_quantity = int(total_quantity or 0)

        return {
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "total_quantity": total_quantity,

            # Aliases used by revenue_service / revenue_page.
            "order_count": total_orders,
            "total_books_sold": total_quantity,
        }

    def get_best_selling_books(
        self,
        date_from: date | datetime | None = None,
        date_to: date | datetime | None = None,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        """
        Return best-selling books ordered by quantity sold descending.

        Expected integration-test output:
        - book_id
        - title
        - author
        - category
        - total_quantity
        - total_revenue

        Extra aliases for service/UI compatibility:
        - book_title
        - quantity_sold
        - revenue
        """
        order_conditions = self._build_order_date_conditions(
            date_from=date_from,
            date_to=date_to,
        )

        total_quantity_expr = func.coalesce(
            func.sum(OrderItem.quantity),
            0,
        ).label("total_quantity")

        total_revenue_expr = func.coalesce(
            func.sum(OrderItem.line_total),
            Decimal("0"),
        ).label("total_revenue")

        stmt = (
            select(
                Book.id.label("book_id"),
                Book.title.label("title"),
                Book.author.label("author"),
                Book.category.label("category"),
                total_quantity_expr,
                total_revenue_expr,
            )
            .join(OrderItem, OrderItem.book_id == Book.id)
            .join(Order, Order.id == OrderItem.order_id)
            .group_by(
                Book.id,
                Book.title,
                Book.author,
                Book.category,
            )
            .order_by(
                total_quantity_expr.desc(),
                total_revenue_expr.desc(),
                Book.id.asc(),
            )
            .limit(limit)
        )

        if order_conditions:
            stmt = stmt.where(*order_conditions)

        rows = self.session.execute(stmt).all()

        result: list[dict[str, Any]] = []

        for row in rows:
            total_quantity = int(row.total_quantity or 0)
            total_revenue = row.total_revenue or Decimal("0")

            result.append(
                {
                    "book_id": row.book_id,
                    "title": row.title,
                    "author": row.author,
                    "category": row.category,
                    "total_quantity": total_quantity,
                    "total_revenue": total_revenue,

                    # Aliases used by revenue_service / revenue_page.
                    "book_title": row.title,
                    "quantity_sold": total_quantity,
                    "revenue": total_revenue,
                }
            )

        return result

    def get_daily_revenue(
        self,
        date_from: date | datetime | None = None,
        date_to: date | datetime | None = None,
    ) -> list[dict[str, Any]]:
        """
        Return daily revenue grouped by order day.

        Expected integration-test output:
        - order_day
        - total_revenue
        - total_orders

        Extra aliases for service/UI compatibility:
        - order_date
        - date
        - order_count
        """
        order_conditions = self._build_order_date_conditions(
            date_from=date_from,
            date_to=date_to,
        )

        order_day_expr = func.date(Order.order_date).label("order_day")

        stmt = (
            select(
                order_day_expr,
                func.coalesce(
                    func.sum(Order.total_amount),
                    Decimal("0"),
                ).label("total_revenue"),
                func.count(Order.id).label("total_orders"),
            )
            .group_by(order_day_expr)
            .order_by(order_day_expr.asc())
        )

        if order_conditions:
            stmt = stmt.where(*order_conditions)

        rows = self.session.execute(stmt).all()

        result: list[dict[str, Any]] = []

        for row in rows:
            total_orders = int(row.total_orders or 0)
            total_revenue = row.total_revenue or Decimal("0")

            result.append(
                {
                    "order_day": row.order_day,
                    "total_revenue": total_revenue,
                    "total_orders": total_orders,

                    # Aliases used by revenue_service / revenue_page.
                    "order_date": row.order_day,
                    "date": row.order_day,
                    "order_count": total_orders,
                }
            )

        return result