from __future__ import annotations

from datetime import date

import app.pages.create_order_page as create_order_page
from app.shared.exceptions import ValidationError


class FakeForm:
    def __init__(self, fake_streamlit):
        self.fake_streamlit = fake_streamlit

    def __enter__(self):
        return self.fake_streamlit

    def __exit__(self, exc_type, exc_value, traceback):
        return False


class FakeStreamlit:
    def __init__(self, inputs=None, submitted_buttons=None):
        self.inputs = inputs or {}
        self.submitted_buttons = submitted_buttons or set()
        self.calls = []
        self.last_dataframe = None

    def header(self, text):
        self.calls.append(("header", text))

    def caption(self, text):
        self.calls.append(("caption", text))

    def subheader(self, text):
        self.calls.append(("subheader", text))

    def markdown(self, text):
        self.calls.append(("markdown", text))

    def warning(self, text):
        self.calls.append(("warning", text))

    def error(self, text):
        self.calls.append(("error", text))

    def info(self, text):
        self.calls.append(("info", text))

    def success(self, text):
        self.calls.append(("success", text))

    def dataframe(self, dataframe, use_container_width=False, hide_index=False):
        self.calls.append(("dataframe", use_container_width, hide_index))
        self.last_dataframe = dataframe

    def form(self, key):
        self.calls.append(("form", key))
        return FakeForm(self)

    def selectbox(self, label, options, index=0):
        self.calls.append(("selectbox", label, list(options), index))
        return self.inputs.get(label, list(options)[index])

    def date_input(self, label, value=None):
        self.calls.append(("date_input", label, value))
        return self.inputs.get(label, value)

    def text_area(self, label, value=""):
        self.calls.append(("text_area", label, value))
        return self.inputs.get(label, value)

    def number_input(
        self,
        label,
        min_value=None,
        max_value=None,
        value=None,
        step=None,
        format=None,
    ):
        self.calls.append(
            (
                "number_input",
                label,
                min_value,
                max_value,
                value,
                step,
                format,
            )
        )
        return self.inputs.get(label, value)

    def form_submit_button(self, label, disabled=False):
        self.calls.append(("form_submit_button", label, disabled))
        return label in self.submitted_buttons


class FakeCustomerService:
    def __init__(self, customers=None, error=None):
        self.customers = customers or []
        self.error = error
        self.list_customers_called = False

    def list_customers(self):
        self.list_customers_called = True

        if self.error is not None:
            raise self.error

        return self.customers


class FakeBookService:
    def __init__(self, active_books=None, error=None):
        self.active_books = active_books or []
        self.error = error
        self.list_active_books_called = False

    def list_active_books(self):
        self.list_active_books_called = True

        if self.error is not None:
            raise self.error

        return self.active_books


class FakeOrderService:
    def __init__(self, created_order=None, create_error=None):
        self.created_order = created_order or {"id": 100}
        self.create_error = create_error
        self.created_payloads = []

    def create_order(self, payload):
        if self.create_error is not None:
            raise self.create_error

        self.created_payloads.append(payload)
        return self.created_order


def sample_customers():
    return [
        {
            "id": 1,
            "full_name": "Nguyễn Văn A",
            "phone": "0900000001",
        }
    ]


def sample_active_books():
    return [
        {
            "id": 10,
            "title": "Book 79k",
            "selling_price": 79000,
            "status": "active",
        },
        {
            "id": 11,
            "title": "Book 189k",
            "selling_price": 189000,
            "status": "active",
        },
    ]


def test_load_order_form_options_loads_customers_and_active_books():
    customer_service = FakeCustomerService(customers=sample_customers())
    book_service = FakeBookService(active_books=sample_active_books())

    result = create_order_page.load_order_form_options(
        customer_service_module=customer_service,
        book_service_module=book_service,
    )

    assert result == {
        "customers": sample_customers(),
        "active_books": sample_active_books(),
    }

    assert customer_service.list_customers_called is True
    assert book_service.list_active_books_called is True


def test_build_customer_select_label_formats_customer():
    customer = {
        "id": 1,
        "full_name": "Nguyễn Văn A",
        "phone": "0900000001",
    }

    result = create_order_page.build_customer_select_label(customer)

    assert result == "#1 — Nguyễn Văn A — 0900000001"


def test_build_book_select_label_formats_active_book():
    book = {
        "id": 10,
        "title": "Book 79k",
        "selling_price": 79000,
    }

    result = create_order_page.build_book_select_label(book)

    assert result == "#10 — Book 79k — 79,000"


def test_normalize_order_item_row_count_uses_bounds():
    assert create_order_page.normalize_order_item_row_count(None) == 1
    assert create_order_page.normalize_order_item_row_count("abc") == 1
    assert create_order_page.normalize_order_item_row_count(0) == 1
    assert create_order_page.normalize_order_item_row_count(1) == 1
    assert create_order_page.normalize_order_item_row_count(5) == 5
    assert create_order_page.normalize_order_item_row_count(99) == 10


