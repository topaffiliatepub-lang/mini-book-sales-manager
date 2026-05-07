from __future__ import annotations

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


def _get_customer_id(customer: Any) -> Any:
    return _get_value(customer, ("customer_id", "id"), default=None)


def _get_customer_full_name(customer: Any) -> str:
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


def _build_customer_select_label(customer: Any) -> str:
    customer_id = _get_customer_id(customer)
    full_name = _get_customer_full_name(customer)
    phone = _get_customer_phone(customer)

    if customer_id is None:
        return f"{full_name} — {phone}"

    return f"#{customer_id} — {full_name} — {phone}"


def _find_customer_by_id(customers: list[Any], customer_id: Any) -> Any | None:
    for customer in customers:
        if _get_customer_id(customer) == customer_id:
            return customer

    return None


def format_customers_for_table(customers: Any) -> list[dict[str, Any]]:
    """
    Normalize customer records for Streamlit table display.
    """
    formatted_customers: list[dict[str, Any]] = []

    for customer in customers or []:
        formatted_customers.append(
            {
                "ID": _get_value(customer, ("customer_id", "id"), default=None),
                "Họ tên": _to_text(
                    _get_value(
                        customer,
                        ("full_name", "name", "customer_name"),
                        default="",
                    )
                ),
                "Số điện thoại": _to_text(
                    _get_value(customer, ("phone", "phone_number"), default="")
                ),
                "Email": _to_text(_get_value(customer, ("email",), default="")),
                "Địa chỉ": _to_text(_get_value(customer, ("address",), default="")),
                "Ghi chú": _to_text(_get_value(customer, ("note", "notes"), default="")),
            }
        )

    return formatted_customers


def build_create_customer_payload(
    *,
    full_name: str,
    phone: str,
    email: str,
    address: str,
    note: str,
) -> dict[str, Any]:
    """
    Build payload for customer_service.create_customer().
    """
    return {
        "full_name": full_name.strip(),
        "phone": phone.strip(),
        "email": email.strip(),
        "address": address.strip(),
        "note": note.strip(),
    }


def build_update_customer_payload(
    *,
    full_name: str,
    phone: str,
    email: str,
    address: str,
    note: str,
) -> dict[str, Any]:
    """
    Build payload for customer_service.update_customer().
    """
    return {
        "full_name": full_name.strip(),
        "phone": phone.strip(),
        "email": email.strip(),
        "address": address.strip(),
        "note": note.strip(),
    }


def render_create_customer_form(customer_service_module: Any) -> None:
    """
    Render add-customer form and call customer_service.create_customer() on submit.
    """
    st.subheader("Thêm khách hàng mới")

    with st.form("create_customer_form", clear_on_submit=True):
        full_name = st.text_input("Họ tên *")
        phone = st.text_input("Số điện thoại *")
        email = st.text_input("Email")
        address = st.text_area("Địa chỉ")
        note = st.text_area("Ghi chú")

        submitted = st.form_submit_button("Thêm khách hàng")

    if not submitted:
        return

    payload = build_create_customer_payload(
        full_name=full_name,
        phone=phone,
        email=email,
        address=address,
        note=note,
    )

    try:
        customer_service_module.create_customer(payload)
        st.success("Đã thêm khách hàng thành công.")
    except ValidationError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Lỗi khi thêm khách hàng: {exc}")


def render_customers_table(customer_service_module: Any) -> list[Any]:
    """
    Render current customer list.

    Returns:
        Raw customers from service so edit form can reuse the same list.
    """
    st.subheader("Danh sách khách hàng")

    try:
        customers = customer_service_module.list_customers()
    except Exception as exc:
        st.error(f"Lỗi khi tải danh sách khách hàng: {exc}")
        return []

    formatted_customers = format_customers_for_table(customers)

    if not formatted_customers:
        st.info("Chưa có khách hàng nào. Hãy thêm khách hàng đầu tiên bằng form bên trên.")
        return []

    dataframe = pd.DataFrame(formatted_customers)

    st.dataframe(
        dataframe,
        use_container_width=True,
        hide_index=True,
    )

    return list(customers)


def render_customer_edit_form(
    customer_service_module: Any,
    customers: list[Any],
) -> None:
    """
    Render edit-customer form and call customer_service.update_customer().
    """
    st.subheader("Sửa khách hàng")

    if not customers:
        st.info("Chưa có khách hàng để sửa.")
        return

    customer_options = {
        _build_customer_select_label(customer): _get_customer_id(customer)
        for customer in customers
    }

    selected_label = st.selectbox(
        "Chọn khách hàng cần sửa",
        options=list(customer_options.keys()),
        index=0,
    )

    selected_customer_id = customer_options[selected_label]
    selected_customer = _find_customer_by_id(customers, selected_customer_id)

    if selected_customer is None:
        st.error("Không tìm thấy khách hàng đã chọn.")
        return

    current_full_name = _get_customer_full_name(selected_customer)
    current_phone = _get_customer_phone(selected_customer)
    current_email = _to_text(_get_value(selected_customer, ("email",), default=""))
    current_address = _to_text(_get_value(selected_customer, ("address",), default=""))
    current_note = _to_text(_get_value(selected_customer, ("note", "notes"), default=""))

    with st.form("edit_customer_form"):
        full_name = st.text_input("Họ tên sửa *", value=current_full_name)
        phone = st.text_input("Số điện thoại sửa *", value=current_phone)
        email = st.text_input("Email sửa", value=current_email)
        address = st.text_area("Địa chỉ sửa", value=current_address)
        note = st.text_area("Ghi chú sửa", value=current_note)

        submitted = st.form_submit_button("Cập nhật khách hàng")

    if not submitted:
        return

    payload = build_update_customer_payload(
        full_name=full_name,
        phone=phone,
        email=email,
        address=address,
        note=note,
    )

    try:
        customer_service_module.update_customer(selected_customer_id, payload)
        st.success("Đã cập nhật khách hàng thành công.")
    except ValidationError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Lỗi khi cập nhật khách hàng: {exc}")


def render_customers_page(customer_service_module: Any | None = None) -> None:
    """
    Render Customer Management page.
    """
    if customer_service_module is None:
        from app.application.services import customer_service as customer_service_module

    st.header("Khách hàng")
    st.caption("Xem danh sách khách hàng, thêm mới và cập nhật thông tin khách hàng.")

    render_create_customer_form(customer_service_module)
    customers = render_customers_table(customer_service_module)
    render_customer_edit_form(customer_service_module, customers)