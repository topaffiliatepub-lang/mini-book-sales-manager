from __future__ import annotations

from datetime import date, datetime
from typing import Any

import pandas as pd
import streamlit as st

from app.shared.exceptions import ValidationError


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


def _to_text(value: Any) -> str:
    if value is None:
        return ""

    return str(value).strip()


def _to_float(value: Any) -> float:
    if value is None or value == "":
        return 0.0

    return float(value)


def _to_int(value: Any) -> int:
    if value is None or value == "":
        return 0

    return int(value)


def _format_money(value: Any) -> str:
    return f"{_to_float(value):,.0f}"


def _to_date(value: Any) -> date | None:
    if value is None or value == "":
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        value = value.strip()

        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                continue

    return None


def get_total_revenue(summary: Any) -> float:
    return _to_float(
        _get_value(
            summary,
            ("total_revenue", "revenue", "total_amount", "amount"),
            default=0,
        )
    )


def get_order_count(summary: Any) -> int:
    return _to_int(
        _get_value(
            summary,
            ("order_count", "total_orders", "orders_count", "number_of_orders"),
            default=0,
        )
    )


def get_total_quantity(summary: Any) -> int:
    return _to_int(
        _get_value(
            summary,
            (
                "total_quantity",
                "total_books_sold",
                "books_sold",
                "item_quantity",
                "quantity_sold",
            ),
            default=0,
        )
    )


def get_best_selling_books(summary: Any) -> list[Any]:
    books = _get_value(
        summary,
        ("best_selling_books", "best_selling", "top_books", "best_sellers"),
        default=[],
    )

    return list(books or [])


def get_top_book_name(summary: Any) -> str:
    best_selling_books = get_best_selling_books(summary)

    if not best_selling_books:
        return "-"

    first_book = best_selling_books[0]

    return _to_text(
        _get_value(
            first_book,
            ("book_title", "title", "name"),
            default="-",
        )
    )


def format_best_selling_books_for_table(books: Any) -> list[dict[str, Any]]:
    """
    Normalize best-selling book data for display table.
    """
    rows: list[dict[str, Any]] = []

    for book in books or []:
        quantity = _to_int(
            _get_value(
                book,
                ("quantity_sold", "total_quantity", "quantity", "sold_quantity"),
                default=0,
            )
        )

        revenue = _to_float(
            _get_value(
                book,
                ("revenue", "total_revenue", "total_amount", "amount"),
                default=0,
            )
        )

        rows.append(
            {
                "Mã sách": _get_value(book, ("book_id", "id"), default=None),
                "Tên sách": _to_text(
                    _get_value(book, ("book_title", "title", "name"), default="")
                ),
                "Số lượng bán": quantity,
                "Doanh thu": revenue,
            }
        )

    return rows


def render_revenue_filters() -> dict[str, date | None]:
    """
    Render optional date range filters.
    """
    st.subheader("Bộ lọc")

    date_from = st.date_input(
        "Từ ngày",
        value=None,
    )

    date_to = st.date_input(
        "Đến ngày",
        value=None,
    )

    return {
        "date_from": date_from,
        "date_to": date_to,
    }


def validate_revenue_filter_date_range(
    date_from: date | None,
    date_to: date | None,
) -> bool:
    """
    Validate date range in UI.

    Returns:
        True if valid.
        False if invalid and error was rendered.
    """
    if date_from is not None and date_to is not None and date_from > date_to:
        st.error("Từ ngày không được lớn hơn Đến ngày.")
        return False

    return True


def load_dashboard_summary(
    revenue_service_module: Any,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
) -> dict[str, Any]:
    """
    Load dashboard summary from revenue service.

    Preferred service signature:
        get_dashboard_summary(date_from=None, date_to=None)

    A small fallback supports positional signature if the current service was
    implemented that way.
    """
    try:
        summary = revenue_service_module.get_dashboard_summary(
            date_from=date_from,
            date_to=date_to,
        )
    except TypeError as exc:
        message = str(exc)

        if "unexpected keyword" not in message and "positional" not in message:
            raise

        summary = revenue_service_module.get_dashboard_summary(date_from, date_to)

    return dict(summary or {})


def render_revenue_kpis(summary: Any) -> None:
    """
    Render KPI cards.
    """
    total_revenue = get_total_revenue(summary)
    order_count = get_order_count(summary)
    total_quantity = get_total_quantity(summary)
    top_book_name = get_top_book_name(summary)

    columns = st.columns(4)

    columns[0].metric("Tổng doanh thu", f"{_format_money(total_revenue)} VND")
    columns[1].metric("Số đơn", order_count)
    columns[2].metric("Số lượng sách bán", total_quantity)
    columns[3].metric("Sách bán chạy", top_book_name)


def render_best_selling_books_table(summary: Any) -> None:
    """
    Render best-selling book table.
    """
    best_selling_books = get_best_selling_books(summary)
    rows = format_best_selling_books_for_table(best_selling_books)

    st.subheader("Sách bán chạy")

    if not rows:
        st.info("Chưa có dữ liệu sách bán chạy.")
        return

    dataframe = pd.DataFrame(rows)

    st.dataframe(
        dataframe,
        use_container_width=True,
        hide_index=True,
    )


def render_revenue_page(revenue_service_module: Any | None = None) -> None:
    """
    Render basic revenue dashboard.

    UI-REV-001 scope:
    - optional date range
    - KPI summary
    - best-selling books table
    - empty state when revenue/order count is zero
    - invalid date range error
    """
    if revenue_service_module is None:
        from app.application.services import revenue_service as revenue_service_module

    st.header("Doanh thu")
    st.caption("Xem tổng doanh thu, số đơn, số lượng sách bán và sách bán chạy.")

    filters = render_revenue_filters()

    date_from = _to_date(filters["date_from"])
    date_to = _to_date(filters["date_to"])

    if not validate_revenue_filter_date_range(date_from, date_to):
        return

    try:
        summary = load_dashboard_summary(
            revenue_service_module,
            date_from=date_from,
            date_to=date_to,
        )
    except ValidationError as exc:
        st.error(str(exc))
        return
    except Exception as exc:
        st.error(f"Lỗi khi tải dữ liệu doanh thu: {exc}")
        return

    render_revenue_kpis(summary)

    if get_order_count(summary) == 0 and get_total_revenue(summary) == 0:
        st.info("Chưa có đơn hàng nào trong khoảng thời gian này. Doanh thu hiện là 0.")

    render_best_selling_books_table(summary)