def test_preview_order_totals_calculates_two_lines_and_total_amount():
    order_items = [
        {
            "row_number": 1,
            "book_id": 10,
            "book_title": "Book 79k",
            "unit_price": 79000,
            "quantity": 1,
        },
        {
            "row_number": 2,
            "book_id": 11,
            "book_title": "Book 189k",
            "unit_price": 189000,
            "quantity": 1,
        },
    ]

    preview = create_order_page.preview_order_totals(order_items)

    assert preview["is_valid"] is True
    assert preview["errors"] == []
    assert preview["total_amount"] == 268000.0


def test_preview_order_totals_rejects_quantity_zero():
    order_items = [
        {
            "row_number": 1,
            "book_id": 10,
            "book_title": "Book 79k",
            "unit_price": 79000,
            "quantity": 0,
        }
    ]

    preview = create_order_page.preview_order_totals(order_items)

    assert preview["is_valid"] is False
    assert preview["total_amount"] == 0
    assert preview["errors"] == [
        "Dòng 1: số lượng phải lớn hơn 0."
    ]


def test_build_order_payload_from_ui_returns_payload_for_service():
    payload = create_order_page.build_order_payload_from_ui(
        selected_customer={
            "id": 1,
            "full_name": "Nguyễn Văn A",
        },
        order_date=date(2026, 1, 31),
        note="  Giao buổi chiều  ",
        order_items=[
            {
                "row_number": 1,
                "book_id": 10,
                "quantity": 1,
            },
            {
                "row_number": 2,
                "book_id": 11,
                "quantity": 2,
            },
        ],
    )

    assert payload == {
        "customer_id": 1,
        "order_date": date(2026, 1, 31),
        "note": "Giao buổi chiều",
        "items": [
            {
                "book_id": 10,
                "quantity": 1,
            },
            {
                "book_id": 11,
                "quantity": 2,
            },
        ],
    }


def test_build_order_payload_from_ui_rejects_missing_customer():
    try:
        create_order_page.build_order_payload_from_ui(
            selected_customer={},
            order_date=date(2026, 1, 31),
            note="",
            order_items=[
                {
                    "row_number": 1,
                    "book_id": 10,
                    "quantity": 1,
                }
            ],
        )
    except ValidationError as exc:
        assert "Vui lòng chọn khách hàng hợp lệ" in str(exc)
    else:
        raise AssertionError("Expected ValidationError")


def test_build_order_payload_from_ui_rejects_quantity_zero():
    try:
        create_order_page.build_order_payload_from_ui(
            selected_customer={"id": 1},
            order_date=date(2026, 1, 31),
            note="",
            order_items=[
                {
                    "row_number": 1,
                    "book_id": 10,
                    "quantity": 0,
                }
            ],
        )
    except ValidationError as exc:
        assert "số lượng phải lớn hơn 0" in str(exc)
    else:
        raise AssertionError("Expected ValidationError")


def test_render_create_order_page_shows_empty_state_when_no_customers(monkeypatch):
    fake_st = FakeStreamlit()
    customer_service = FakeCustomerService(customers=[])
    book_service = FakeBookService(active_books=sample_active_books())
    order_service = FakeOrderService()

    monkeypatch.setattr(create_order_page, "st", fake_st)

    create_order_page.render_create_order_page(
        customer_service_module=customer_service,
        book_service_module=book_service,
        order_service_module=order_service,
    )

    warning_calls = [call for call in fake_st.calls if call[0] == "warning"]

    assert len(warning_calls) == 1
    assert "Chưa có khách hàng" in warning_calls[0][1]
    assert ("form", "create_order_form") not in fake_st.calls


def test_render_create_order_page_shows_empty_state_when_no_active_books(monkeypatch):
    fake_st = FakeStreamlit()
    customer_service = FakeCustomerService(customers=sample_customers())
    book_service = FakeBookService(active_books=[])
    order_service = FakeOrderService()

    monkeypatch.setattr(create_order_page, "st", fake_st)

    create_order_page.render_create_order_page(
        customer_service_module=customer_service,
        book_service_module=book_service,
        order_service_module=order_service,
    )

    warning_calls = [call for call in fake_st.calls if call[0] == "warning"]

    assert len(warning_calls) == 1
    assert "Chưa có sách đang bán" in warning_calls[0][1]
    assert ("form", "create_order_form") not in fake_st.calls


