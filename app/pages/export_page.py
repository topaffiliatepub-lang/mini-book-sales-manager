from __future__ import annotations

from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from typing import Any

import streamlit as st

from app.shared.exceptions import ValidationError


EXCEL_MIME_TYPE = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)


def _to_date(value: Any) -> date | None:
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

    return None


def _format_date_token(value: Any) -> str:
    normalized_date = _to_date(value)

    if normalized_date is None:
        return "all"

    return normalized_date.isoformat()


def _count_rows(export_data: dict[str, Any], sheet_name: str) -> int:
    rows = export_data.get(sheet_name, [])

    if rows is None:
        return 0

    try:
        return len(rows)
    except TypeError:
        return 0


def build_export_filename(
    *,
    date_from: date | None = None,
    date_to: date | None = None,
) -> str:
    """
    Build a deterministic Excel filename for download.
    """
    from_token = _format_date_token(date_from)
    to_token = _format_date_token(date_to)

    if from_token == "all" and to_token == "all":
        return "mini_book_sales_export_all.xlsx"

    return f"mini_book_sales_export_{from_token}_to_{to_token}.xlsx"


def coerce_excel_file_to_bytes(excel_file: Any) -> bytes:
    """
    Normalize excel_exporter.create_excel_file() output to bytes.

    Supported:
    - bytes
    - bytearray
    - BytesIO
    - pathlib.Path
    - str file path
    """
    if isinstance(excel_file, bytes):
        return excel_file

    if isinstance(excel_file, bytearray):
        return bytes(excel_file)

    if isinstance(excel_file, BytesIO):
        return excel_file.getvalue()

    if isinstance(excel_file, Path):
        return excel_file.read_bytes()

    if isinstance(excel_file, str):
        return Path(excel_file).read_bytes()

    getvalue = getattr(excel_file, "getvalue", None)
    if callable(getvalue):
        value = getvalue()
        if isinstance(value, bytes):
            return value

    raise TypeError(
        "Không thể chuyển file Excel sang bytes để download. "
        "create_excel_file() cần trả về bytes, BytesIO hoặc đường dẫn file."
    )


def render_export_filters() -> dict[str, Any]:
    """
    Render export filters inside a form.
    """
    st.subheader("Bộ lọc xuất Excel")

    with st.form("export_excel_form"):
        date_from = st.date_input(
            "Từ ngày",
            value=None,
        )

        date_to = st.date_input(
            "Đến ngày",
            value=None,
        )

        submitted = st.form_submit_button("Tạo file Excel")

    return {
        "date_from": date_from,
        "date_to": date_to,
        "submitted": submitted,
    }


def render_export_summary(export_data: dict[str, Any]) -> None:
    """
    Render a short summary of generated sheets.
    """
    orders_count = _count_rows(export_data, "orders")
    order_items_count = _count_rows(export_data, "order_items")
    customers_count = _count_rows(export_data, "customers")
    books_count = _count_rows(export_data, "books")

    st.subheader("Tóm tắt dữ liệu xuất")

    st.info(
        "File Excel gồm 4 sheet: "
        f"orders ({orders_count} dòng), "
        f"order_items ({order_items_count} dòng), "
        f"customers ({customers_count} dòng), "
        f"books ({books_count} dòng)."
    )


def render_export_page(
    export_service_module: Any | None = None,
    excel_exporter_module: Any | None = None,
) -> None:
    """
    Render Excel export page.

    UI-EXP-001 scope:
    - optional date range
    - call export_service.prepare_export_data()
    - call excel_exporter.create_excel_file()
    - render download button
    - handle no-data/validation errors
    """
    if export_service_module is None:
        from app.application.services import export_service as export_service_module

    if excel_exporter_module is None:
        from app.exports import excel_exporter as excel_exporter_module

    st.header("Xuất Excel")
    st.caption(
        "Chọn khoảng ngày và tải file Excel gồm orders, order_items, customers, books."
    )

    filters = render_export_filters()

    date_from = _to_date(filters["date_from"])
    date_to = _to_date(filters["date_to"])

    if not filters["submitted"]:
        st.info("Chọn khoảng ngày nếu cần, sau đó bấm Tạo file Excel.")
        return

    try:
        export_data = export_service_module.prepare_export_data(
            date_from,
            date_to,
        )
    except ValidationError as exc:
        st.error(str(exc))
        return
    except Exception as exc:
        st.error(f"Lỗi khi chuẩn bị dữ liệu xuất Excel: {exc}")
        return

    try:
        excel_file = excel_exporter_module.create_excel_file(export_data)
        excel_bytes = coerce_excel_file_to_bytes(excel_file)
    except Exception as exc:
        st.error(f"Lỗi khi tạo file Excel: {exc}")
        return

    filename = build_export_filename(
        date_from=date_from,
        date_to=date_to,
    )

    render_export_summary(export_data)

    st.success("Đã tạo file Excel thành công.")

    st.download_button(
        label="Tải file Excel",
        data=excel_bytes,
        file_name=filename,
        mime=EXCEL_MIME_TYPE,
        use_container_width=True,
    )