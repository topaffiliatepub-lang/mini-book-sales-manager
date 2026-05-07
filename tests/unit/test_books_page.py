from __future__ import annotations

import pytest

import app.pages.books_page as books_page
from app.shared.exceptions import ValidationError


class FakeForm:
    def __init__(self, fake_streamlit):
        self.fake_streamlit = fake_streamlit

    def __enter__(self):
        return self.fake_streamlit

    def __exit__(self, exc_type, exc_value, traceback):
        return False


class FakeStreamlit:
    def __init__(self, submitted_buttons=None, inputs=None):
        self.submitted_buttons = submitted_buttons or set()
        self.inputs = inputs or {}
        self.calls = []
        self.last_dataframe = None

    def header(self, text):
        self.calls.append(("header", text))

    def caption(self, text):
        self.calls.append(("caption", text))

    def subheader(self, text):
        self.calls.append(("subheader", text))

    def form(self, key, clear_on_submit=False):
        self.calls.append(("form", key, clear_on_submit))
        return FakeForm(self)

    def text_input(self, label, value=""):
        self.calls.append(("text_input", label, value))
        return self.inputs.get(label, value)

    def number_input(
        self,
        label,
        min_value=None,
        step=None,
        format=None,
        value=0.0,
    ):
        self.calls.append(("number_input", label, min_value, step, format, value))
        return self.inputs.get(label, value)

    def selectbox(self, label, options, index=0):
        self.calls.append(("selectbox", label, list(options), index))
        return self.inputs.get(label, list(options)[index])

    def text_area(self, label, value=""):
        self.calls.append(("text_area", label, value))
        return self.inputs.get(label, value)

    def form_submit_button(self, label):
        self.calls.append(("form_submit_button", label))
        return label in self.submitted_buttons

    def success(self, text):
        self.calls.append(("success", text))

    def error(self, text):
        self.calls.append(("error", text))

    def info(self, text):
        self.calls.append(("info", text))

    def dataframe(self, dataframe, use_container_width=False, hide_index=False):
        self.calls.append(("dataframe", use_container_width, hide_index))
        self.last_dataframe = dataframe


class FakeBookService:
    def __init__(
        self,
        books=None,
        create_error=None,
        update_error=None,
    ):
        self.books = books or []
        self.create_error = create_error
        self.update_error = update_error

        self.created_payloads = []
        self.updated_calls = []
        self.list_books_called = False

    def create_book(self, payload):
        if self.create_error is not None:
            raise self.create_error

        self.created_payloads.append(payload)

        new_book = {
            "id": len(self.books) + 1,
            **payload,
        }
        self.books.append(new_book)

        return new_book

    def update_book(self, book_id, payload):
        if self.update_error is not None:
            raise self.update_error

        self.updated_calls.append((book_id, payload))

        for book in self.books:
            if book["id"] == book_id:
                book.update(payload)
                return book

        raise ValidationError("Không tìm thấy sách.")

    def list_books(self):
        self.list_books_called = True
        return self.books


def test_build_create_book_payload_normalizes_values():
    payload = books_page.build_create_book_payload(
        title="  Clean Code  ",
        author="  Robert C. Martin  ",
        category="  Software  ",
        selling_price=99000,
        note="  Good book  ",
        status_label="Đang bán",
    )

    assert payload == {
        "title": "Clean Code",
        "author": "Robert C. Martin",
        "category": "Software",
        "selling_price": 99000.0,
        "note": "Good book",
        "status": "active",
    }


def test_build_update_book_payload_maps_inactive_status():
    payload = books_page.build_update_book_payload(
        title="  Clean Code Updated  ",
        author="  Robert C. Martin  ",
        category="  Software  ",
        selling_price=120000,
        note="  Updated note  ",
        status_label="Ngừng bán",
    )

    assert payload == {
        "title": "Clean Code Updated",
        "author": "Robert C. Martin",
        "category": "Software",
        "selling_price": 120000.0,
        "note": "Updated note",
        "status": "inactive",
    }


def test_format_books_for_table_returns_display_rows():
    books = [
        {
            "id": 1,
            "title": "Clean Code",
            "author": "Robert C. Martin",
            "category": "Software",
            "selling_price": 99000,
            "status": "active",
            "note": "Classic",
        }
    ]

    result = books_page.format_books_for_table(books)

    assert result == [
        {
            "ID": 1,
            "Tên sách": "Clean Code",
            "Tác giả": "Robert C. Martin",
            "Thể loại": "Software",
            "Giá bán": 99000.0,
            "Trạng thái": "Đang bán",
            "Ghi chú": "Classic",
        }
    ]


def test_render_books_page_shows_empty_state(monkeypatch):
    fake_st = FakeStreamlit()
    fake_service = FakeBookService(books=[])

    monkeypatch.setattr(books_page, "st", fake_st)

    books_page.render_books_page(book_service_module=fake_service)

    assert ("header", "Quản lý sách") in fake_st.calls
    assert ("subheader", "Thêm sách mới") in fake_st.calls
    assert ("subheader", "Danh sách sách") in fake_st.calls
    assert ("subheader", "Sửa sách / đổi trạng thái") in fake_st.calls

    info_calls = [call for call in fake_st.calls if call[0] == "info"]

    assert len(info_calls) == 2
    assert "Chưa có sách nào" in info_calls[0][1]
    assert "Chưa có sách để sửa" in info_calls[1][1]

    assert fake_service.list_books_called is True


