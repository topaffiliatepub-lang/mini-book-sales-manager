from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import streamlit as st

from app.shared.exceptions import ValidationError


OrderFormOptions = dict[str, list[Any]]
OrderItemInput = dict[str, Any]
OrderPreview = dict[str, Any]


MIN_ORDER_ITEM_ROWS = 1
MAX_ORDER_ITEM_ROWS = 10
DEFAULT_ORDER_ITEM_ROWS = 1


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


def _get_customer_id(customer: Any) -> Any:
    return _get_value(customer, ("customer_id", "id"), default=None)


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


def _get_book_id(book: Any) -> Any:
    return _get_value(book, ("book_id", "id"), default=None)


def _get_book_title(book: Any) -> str:
    return _to_text(_get_value(book, ("title", "book_title"), default=""))


def _get_book_price(book: Any) -> float:
    return _to_float(
        _get_value(
            book,
            ("selling_price", "price", "unit_price"),
            default=0,
        )
    )


def _get_order_id(order: Any) -> Any:
    return _get_value(order, ("order_id", "id"), default=None)


def build_customer_select_label(customer: Any) -> str:
    customer_id = _get_customer_id(customer)
    name = _get_customer_name(customer)
    phone = _get_customer_phone(customer)

    if customer_id is None:
        return f"{name} — {phone}"

    return f"#{customer_id} — {name} — {phone}"


def build_book_select_label(book: Any) -> str:
    book_id = _get_book_id(book)
    title = _get_book_title(book)
    price = _get_book_price(book)

    price_text = _format_money(price)

    if book_id is None:
        return f"{title} — {price_text}"

    return f"#{book_id} — {title} — {price_text}"


def normalize_order_item_row_count(value: Any) -> int:
    try:
        row_count = _to_int(value)
    except (TypeError, ValueError):
        return DEFAULT_ORDER_ITEM_ROWS

    if row_count < MIN_ORDER_ITEM_ROWS:
        return MIN_ORDER_ITEM_ROWS

    if row_count > MAX_ORDER_ITEM_ROWS:
        return MAX_ORDER_ITEM_ROWS

    return row_count


def load_order_form_options(
    *,
    customer_service_module: Any,
    book_service_module: Any,
) -> OrderFormOptions:
    customers = customer_service_module.list_customers()
    active_books = book_service_module.list_active_books()

    return {
        "customers": list(customers or []),
        "active_books": list(active_books or []),
    }


def preview_order_totals(order_items: list[OrderItemInput]) -> OrderPreview:
    preview_items: list[dict[str, Any]] = []
    errors: list[str] = []
    total_amount = 0.0

    for item in order_items:
        row_number = _to_int(item.get("row_number", 0))
        book_id = item.get("book_id")
        book_title = _to_text(item.get("book_title"))
        unit_price = _to_float(item.get("unit_price", 0))
        quantity = _to_int(item.get("quantity", 0))

        if book_id is None:
            errors.append(f"Dòng {row_number}: chưa chọn sách hợp lệ.")

        if quantity <= 0:
            errors.append(f"Dòng {row_number}: số lượng phải lớn hơn 0.")

        line_total = unit_price * quantity if quantity > 0 else 0.0

        preview_items.append(
            {
                "row_number": row_number,
                "book_id": book_id,
                "book_title": book_title,
                "quantity": quantity,
                "unit_price": unit_price,
                "line_total": line_total,
            }
        )

        total_amount += line_total

    return {
        "is_valid": len(errors) == 0,
        "items": preview_items,
        "total_amount": total_amount,
        "errors": errors,
    }


def build_order_payload_from_ui(
    *,
    selected_customer: Any,
    order_date: date,
    note: str,
    order_items: list[OrderItemInput],
) -> dict[str, Any]:
    """
    Build payload for order_service.create_order() from Streamlit UI input.

    Expected output:
    {
        "customer_id": 1,
        "order_date": date(...),
        "note": "...",
        "items": [
            {"book_id": 10, "quantity": 1},
            {"book_id": 11, "quantity": 2},
        ],
    }
    """
    customer_id = _get_customer_id(selected_customer)

    if customer_id is None:
        raise ValidationError("Vui lòng chọn khách hàng hợp lệ.")

    if not order_items:
        raise ValidationError("Đơn hàng phải có ít nhất một dòng sách.")

    normalized_items: list[dict[str, Any]] = []

    for item in order_items:
        row_number = _to_int(item.get("row_number", 0))
        book_id = item.get("book_id")
        quantity = _to_int(item.get("quantity", 0))

        if book_id is None:
            raise ValidationError(f"Dòng {row_number}: vui lòng chọn sách hợp lệ.")

        if quantity <= 0:
            raise ValidationError(f"Dòng {row_number}: số lượng phải lớn hơn 0.")

        normalized_items.append(
            {
                "book_id": book_id,
                "quantity": quantity,
            }
        )

    return {
        "customer_id": customer_id,
        "order_date": order_date,
        "note": note.strip(),
        "items": normalized_items,
    }


def render_order_form_empty_state(
    *,
    customers: list[Any],
    active_books: list[Any],
) -> bool:
    should_stop = False

    if not customers:
        st.warning(
            "Chưa có khách hàng để tạo đơn. "
            "Vui lòng sang menu Khách hàng để thêm khách hàng trước."
        )
        should_stop = True

    if not active_books:
        st.warning(
            "Chưa có sách đang bán để tạo đơn. "
            "Vui lòng sang menu Quản lý sách để thêm sách hoặc đổi trạng thái sách sang Đang bán."
        )
        should_stop = True

    return should_stop


