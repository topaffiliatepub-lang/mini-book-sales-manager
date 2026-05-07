from __future__ import annotations

from datetime import date, datetime
from typing import Any

import pandas as pd
import streamlit as st

from app.shared.exceptions import ValidationError


def _get_value(record: Any, keys: tuple[str, ...], default: Any = None) -> Any:
    """
    Read value from dict, SQLAlchemy Row/RowMapping, or ORM object.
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
    """
    Normalize supported date-like values to datetime.date.
    """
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


def _format_date(value: Any) -> str:
    normalized_date = _to_date(value)

    if normalized_date is None:
        return _to_text(value)

    return normalized_date.isoformat()


def _get_order_id(order: Any) -> Any:
    return _get_value(order, ("order_id", "id"), default=None)


def _get_order_date(order: Any) -> date | None:
    return _to_date(_get_value(order, ("order_date", "date"), default=None))


def _get_order_total_amount(order: Any) -> float:
    return _to_float(
        _get_value(
            order,
            ("total_amount", "total", "amount", "revenue"),
            default=0,
        )
    )


def _get_order_from_detail(detail: Any) -> Any:
    order = _get_value(detail, ("order",), default=None)

    if order is not None:
        return order

    return detail


def _get_customer_from_detail(detail: Any) -> Any:
    customer = _get_value(detail, ("customer",), default=None)

    if customer is not None:
        return customer

    order = _get_order_from_detail(detail)
    return _get_value(order, ("customer",), default=None)


def _get_items_from_detail(detail: Any) -> list[Any]:
    items = _get_value(detail, ("items", "order_items"), default=None)

    if items is not None:
        return list(items or [])

    order = _get_order_from_detail(detail)
    items = _get_value(order, ("items", "order_items"), default=[])

    return list(items or [])


def _get_customer_name_from_order(order: Any) -> str:
    direct_name = _to_text(
        _get_value(
            order,
            ("customer_name", "full_name", "name", "customer_full_name"),
            default="",
        )
    )

    if direct_name:
        return direct_name

    customer = _get_value(order, ("customer",), default=None)

    return _to_text(
        _get_value(
            customer,
            ("full_name", "name", "customer_name"),
            default="",
        )
    )


def _get_customer_phone_from_order(order: Any) -> str:
    direct_phone = _to_text(
        _get_value(
            order,
            ("customer_phone", "phone", "phone_number"),
            default="",
        )
    )

    if direct_phone:
        return direct_phone

    customer = _get_value(order, ("customer",), default=None)

    return _to_text(
        _get_value(
            customer,
            ("phone", "phone_number"),
            default="",
        )
    )


def _get_customer_name(customer: Any) -> str:
    return _to_text(
        _get_value(
            customer,
            ("full_name", "name", "customer_name"),
            default="",
        )
    )


def _get_customer_phone(customer: Any) -> str:
    return _to_text(
        _get_value(
            customer,
            ("phone", "phone_number"),
            default="",
        )
    )


def _get_customer_email(customer: Any) -> str:
    return _to_text(_get_value(customer, ("email",), default=""))


def _get_book_title_from_item(item: Any) -> str:
    direct_title = _to_text(
        _get_value(
            item,
            ("book_title", "title"),
            default="",
        )
    )

    if direct_title:
        return direct_title

    book = _get_value(item, ("book",), default=None)

    return _to_text(
        _get_value(
            book,
            ("title", "book_title"),
            default="",
        )
    )


def format_orders_for_table(orders: Any) -> list[dict[str, Any]]:
    """
    Normalize order list rows for Streamlit table display.
    """
    rows: list[dict[str, Any]] = []

    for order in orders or []:
        rows.append(
            {
                "Mã đơn": _get_order_id(order),
                "Ngày đặt": _format_date(_get_order_date(order)),
                "Khách hàng": _get_customer_name_from_order(order),
                "Số điện thoại": _get_customer_phone_from_order(order),
                "Tổng tiền": _get_order_total_amount(order),
                "Ghi chú": _to_text(_get_value(order, ("note", "notes"), default="")),
            }
        )

    return rows


def format_order_items_for_table(items: Any) -> list[dict[str, Any]]:
    """
    Normalize order item rows for order detail table.
    """
    rows: list[dict[str, Any]] = []

    for index, item in enumerate(items or [], start=1):
        quantity = _to_int(_get_value(item, ("quantity",), default=0))
        unit_price = _to_float(
            _get_value(item, ("unit_price", "price"), default=0)
        )

        line_total = _get_value(
            item,
            ("line_total", "total_price", "amount"),
            default=None,
        )

        if line_total is None:
            line_total = unit_price * quantity

        rows.append(
            {
                "Dòng": index,
                "Mã sách": _get_value(item, ("book_id",), default=None),
                "Tên sách": _get_book_title_from_item(item),
                "Số lượng": quantity,
                "Đơn giá": unit_price,
                "Thành tiền": _to_float(line_total),
            }
        )

    return rows


def build_order_select_label(order: Any) -> str:
    """
    Build label for order detail selectbox.

    Example:
    #100 — Nguyễn Văn A — 2026-01-31 — 268,000
    """
    order_id = _get_order_id(order)
    order_date = _format_date(_get_order_date(order))
    customer_name = _get_customer_name_from_order(order)
    total_amount = _format_money(_get_order_total_amount(order))

    if order_id is None:
        return f"{customer_name} — {order_date} — {total_amount}"

    return f"#{order_id} — {customer_name} — {order_date} — {total_amount}"


def order_matches_date_range(
    order: Any,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
) -> bool:
    """
    Check if order date is inside optional date range.
    """
    order_date = _get_order_date(order)

    if date_from is None and date_to is None:
        return True

    if order_date is None:
        return False

    if date_from is not None and order_date < date_from:
        return False

    if date_to is not None and order_date > date_to:
        return False

    return True


def order_matches_keyword(order: Any, keyword: str = "") -> bool:
    """
    Keyword filter across order id, customer name, phone, date and note.
    """
    keyword = keyword.strip().lower()

    if not keyword:
        return True

    searchable_text = " ".join(
        [
            _to_text(_get_order_id(order)),
            _format_date(_get_order_date(order)),
            _get_customer_name_from_order(order),
            _get_customer_phone_from_order(order),
            _to_text(_get_value(order, ("note", "notes"), default="")),
            _format_money(_get_order_total_amount(order)),
        ]
    ).lower()

    return keyword in searchable_text


def filter_orders(
    orders: Any,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    keyword: str = "",
) -> list[Any]:
    """
    Apply basic date range and keyword filter to order list.
    """
    filtered_orders: list[Any] = []

    for order in orders or []:
        if not order_matches_date_range(
            order,
            date_from=date_from,
            date_to=date_to,
        ):
            continue

        if not order_matches_keyword(order, keyword):
            continue

        filtered_orders.append(order)

    return filtered_orders


def render_order_filters() -> dict[str, Any]:
    """
    Render basic filters for order list.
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

    keyword = st.text_input(
        "Từ khóa",
        value="",
    )

    return {
        "date_from": date_from,
        "date_to": date_to,
        "keyword": keyword,
    }