def test_render_books_page_creates_book_successfully(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Thêm sách"},
        inputs={
            "Tên sách *": "Clean Code",
            "Tác giả": "Robert C. Martin",
            "Thể loại": "Software",
            "Giá bán *": 99000,
            "Trạng thái": "Đang bán",
            "Ghi chú": "Classic",
        },
    )
    fake_service = FakeBookService(books=[])

    monkeypatch.setattr(books_page, "st", fake_st)

    books_page.render_books_page(book_service_module=fake_service)

    assert fake_service.created_payloads == [
        {
            "title": "Clean Code",
            "author": "Robert C. Martin",
            "category": "Software",
            "selling_price": 99000.0,
            "note": "Classic",
            "status": "active",
        }
    ]

    assert ("success", "Đã thêm sách thành công.") in fake_st.calls
    assert fake_service.list_books_called is True
    assert fake_st.last_dataframe is not None
    assert len(fake_st.last_dataframe) == 1


def test_render_books_page_shows_create_validation_error(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Thêm sách"},
        inputs={
            "Tên sách *": "",
            "Tác giả": "Robert C. Martin",
            "Thể loại": "Software",
            "Giá bán *": 99000,
            "Trạng thái": "Đang bán",
            "Ghi chú": "",
        },
    )
    fake_service = FakeBookService(
        books=[],
        create_error=ValidationError("Tên sách là bắt buộc."),
    )

    monkeypatch.setattr(books_page, "st", fake_st)

    books_page.render_books_page(book_service_module=fake_service)

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert "Tên sách là bắt buộc" in error_calls[0][1]
    assert fake_service.created_payloads == []


def test_render_books_page_renders_existing_books_table(monkeypatch):
    fake_st = FakeStreamlit()
    fake_service = FakeBookService(
        books=[
            {
                "id": 1,
                "title": "Clean Code",
                "author": "Robert C. Martin",
                "category": "Software",
                "selling_price": 99000,
                "status": "active",
                "note": "",
            },
            {
                "id": 2,
                "title": "Python Crash Course",
                "author": "Eric Matthes",
                "category": "Python",
                "selling_price": 120000,
                "status": "inactive",
                "note": "",
            },
        ]
    )

    monkeypatch.setattr(books_page, "st", fake_st)

    books_page.render_books_page(book_service_module=fake_service)

    assert fake_st.last_dataframe is not None
    assert len(fake_st.last_dataframe) == 2
    assert list(fake_st.last_dataframe.columns) == [
        "ID",
        "Tên sách",
        "Tác giả",
        "Thể loại",
        "Giá bán",
        "Trạng thái",
        "Ghi chú",
    ]


def test_render_books_page_updates_book_title_successfully(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Cập nhật sách"},
        inputs={
            "Chọn sách cần sửa": "#1 — Clean Code — Đang bán",
            "Tên sách sửa *": "Clean Code Updated",
            "Tác giả sửa": "Robert C. Martin",
            "Thể loại sửa": "Software",
            "Giá bán sửa *": 120000,
            "Trạng thái sửa": "Đang bán",
            "Ghi chú sửa": "Updated",
        },
    )
    fake_service = FakeBookService(
        books=[
            {
                "id": 1,
                "title": "Clean Code",
                "author": "Robert C. Martin",
                "category": "Software",
                "selling_price": 99000,
                "status": "active",
                "note": "",
            }
        ]
    )

    monkeypatch.setattr(books_page, "st", fake_st)

    books_page.render_books_page(book_service_module=fake_service)

    assert fake_service.updated_calls == [
        (
            1,
            {
                "title": "Clean Code Updated",
                "author": "Robert C. Martin",
                "category": "Software",
                "selling_price": 120000.0,
                "note": "Updated",
                "status": "active",
            },
        )
    ]

    assert ("success", "Đã cập nhật sách thành công.") in fake_st.calls


def test_render_books_page_changes_status_from_active_to_inactive(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Cập nhật sách"},
        inputs={
            "Chọn sách cần sửa": "#1 — Clean Code — Đang bán",
            "Tên sách sửa *": "Clean Code",
            "Tác giả sửa": "Robert C. Martin",
            "Thể loại sửa": "Software",
            "Giá bán sửa *": 99000,
            "Trạng thái sửa": "Ngừng bán",
            "Ghi chú sửa": "",
        },
    )
    fake_service = FakeBookService(
        books=[
            {
                "id": 1,
                "title": "Clean Code",
                "author": "Robert C. Martin",
                "category": "Software",
                "selling_price": 99000,
                "status": "active",
                "note": "",
            }
        ]
    )

    monkeypatch.setattr(books_page, "st", fake_st)

    books_page.render_books_page(book_service_module=fake_service)

    assert fake_service.updated_calls[0][0] == 1
    assert fake_service.updated_calls[0][1]["status"] == "inactive"


def test_render_books_page_shows_update_validation_error_for_negative_price(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Cập nhật sách"},
        inputs={
            "Chọn sách cần sửa": "#1 — Clean Code — Đang bán",
            "Tên sách sửa *": "Clean Code",
            "Tác giả sửa": "Robert C. Martin",
            "Thể loại sửa": "Software",
            "Giá bán sửa *": -1000,
            "Trạng thái sửa": "Đang bán",
            "Ghi chú sửa": "",
        },
    )
    fake_service = FakeBookService(
        books=[
            {
                "id": 1,
                "title": "Clean Code",
                "author": "Robert C. Martin",
                "category": "Software",
                "selling_price": 99000,
                "status": "active",
                "note": "",
            }
        ],
        update_error=ValidationError("Giá bán phải lớn hơn hoặc bằng 0."),
    )

    monkeypatch.setattr(books_page, "st", fake_st)

    books_page.render_books_page(book_service_module=fake_service)

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert "Giá bán phải lớn hơn hoặc bằng 0" in error_calls[0][1]
    assert fake_service.updated_calls == []