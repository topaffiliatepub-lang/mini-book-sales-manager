from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from app.shared.exceptions import ValidationError


STATUS_LABEL_TO_VALUE = {
    "Đang bán": "active",
    "Ngừng bán": "inactive",
}

STATUS_VALUE_TO_LABEL = {
    "active": "Đang bán",
    "inactive": "Ngừng bán",
}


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


def _normalize_status(value: Any) -> str:
    raw_status = _to_text(value)

    if raw_status in STATUS_VALUE_TO_LABEL:
        return STATUS_VALUE_TO_LABEL[raw_status]

    if raw_status in STATUS_LABEL_TO_VALUE:
        return raw_status

    if raw_status == "":
        return "Đang bán"

    return raw_status


def _status_label_to_index(status_label: str) -> int:
    options = list(STATUS_LABEL_TO_VALUE.keys())

    if status_label in options:
        return options.index(status_label)

    return 0


def _get_book_id(book: Any) -> Any:
    return _get_value(book, ("book_id", "id"), default=None)


def _get_book_title(book: Any) -> str:
    return _to_text(_get_value(book, ("title",), default=""))


def _get_book_status_label(book: Any) -> str:
    return _normalize_status(_get_value(book, ("status",), default="active"))


def _build_book_select_label(book: Any) -> str:
    book_id = _get_book_id(book)
    title = _get_book_title(book)
    status_label = _get_book_status_label(book)

    if book_id is None:
        return f"{title} — {status_label}"

    return f"#{book_id} — {title} — {status_label}"


def _find_book_by_id(books: list[Any], book_id: Any) -> Any | None:
    for book in books:
        if _get_book_id(book) == book_id:
            return book

    return None


def format_books_for_table(books: Any) -> list[dict[str, Any]]:
    """
    Normalize book records for Streamlit table display.
    """
    formatted_books: list[dict[str, Any]] = []

    for book in books or []:
        formatted_books.append(
            {
                "ID": _get_value(book, ("book_id", "id"), default=None),
                "Tên sách": _to_text(_get_value(book, ("title",), default="")),
                "Tác giả": _to_text(_get_value(book, ("author",), default="")),
                "Thể loại": _to_text(_get_value(book, ("category",), default="")),
                "Giá bán": _to_float(
                    _get_value(book, ("selling_price", "price"), default=0)
                ),
                "Trạng thái": _normalize_status(
                    _get_value(book, ("status",), default="active")
                ),
                "Ghi chú": _to_text(_get_value(book, ("note", "notes"), default="")),
            }
        )

    return formatted_books


def build_create_book_payload(
    *,
    title: str,
    author: str,
    category: str,
    selling_price: float,
    note: str,
    status_label: str,
) -> dict[str, Any]:
    """
    Build payload for book_service.create_book().
    """
    status_value = STATUS_LABEL_TO_VALUE.get(status_label, "active")

    return {
        "title": title.strip(),
        "author": author.strip(),
        "category": category.strip(),
        "selling_price": float(selling_price),
        "note": note.strip(),
        "status": status_value,
    }


def build_update_book_payload(
    *,
    title: str,
    author: str,
    category: str,
    selling_price: float,
    note: str,
    status_label: str,
) -> dict[str, Any]:
    """
    Build payload for book_service.update_book().

    Kept separate from build_create_book_payload() so later tasks can diverge
    create/edit behavior without changing UI call sites.
    """
    status_value = STATUS_LABEL_TO_VALUE.get(status_label, "active")

    return {
        "title": title.strip(),
        "author": author.strip(),
        "category": category.strip(),
        "selling_price": float(selling_price),
        "note": note.strip(),
        "status": status_value,
    }


def render_create_book_form(book_service_module: Any) -> None:
    """
    Render add-book form and call book_service.create_book() on submit.
    """
    st.subheader("Thêm sách mới")

    with st.form("create_book_form", clear_on_submit=True):
        title = st.text_input("Tên sách *")
        author = st.text_input("Tác giả")
        category = st.text_input("Thể loại")

        selling_price = st.number_input(
            "Giá bán *",
            min_value=0.0,
            step=1000.0,
            format="%.0f",
        )

        status_label = st.selectbox(
            "Trạng thái",
            options=list(STATUS_LABEL_TO_VALUE.keys()),
            index=0,
        )

        note = st.text_area("Ghi chú")

        submitted = st.form_submit_button("Thêm sách")

    if not submitted:
        return

    payload = build_create_book_payload(
        title=title,
        author=author,
        category=category,
        selling_price=selling_price,
        note=note,
        status_label=status_label,
    )

    try:
        book_service_module.create_book(payload)
        st.success("Đã thêm sách thành công.")
    except ValidationError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Lỗi khi thêm sách: {exc}")