def render_order_item_rows(
    *,
    active_books: list[Any],
    row_count: int,
) -> list[OrderItemInput]:
    book_options = {
        build_book_select_label(book): book
        for book in active_books
    }

    book_labels = list(book_options.keys())
    order_items: list[OrderItemInput] = []

    st.markdown("### Dòng sách trong đơn")

    for row_index in range(row_count):
        row_number = row_index + 1

        st.markdown(f"**Dòng {row_number}**")

        selected_book_label = st.selectbox(
            f"Sách dòng {row_number} *",
            options=book_labels,
            index=0,
        )

        quantity = st.number_input(
            f"Số lượng dòng {row_number} *",
            min_value=0,
            value=1,
            step=1,
        )

        selected_book = book_options[selected_book_label]
        unit_price = _get_book_price(selected_book)

        order_items.append(
            {
                "row_number": row_number,
                "book_label": selected_book_label,
                "book_id": _get_book_id(selected_book),
                "book_title": _get_book_title(selected_book),
                "unit_price": unit_price,
                "quantity": int(quantity),
            }
        )

    return order_items


def render_order_totals_preview(preview: OrderPreview) -> None:
    st.subheader("Preview thành tiền")

    if not preview["is_valid"]:
        for error in preview["errors"]:
            st.error(error)
        return

    preview_rows = []

    for item in preview["items"]:
        preview_rows.append(
            {
                "Dòng": item["row_number"],
                "Sách": item["book_title"],
                "Số lượng": item["quantity"],
                "Đơn giá": item["unit_price"],
                "Thành tiền": item["line_total"],
            }
        )

    dataframe = pd.DataFrame(preview_rows)

    st.dataframe(
        dataframe,
        use_container_width=True,
        hide_index=True,
    )

    st.success(
        f"Tổng tiền đơn hàng: {_format_money(preview['total_amount'])} VND"
    )


def render_create_order_form_shell(
    *,
    customers: list[Any],
    active_books: list[Any],
    order_service_module: Any,
) -> None:
    """
    UI-ORD-004:
    - collect customer/order_date/note/item rows
    - preview total
    - submit and call order_service.create_order(payload)
    """
    customer_options = {
        build_customer_select_label(customer): customer
        for customer in customers
    }

    customer_labels = list(customer_options.keys())

    st.subheader("Thông tin tạo đơn")

    with st.form("create_order_form"):
        selected_customer_label = st.selectbox(
            "Khách hàng *",
            options=customer_labels,
            index=0,
        )

        selected_customer = customer_options[selected_customer_label]

        selected_order_date = st.date_input(
            "Ngày đặt hàng *",
            value=date.today(),
        )

        note = st.text_area("Ghi chú đơn hàng")

        row_count_input = st.number_input(
            "Số dòng sách",
            min_value=MIN_ORDER_ITEM_ROWS,
            max_value=MAX_ORDER_ITEM_ROWS,
            value=DEFAULT_ORDER_ITEM_ROWS,
            step=1,
        )

        row_count = normalize_order_item_row_count(row_count_input)

        order_items = render_order_item_rows(
            active_books=active_books,
            row_count=row_count,
        )

        preview = preview_order_totals(order_items)
        render_order_totals_preview(preview)

        submitted = st.form_submit_button("Lưu đơn hàng")

    if not submitted:
        return

    if not preview["is_valid"]:
        st.error("Không thể lưu đơn hàng vì dữ liệu dòng sách chưa hợp lệ.")
        return

    try:
        payload = build_order_payload_from_ui(
            selected_customer=selected_customer,
            order_date=selected_order_date,
            note=note,
            order_items=order_items,
        )

        created_order = order_service_module.create_order(payload)
        created_order_id = _get_order_id(created_order)

        if created_order_id is None:
            st.success("Đã tạo đơn hàng thành công.")
        else:
            st.success(f"Đã tạo đơn hàng thành công. Mã đơn: #{created_order_id}")

        st.info("Bạn có thể sang menu Danh sách đơn để xem lại đơn hàng vừa tạo.")
    except ValidationError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Lỗi khi tạo đơn hàng: {exc}")


def render_create_order_page(
    customer_service_module: Any | None = None,
    book_service_module: Any | None = None,
    order_service_module: Any | None = None,
) -> None:
    """
    Render Create Order page.

    UI-ORD-001:
    - Load customers.
    - Load active books.
    - Render empty states.

    UI-ORD-002:
    - Render multiple book rows.

    UI-ORD-003:
    - Preview line_total and total_amount.

    UI-ORD-004:
    - Submit form and create order.
    """
    if customer_service_module is None:
        from app.application.services import customer_service as customer_service_module

    if book_service_module is None:
        from app.application.services import book_service as book_service_module

    if order_service_module is None:
        from app.application.services import order_service as order_service_module

    st.header("Tạo đơn")
    st.caption("Chọn khách hàng, chọn sách, nhập số lượng và lưu đơn hàng.")

    try:
        options = load_order_form_options(
            customer_service_module=customer_service_module,
            book_service_module=book_service_module,
        )
    except Exception as exc:
        st.error(f"Lỗi khi tải dữ liệu tạo đơn: {exc}")
        return

    customers = options["customers"]
    active_books = options["active_books"]

    should_stop = render_order_form_empty_state(
        customers=customers,
        active_books=active_books,
    )

    if should_stop:
        return

    render_create_order_form_shell(
        customers=customers,
        active_books=active_books,
        order_service_module=order_service_module,
    )