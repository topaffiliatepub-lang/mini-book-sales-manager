from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.infrastructure.database import SessionLocal
from app.infrastructure.repositories.revenue_repository import RevenueRepository
from app.shared.exceptions import ValidationError


def _to_date(value: Any) -> date | None:
    """
    Normalize optional date input.

    Supported:
    - None
    - date
    - datetime
    - string YYYY-MM-DD
    - string DD/MM/YYYY
    - string DD-MM-YYYY
    """
    if value is None or value == "":
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        value = value.strip()

        for date_format in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
            try:
                return datetime.strptime(value, date_format).date()
            except ValueError:
                continue

    raise ValidationError("Ngày không hợp lệ. Vui lòng nhập đúng định dạng ngày.")


def _to_float(value: Any) -> float:
    if value is None or value == "":
        return 0.0

    return float(value)


def _to_int(value: Any) -> int:
    if value is None or value == "":
        return 0

    return int(value)


def _get_value(record: Any, keys: tuple[str, ...], default: Any = None) -> Any:
    """
    Read value from dict, SQLAlchemy Row/RowMapping, or normal object.
    """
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


def validate_date_range(
    date_from: Any = None,
    date_to: Any = None,
) -> tuple[date | None, date | None]:
    """
    Validate and normalize optional revenue date range.
    """
    normalized_date_from = _to_date(date_from)
    normalized_date_to = _to_date(date_to)

    if (
        normalized_date_from is not None
        and normalized_date_to is not None
        and normalized_date_from > normalized_date_to
    ):
        raise ValidationError("Ngày bắt đầu không được lớn hơn ngày kết thúc.")

    return normalized_date_from, normalized_date_to


def _normalize_revenue_summary(summary: Any) -> dict[str, Any]:
    """
    Normalize repository revenue summary.

    Supports possible keys:
    - total_revenue / revenue / total_amount
    - order_count / total_orders
    - total_books_sold / total_quantity / books_sold
    """
    total_revenue = _get_value(
        summary,
        ("total_revenue", "revenue", "total_amount", "amount"),
        default=0,
    )

    order_count = _get_value(
        summary,
        ("order_count", "total_orders", "orders_count", "number_of_orders"),
        default=0,
    )

    total_books_sold = _get_value(
        summary,
        (
            "total_books_sold",
            "total_quantity",
            "books_sold",
            "item_quantity",
            "quantity_sold",
        ),
        default=0,
    )

    return {
        "total_revenue": _to_float(total_revenue),
        "order_count": _to_int(order_count),
        "total_books_sold": _to_int(total_books_sold),

        # Alias for UI code that may already read total_quantity.
        "total_quantity": _to_int(total_books_sold),
    }


def _normalize_dashboard_summary(
    *,
    summary: Any,
    best_selling_books: Any,
    daily_revenue: Any,
    date_from: date | None,
    date_to: date | None,
) -> dict[str, Any]:
    """
    Build final service output contract.
    """
    normalized_summary = _normalize_revenue_summary(summary)

    return {
        "date_from": date_from,
        "date_to": date_to,
        "total_revenue": normalized_summary["total_revenue"],
        "order_count": normalized_summary["order_count"],
        "total_books_sold": normalized_summary["total_books_sold"],
        "total_quantity": normalized_summary["total_quantity"],
        "best_selling_books": list(best_selling_books or []),
        "daily_revenue": list(daily_revenue or []),
    }

def _get_dashboard_summary_from_repository(
    repository: RevenueRepository,
    *,
    date_from: date | None,
    date_to: date | None,
    best_selling_limit: int,
) -> dict[str, Any]:
    """
    Call RevenueRepository methods and normalize result.

    Expected repository methods:
    - get_revenue_summary(date_from=None, date_to=None)
    - get_best_selling_books(date_from=None, date_to=None, limit=5)
    - get_daily_revenue(date_from=None, date_to=None)
    """
    summary = repository.get_revenue_summary(date_from, date_to)

    best_selling_books = repository.get_best_selling_books(
        date_from,
        date_to,
        best_selling_limit,
    )

    daily_revenue = repository.get_daily_revenue(date_from, date_to)

    return _normalize_dashboard_summary(
        summary=summary,
        best_selling_books=best_selling_books,
        daily_revenue=daily_revenue,
        date_from=date_from,
        date_to=date_to,
    )


def get_dashboard_summary(
    date_from: Any = None,
    date_to: Any = None,
    *,
    best_selling_limit: int = 5,
    repository: RevenueRepository | None = None,
) -> dict[str, Any]:
    """
    Get revenue dashboard summary.

    Returns:
        {
            "total_revenue": float,
            "order_count": int,
            "total_books_sold": int,
            "total_quantity": int,
            "best_selling_books": list,
            "daily_revenue": list,
        }
    """
    normalized_date_from, normalized_date_to = validate_date_range(
        date_from,
        date_to,
    )

    if best_selling_limit <= 0:
        raise ValidationError("Số lượng sách bán chạy cần lấy phải lớn hơn 0.")

    if repository is not None:
        return _get_dashboard_summary_from_repository(
            repository,
            date_from=normalized_date_from,
            date_to=normalized_date_to,
            best_selling_limit=best_selling_limit,
        )

    with SessionLocal() as session:
        revenue_repository = RevenueRepository(session)

        return _get_dashboard_summary_from_repository(
            revenue_repository,
            date_from=normalized_date_from,
            date_to=normalized_date_to,
            best_selling_limit=best_selling_limit,
        )