def render_books_table(book_service_module: Any) -> list[Any]:
    """
    Render current book list.

    Returns:
        Raw books from service so the edit form can reuse the same list.
    """
    st.subheader("Danh sách sách")

    try:
        books = book_service_module.list_books()
    except Exception as exc:
        st.error(f"Lỗi khi tải danh sách sách: {exc}")
        return []

    formatted_books = format_books_for_table(books)

    if not formatted_books:
        st.info("Chưa có sách nào. Hãy thêm sách đầu tiên bằng form bên trên.")
        return []

    dataframe = pd.DataFrame(formatted_books)

    st.dataframe(
        dataframe,
        use_container_width=True,
        hide_index=True,
    )

    return list(books)


def render_book_edit_form(
    book_service_module: Any,
    books: list[Any],
) -> None:
    """
    Render edit-book form and call book_service.update_book().

    Flow:
    1. User selects a book.
    2. Form is prefilled with existing book values.
    3. User submits update.
    4. UI calls book_service.update_book(book_id, payload).
    """
    st.subheader("Sửa sách / đổi trạng thái")

    if not books:
        st.info("Chưa có sách để sửa.")
        return

    book_options = {
        _build_book_select_label(book): _get_book_id(book)
        for book in books
    }

    selected_label = st.selectbox(
        "Chọn sách cần sửa",
        options=list(book_options.keys()),
        index=0,
    )

    selected_book_id = book_options[selected_label]
    selected_book = _find_book_by_id(books, selected_book_id)

    if selected_book is None:
        st.error("Không tìm thấy sách đã chọn.")
        return

    current_title = _to_text(_get_value(selected_book, ("title",), default=""))
    current_author = _to_text(_get_value(selected_book, ("author",), default=""))
    current_category = _to_text(_get_value(selected_book, ("category",), default=""))
    current_selling_price = _to_float(
        _get_value(selected_book, ("selling_price", "price"), default=0)
    )
    current_note = _to_text(_get_value(selected_book, ("note", "notes"), default=""))
    current_status_label = _normalize_status(
        _get_value(selected_book, ("status",), default="active")
    )

    with st.form("edit_book_form"):
        title = st.text_input("Tên sách sửa *", value=current_title)
        author = st.text_input("Tác giả sửa", value=current_author)
        category = st.text_input("Thể loại sửa", value=current_category)

        selling_price = st.number_input(
            "Giá bán sửa *",
            value=current_selling_price,
            step=1000.0,
            format="%.0f",
        )

        status_label = st.selectbox(
            "Trạng thái sửa",
            options=list(STATUS_LABEL_TO_VALUE.keys()),
            index=_status_label_to_index(current_status_label),
        )

        note = st.text_area("Ghi chú sửa", value=current_note)

        submitted = st.form_submit_button("Cập nhật sách")

    if not submitted:
        return

    payload = build_update_book_payload(
        title=title,
        author=author,
        category=category,
        selling_price=selling_price,
        note=note,
        status_label=status_label,
    )

    try:
        book_service_module.update_book(selected_book_id, payload)
        st.success("Đã cập nhật sách thành công.")
    except ValidationError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Lỗi khi cập nhật sách: {exc}")


def render_books_page(book_service_module: Any | None = None) -> None:
    """
    Render Books Management page.

    Args:
        book_service_module:
            Optional dependency injection for unit tests.
            In app runtime, this will use app.application.services.book_service.
    """
    if book_service_module is None:
        from app.application.services import book_service as book_service_module

    st.header("Quản lý sách")
    st.caption("Xem danh sách sách, thêm sách mới, sửa thông tin và đổi trạng thái.")

    render_create_book_form(book_service_module)
    books = render_books_table(book_service_module)
    render_book_edit_form(book_service_module, books)