def test_render_create_order_page_renders_preview_without_submit(monkeypatch):
    fake_st = FakeStreamlit()
    customer_service = FakeCustomerService(customers=sample_customers())
    book_service = FakeBookService(active_books=sample_active_books())
    order_service = FakeOrderService()

    monkeypatch.setattr(create_order_page, "st", fake_st)

    create_order_page.render_create_order_page(
        customer_service_module=customer_service,
        book_service_module=book_service,
        order_service_module=order_service,
    )

    assert fake_st.last_dataframe is not None
    assert fake_st.last_dataframe.iloc[0]["Thành tiền"] == 79000.0
    assert order_service.created_payloads == []


def test_render_create_order_page_submits_two_book_order_successfully(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Lưu đơn hàng"},
        inputs={
            "Khách hàng *": "#1 — Nguyễn Văn A — 0900000001",
            "Ngày đặt hàng *": date(2026, 1, 31),
            "Ghi chú đơn hàng": "Giao buổi chiều",
            "Số dòng sách": 2,
            "Sách dòng 1 *": "#10 — Book 79k — 79,000",
            "Số lượng dòng 1 *": 1,
            "Sách dòng 2 *": "#11 — Book 189k — 189,000",
            "Số lượng dòng 2 *": 1,
        },
    )
    customer_service = FakeCustomerService(customers=sample_customers())
    book_service = FakeBookService(active_books=sample_active_books())
    order_service = FakeOrderService(created_order={"id": 100})

    monkeypatch.setattr(create_order_page, "st", fake_st)

    create_order_page.render_create_order_page(
        customer_service_module=customer_service,
        book_service_module=book_service,
        order_service_module=order_service,
    )

    assert order_service.created_payloads == [
        {
            "customer_id": 1,
            "order_date": date(2026, 1, 31),
            "note": "Giao buổi chiều",
            "items": [
                {
                    "book_id": 10,
                    "quantity": 1,
                },
                {
                    "book_id": 11,
                    "quantity": 1,
                },
            ],
        }
    ]

    assert (
        "success",
        "Đã tạo đơn hàng thành công. Mã đơn: #100",
    ) in fake_st.calls


def test_render_create_order_page_does_not_submit_when_quantity_zero(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Lưu đơn hàng"},
        inputs={
            "Khách hàng *": "#1 — Nguyễn Văn A — 0900000001",
            "Ngày đặt hàng *": date(2026, 1, 31),
            "Số dòng sách": 1,
            "Sách dòng 1 *": "#10 — Book 79k — 79,000",
            "Số lượng dòng 1 *": 0,
        },
    )
    customer_service = FakeCustomerService(customers=sample_customers())
    book_service = FakeBookService(active_books=sample_active_books())
    order_service = FakeOrderService()

    monkeypatch.setattr(create_order_page, "st", fake_st)

    create_order_page.render_create_order_page(
        customer_service_module=customer_service,
        book_service_module=book_service,
        order_service_module=order_service,
    )

    assert order_service.created_payloads == []

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert ("error", "Dòng 1: số lượng phải lớn hơn 0.") in error_calls
    assert (
        "error",
        "Không thể lưu đơn hàng vì dữ liệu dòng sách chưa hợp lệ.",
    ) in error_calls


def test_render_create_order_page_shows_service_validation_error(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Lưu đơn hàng"},
        inputs={
            "Khách hàng *": "#1 — Nguyễn Văn A — 0900000001",
            "Ngày đặt hàng *": date(2026, 1, 31),
            "Số dòng sách": 1,
            "Sách dòng 1 *": "#10 — Book 79k — 79,000",
            "Số lượng dòng 1 *": 1,
        },
    )
    customer_service = FakeCustomerService(customers=sample_customers())
    book_service = FakeBookService(active_books=sample_active_books())
    order_service = FakeOrderService(
        create_error=ValidationError("Dữ liệu đơn hàng không hợp lệ.")
    )

    monkeypatch.setattr(create_order_page, "st", fake_st)

    create_order_page.render_create_order_page(
        customer_service_module=customer_service,
        book_service_module=book_service,
        order_service_module=order_service,
    )

    assert order_service.created_payloads == []

    error_calls = [call for call in fake_st.calls if call[0] == "error"]
    assert ("error", "Dữ liệu đơn hàng không hợp lệ.") in error_calls


def test_render_create_order_page_shows_error_when_loading_options_fails(monkeypatch):
    fake_st = FakeStreamlit()
    customer_service = FakeCustomerService(error=RuntimeError("Database error"))
    book_service = FakeBookService(active_books=sample_active_books())
    order_service = FakeOrderService()

    monkeypatch.setattr(create_order_page, "st", fake_st)

    create_order_page.render_create_order_page(
        customer_service_module=customer_service,
        book_service_module=book_service,
        order_service_module=order_service,
    )

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert "Lỗi khi tải dữ liệu tạo đơn" in error_calls[0][1]
    assert "Database error" in error_calls[0][1]