def render_orders_table(orders: list[Any]) -> None:
    """
    Render order summary table.
    """
    rows = format_orders_for_table(orders)

    dataframe = pd.DataFrame(rows)

    st.dataframe(
        dataframe,
        use_container_width=True,
        hide_index=True,
    )


def render_order_detail(
    order_id: Any,
    order_service_module: Any | None = None,
) -> None:
    """
    Render full order detail.

    Args:
        order_id: Selected order id.
        order_service_module:
            Optional dependency injection for tests.
            Runtime uses app.application.services.order_service.
    """
    if order_service_module is None:
        from app.application.services import order_service as order_service_module

    st.subheader("Chi tiết đơn hàng")

    if order_id is None or order_id == "":
        st.error("Vui lòng chọn đơn hàng hợp lệ.")
        return

    try:
        detail = order_service_module.get_order_detail(order_id)
    except ValidationError as exc:
        st.error(str(exc))
        return
    except Exception as exc:
        st.error(f"Lỗi khi tải chi tiết đơn hàng: {exc}")
        return

    if detail is None:
        st.error(f"Không tìm thấy đơn hàng #{order_id}.")
        return

    order = _get_order_from_detail(detail)
    customer = _get_customer_from_detail(detail)
    items = _get_items_from_detail(detail)

    detail_order_id = _get_order_id(order) or order_id
    order_date = _format_date(_get_order_date(order))
    note = _to_text(_get_value(order, ("note", "notes"), default=""))

    total_amount = _get_order_total_amount(order)
    if total_amount == 0:
        total_amount = _to_float(
            _get_value(detail, ("total_amount", "total"), default=0)
        )

    customer_name = _get_customer_name_from_order(order)
    if not customer_name:
        customer_name = _get_customer_name(customer)

    customer_phone = _get_customer_phone(customer)
    customer_email = _get_customer_email(customer)

    st.markdown(f"**Mã đơn:** #{detail_order_id}")
    st.markdown(f"**Ngày đặt:** {order_date}")
    st.markdown(f"**Khách hàng:** {customer_name}")

    if customer_phone:
        st.markdown(f"**Số điện thoại:** {customer_phone}")

    if customer_email:
        st.markdown(f"**Email:** {customer_email}")

    if note:
        st.markdown(f"**Ghi chú:** {note}")

    item_rows = format_order_items_for_table(items)

    if not item_rows:
        st.warning("Đơn hàng này chưa có dòng sách.")
    else:
        st.markdown("### Sách trong đơn")
        dataframe = pd.DataFrame(item_rows)

        st.dataframe(
            dataframe,
            use_container_width=True,
            hide_index=True,
        )

    st.success(f"Tổng tiền đơn hàng: {_format_money(total_amount)} VND")


