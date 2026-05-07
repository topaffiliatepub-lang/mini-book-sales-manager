from __future__ import annotations

import app.pages.customers_page as customers_page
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

    def text_area(self, label, value=""):
        self.calls.append(("text_area", label, value))
        return self.inputs.get(label, value)

    def selectbox(self, label, options, index=0):
        self.calls.append(("selectbox", label, list(options), index))
        return self.inputs.get(label, list(options)[index])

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


class FakeCustomerService:
    def __init__(
        self,
        customers=None,
        create_error=None,
        update_error=None,
    ):
        self.customers = customers or []
        self.create_error = create_error
        self.update_error = update_error

        self.created_payloads = []
        self.updated_calls = []
        self.list_customers_called = False

    def create_customer(self, payload):
        if self.create_error is not None:
            raise self.create_error

        self.created_payloads.append(payload)

        new_customer = {
            "id": len(self.customers) + 1,
            **payload,
        }
        self.customers.append(new_customer)

        return new_customer

    def update_customer(self, customer_id, payload):
        if self.update_error is not None:
            raise self.update_error

        self.updated_calls.append((customer_id, payload))

        for customer in self.customers:
            if customer["id"] == customer_id:
                customer.update(payload)
                return customer

        raise ValidationError("Không tìm thấy khách hàng.")

    def list_customers(self):
        self.list_customers_called = True
        return self.customers


def test_build_create_customer_payload_normalizes_values():
    payload = customers_page.build_create_customer_payload(
        full_name="  Nguyễn Văn A  ",
        phone="  0900000001  ",
        email="  a@example.com  ",
        address="  Hà Nội  ",
        note="  Khách thân thiết  ",
    )

    assert payload == {
        "full_name": "Nguyễn Văn A",
        "phone": "0900000001",
        "email": "a@example.com",
        "address": "Hà Nội",
        "note": "Khách thân thiết",
    }


def test_build_update_customer_payload_normalizes_values():
    payload = customers_page.build_update_customer_payload(
        full_name="  Nguyễn Văn A Updated  ",
        phone="  0900000009  ",
        email="  updated@example.com  ",
        address="  TP.HCM  ",
        note="  Updated note  ",
    )

    assert payload == {
        "full_name": "Nguyễn Văn A Updated",
        "phone": "0900000009",
        "email": "updated@example.com",
        "address": "TP.HCM",
        "note": "Updated note",
    }


def test_format_customers_for_table_returns_display_rows():
    customers = [
        {
            "id": 1,
            "full_name": "Nguyễn Văn A",
            "phone": "0900000001",
            "email": "a@example.com",
            "address": "Hà Nội",
            "note": "Khách thân thiết",
        }
    ]

    result = customers_page.format_customers_for_table(customers)

    assert result == [
        {
            "ID": 1,
            "Họ tên": "Nguyễn Văn A",
            "Số điện thoại": "0900000001",
            "Email": "a@example.com",
            "Địa chỉ": "Hà Nội",
            "Ghi chú": "Khách thân thiết",
        }
    ]


def test_render_customers_page_shows_empty_state(monkeypatch):
    fake_st = FakeStreamlit()
    fake_service = FakeCustomerService(customers=[])

    monkeypatch.setattr(customers_page, "st", fake_st)

    customers_page.render_customers_page(customer_service_module=fake_service)

    assert ("header", "Khách hàng") in fake_st.calls
    assert ("subheader", "Thêm khách hàng mới") in fake_st.calls
    assert ("subheader", "Danh sách khách hàng") in fake_st.calls
    assert ("subheader", "Sửa khách hàng") in fake_st.calls

    info_calls = [call for call in fake_st.calls if call[0] == "info"]

    assert len(info_calls) == 2
    assert "Chưa có khách hàng nào" in info_calls[0][1]
    assert "Chưa có khách hàng để sửa" in info_calls[1][1]

    assert fake_service.list_customers_called is True


def test_render_customers_page_creates_customer_successfully(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Thêm khách hàng"},
        inputs={
            "Họ tên *": "Nguyễn Văn A",
            "Số điện thoại *": "0900000001",
            "Email": "a@example.com",
            "Địa chỉ": "Hà Nội",
            "Ghi chú": "Khách thân thiết",
        },
    )
    fake_service = FakeCustomerService(customers=[])

    monkeypatch.setattr(customers_page, "st", fake_st)

    customers_page.render_customers_page(customer_service_module=fake_service)

    assert fake_service.created_payloads == [
        {
            "full_name": "Nguyễn Văn A",
            "phone": "0900000001",
            "email": "a@example.com",
            "address": "Hà Nội",
            "note": "Khách thân thiết",
        }
    ]

    assert ("success", "Đã thêm khách hàng thành công.") in fake_st.calls
    assert fake_service.list_customers_called is True
    assert fake_st.last_dataframe is not None
    assert len(fake_st.last_dataframe) == 1


def test_render_customers_page_shows_create_validation_error(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Thêm khách hàng"},
        inputs={
            "Họ tên *": "",
            "Số điện thoại *": "0900000001",
            "Email": "a@example.com",
            "Địa chỉ": "",
            "Ghi chú": "",
        },
    )
    fake_service = FakeCustomerService(
        customers=[],
        create_error=ValidationError("Họ tên khách hàng là bắt buộc."),
    )

    monkeypatch.setattr(customers_page, "st", fake_st)

    customers_page.render_customers_page(customer_service_module=fake_service)

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert "Họ tên khách hàng là bắt buộc" in error_calls[0][1]
    assert fake_service.created_payloads == []


def test_render_customers_page_renders_existing_customers_table(monkeypatch):
    fake_st = FakeStreamlit()
    fake_service = FakeCustomerService(
        customers=[
            {
                "id": 1,
                "full_name": "Nguyễn Văn A",
                "phone": "0900000001",
                "email": "a@example.com",
                "address": "Hà Nội",
                "note": "Khách thân thiết",
            },
            {
                "id": 2,
                "full_name": "Trần Thị B",
                "phone": "0900000002",
                "email": "b@example.com",
                "address": "Đà Nẵng",
                "note": "",
            },
        ]
    )

    monkeypatch.setattr(customers_page, "st", fake_st)

    customers_page.render_customers_page(customer_service_module=fake_service)

    assert fake_st.last_dataframe is not None
    assert len(fake_st.last_dataframe) == 2
    assert list(fake_st.last_dataframe.columns) == [
        "ID",
        "Họ tên",
        "Số điện thoại",
        "Email",
        "Địa chỉ",
        "Ghi chú",
    ]


def test_render_customers_page_updates_customer_successfully(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Cập nhật khách hàng"},
        inputs={
            "Chọn khách hàng cần sửa": "#1 — Nguyễn Văn A — 0900000001",
            "Họ tên sửa *": "Nguyễn Văn A Updated",
            "Số điện thoại sửa *": "0900000009",
            "Email sửa": "updated@example.com",
            "Địa chỉ sửa": "TP.HCM",
            "Ghi chú sửa": "Updated note",
        },
    )
    fake_service = FakeCustomerService(
        customers=[
            {
                "id": 1,
                "full_name": "Nguyễn Văn A",
                "phone": "0900000001",
                "email": "a@example.com",
                "address": "Hà Nội",
                "note": "Khách thân thiết",
            }
        ]
    )

    monkeypatch.setattr(customers_page, "st", fake_st)

    customers_page.render_customers_page(customer_service_module=fake_service)

    assert fake_service.updated_calls == [
        (
            1,
            {
                "full_name": "Nguyễn Văn A Updated",
                "phone": "0900000009",
                "email": "updated@example.com",
                "address": "TP.HCM",
                "note": "Updated note",
            },
        )
    ]

    assert ("success", "Đã cập nhật khách hàng thành công.") in fake_st.calls


def test_render_customers_page_updates_phone_only_successfully(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Cập nhật khách hàng"},
        inputs={
            "Chọn khách hàng cần sửa": "#1 — Nguyễn Văn A — 0900000001",
            "Họ tên sửa *": "Nguyễn Văn A",
            "Số điện thoại sửa *": "0900000099",
            "Email sửa": "a@example.com",
            "Địa chỉ sửa": "Hà Nội",
            "Ghi chú sửa": "Khách thân thiết",
        },
    )
    fake_service = FakeCustomerService(
        customers=[
            {
                "id": 1,
                "full_name": "Nguyễn Văn A",
                "phone": "0900000001",
                "email": "a@example.com",
                "address": "Hà Nội",
                "note": "Khách thân thiết",
            }
        ]
    )

    monkeypatch.setattr(customers_page, "st", fake_st)

    customers_page.render_customers_page(customer_service_module=fake_service)

    assert fake_service.updated_calls[0][0] == 1
    assert fake_service.updated_calls[0][1]["phone"] == "0900000099"


def test_render_customers_page_shows_update_validation_error(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Cập nhật khách hàng"},
        inputs={
            "Chọn khách hàng cần sửa": "#1 — Nguyễn Văn A — 0900000001",
            "Họ tên sửa *": "",
            "Số điện thoại sửa *": "0900000001",
            "Email sửa": "a@example.com",
            "Địa chỉ sửa": "Hà Nội",
            "Ghi chú sửa": "",
        },
    )
    fake_service = FakeCustomerService(
        customers=[
            {
                "id": 1,
                "full_name": "Nguyễn Văn A",
                "phone": "0900000001",
                "email": "a@example.com",
                "address": "Hà Nội",
                "note": "",
            }
        ],
        update_error=ValidationError("Họ tên khách hàng là bắt buộc."),
    )

    monkeypatch.setattr(customers_page, "st", fake_st)

    customers_page.render_customers_page(customer_service_module=fake_service)

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert "Họ tên khách hàng là bắt buộc" in error_calls[0][1]
    assert fake_service.updated_calls == []