def render_orders_page(order_service_module: Any | None = None) -> None:
    """
    Render orders page.

    UI-ORD-005:
    - Call order_service.list_orders()
    - Render table order summary
    - Empty state when there is no order
    - Basic date range and keyword filtering
    - Empty filtered state when no row matches filter

    UI-ORD-006:
    - Select order from filtered list
    - Call order_service.get_order_detail(order_id)
    - Render order detail
    """
    if order_service_module is None:
        from app.application.services import order_service as order_service_module

    st.header("Danh sách đơn")
    st.caption("Xem các đơn đã tạo, lọc cơ bản và xem chi tiết đơn hàng.")

    try:
        orders = list(order_service_module.list_orders() or [])
    except Exception as exc:
        st.error(f"Lỗi khi tải danh sách đơn hàng: {exc}")
        return

    if not orders:
        st.info("Chưa có đơn hàng nào. Hãy tạo đơn hàng trước.")
        return

    filters = render_order_filters()

    date_from = filters["date_from"]
    date_to = filters["date_to"]
    keyword = filters["keyword"]

    if date_from is not None and date_to is not None and date_from > date_to:
        st.error("Từ ngày không được lớn hơn Đến ngày.")
        return

    filtered_orders = filter_orders(
        orders,
        date_from=date_from,
        date_to=date_to,
        keyword=keyword,
    )

    st.subheader("Danh sách đơn hàng")

    if not filtered_orders:
        st.info("Không có đơn hàng phù hợp với bộ lọc.")
        return

    render_orders_table(filtered_orders)

    order_options = {
        build_order_select_label(order): _get_order_id(order)
        for order in filtered_orders
    }

    selected_label = st.selectbox(
        "Chọn đơn hàng để xem chi tiết",
        options=list(order_options.keys()),
        index=0,
    )

    selected_order_id = order_options[selected_label]

    render_order_detail(
        selected_order_id,
        order_service_module=order_service_module,
    )