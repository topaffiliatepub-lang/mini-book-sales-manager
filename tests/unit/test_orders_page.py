from __future__ import annotations

from datetime import date

import app.pages.orders_page as orders_page
from app.shared.exceptions import ValidationError


class FakeStreamlit:
    def __init__(self, inputs=None):
        self.inputs = inputs or {}
        self.calls = []
        self.dataframes = []

    def header(self, text):
        self.calls.append(("header", text))

    def caption(self, text):
        self.calls.append(("caption", text))

    def subheader(self, text):
        self.calls.append(("subheader", text))

    def markdown(self, text):
        self.calls.append(("markdown", text))

    def info(self, text):
        self.calls.append(("info", text))

    def warning(self, text):
        self.calls.append(("warning", text))

    def error(self, text):
        self.calls.append(("error", text))

    def success(self, text):
        self.calls.append(("success", text))

    def date_input(self, label, value=None):
        self.calls.append(("date_input", label, value))
        return self.inputs.get(label, value)

    def text_input(self, label, value=""):
        self.calls.append(("text_input", label, value))
        return self.inputs.get(label, value)

    def selectbox(self, label, options, index=0):
        self.calls.append(("selectbox", label, list(options), index))
        return self.inputs.get(label, list(options)[index])

    def dataframe(self, dataframe, use_container_width=False, hide_index=False):
        self.calls.append(("dataframe", use_container_width, hide_index))
        self.dataframes.append(dataframe)


class FakeOrderService:
    def __init__(
        self,
        orders=None,
        details=None,
        list_error=None,
        detail_error=None,
    ):
        self.orders = orders or []
        self.details = details or {}
        self.list_error = list_error
        self.detail_error = detail_error

        self.list_orders_called = False
        self.get_order_detail_calls = []

    def list_orders(self):
        self.list_orders_called = True

        if self.list_error is not None:
            raise self.list_error

        return self.orders

    def get_order_detail(self, order_id):
        self.get_order_detail_calls.append(order_id)

        if self.detail_error is not None:
            raise self.detail_error

        return self.details.get(order_id)


def sample_orders():
    return [
        {
            "id": 100,
            "order_date": date(2026, 1, 31),
            "customer_name": "Nguyễn Văn A",
            "customer_phone": "0900000001",
            "total_amount": 268000,
            "note": "Giao buổi chiều",
        },
        {
            "id": 101,
            "order_date": date(2026, 2, 1),
            "customer_name": "Trần Thị B",
            "customer_phone": "0900000002",
            "total_amount": 99000,
            "note": "",
        },
    ]


def sample_order_detail():
    return {
        "order": {
            "id": 100,
            "order_date": date(2026, 1, 31),
            "total_amount": 268000,
            "note": "Giao buổi chiều",
        },
        "customer": {
            "id": 1,
            "full_name": "Nguyễn Văn A",
            "phone": "0900000001",
            "email": "a@example.com",
        },
        "items": [
            {
                "book_id": 10,
                "book_title": "Book 79k",
                "quantity": 1,
                "unit_price": 79000,
                "line_total": 79000,
            },
            {
                "book_id": 11,
                "book_title": "Book 189k",
                "quantity": 1,
                "unit_price": 189000,
                "line_total": 189000,
            },
        ],
    }


def test_format_orders_for_table_returns_display_rows():
    result = orders_page.format_orders_for_table(sample_orders())

    assert result == [
        {
            "Mã đơn": 100,
            "Ngày đặt": "2026-01-31",
            "Khách hàng": "Nguyễn Văn A",
            "Số điện thoại": "0900000001",
            "Tổng tiền": 268000.0,
            "Ghi chú": "Giao buổi chiều",
        },
        {
            "Mã đơn": 101,
            "Ngày đặt": "2026-02-01",
            "Khách hàng": "Trần Thị B",
            "Số điện thoại": "0900000002",
            "Tổng tiền": 99000.0,
            "Ghi chú": "",
        },
    ]


def test_format_order_items_for_table_returns_two_items():
    detail = sample_order_detail()

    result = orders_page.format_order_items_for_table(detail["items"])

    assert result == [
        {
            "Dòng": 1,
            "Mã sách": 10,
            "Tên sách": "Book 79k",
            "Số lượng": 1,
            "Đơn giá": 79000.0,
            "Thành tiền": 79000.0,
        },
        {
            "Dòng": 2,
            "Mã sách": 11,
            "Tên sách": "Book 189k",
            "Số lượng": 1,
            "Đơn giá": 189000.0,
            "Thành tiền": 189000.0,
        },
    ]


def test_build_order_select_label_formats_order():
    result = orders_page.build_order_select_label(sample_orders()[0])

    assert result == "#100 — Nguyễn Văn A — 2026-01-31 — 268,000"


def test_filter_orders_by_date_range():
    result = orders_page.filter_orders(
        sample_orders(),
        date_from=date(2026, 2, 1),
        date_to=date(2026, 2, 28),
        keyword="",
    )

    assert len(result) == 1
    assert result[0]["id"] == 101


def test_filter_orders_by_keyword_customer_name():
    result = orders_page.filter_orders(
        sample_orders(),
        date_from=None,
        date_to=None,
        keyword="Nguyễn",
    )

    assert len(result) == 1
    assert result[0]["id"] == 100


def test_filter_orders_by_keyword_order_id():
    result = orders_page.filter_orders(
        sample_orders(),
        date_from=None,
        date_to=None,
        keyword="101",
    )

    assert len(result) == 1
    assert result[0]["id"] == 101


def test_filter_orders_returns_empty_when_no_match():
    result = orders_page.filter_orders(
        sample_orders(),
        date_from=None,
        date_to=None,
        keyword="Không tồn tại",
    )

    assert result == []


def test_render_orders_page_shows_empty_state_when_no_orders(monkeypatch):
    fake_st = FakeStreamlit()
    order_service = FakeOrderService(orders=[])

    monkeypatch.setattr(orders_page, "st", fake_st)

    orders_page.render_orders_page(order_service_module=order_service)

    assert order_service.list_orders_called is True

    info_calls = [call for call in fake_st.calls if call[0] == "info"]

    assert len(info_calls) == 1
    assert "Chưa có đơn hàng nào" in info_calls[0][1]
    assert fake_st.dataframes == []


def test_render_orders_page_renders_order_table_and_selected_detail(monkeypatch):
    fake_st = FakeStreamlit(
        inputs={
            "Chọn đơn hàng để xem chi tiết": "#100 — Nguyễn Văn A — 2026-01-31 — 268,000",
        }
    )
    order_service = FakeOrderService(
        orders=sample_orders(),
        details={
            100: sample_order_detail(),
        },
    )

    monkeypatch.setattr(orders_page, "st", fake_st)

    orders_page.render_orders_page(order_service_module=order_service)

    assert order_service.list_orders_called is True
    assert order_service.get_order_detail_calls == [100]

    assert ("header", "Danh sách đơn") in fake_st.calls
    assert ("subheader", "Bộ lọc") in fake_st.calls
    assert ("subheader", "Danh sách đơn hàng") in fake_st.calls
    assert ("subheader", "Chi tiết đơn hàng") in fake_st.calls

    assert len(fake_st.dataframes) == 2

    order_list_dataframe = fake_st.dataframes[0]
    detail_items_dataframe = fake_st.dataframes[1]

    assert len(order_list_dataframe) == 2
    assert len(detail_items_dataframe) == 2

    assert detail_items_dataframe.iloc[0]["Tên sách"] == "Book 79k"
    assert detail_items_dataframe.iloc[1]["Tên sách"] == "Book 189k"

    assert (
        "success",
        "Tổng tiền đơn hàng: 268,000 VND",
    ) in fake_st.calls


def test_render_orders_page_shows_empty_filtered_state(monkeypatch):
    fake_st = FakeStreamlit(
        inputs={
            "Từ khóa": "Không tồn tại",
        }
    )
    order_service = FakeOrderService(orders=sample_orders())

    monkeypatch.setattr(orders_page, "st", fake_st)

    orders_page.render_orders_page(order_service_module=order_service)

    info_calls = [call for call in fake_st.calls if call[0] == "info"]

    assert len(info_calls) == 1
    assert "Không có đơn hàng phù hợp với bộ lọc" in info_calls[0][1]
    assert fake_st.dataframes == []
    assert order_service.get_order_detail_calls == []


def test_render_orders_page_filters_by_date_and_renders_detail(monkeypatch):
    fake_st = FakeStreamlit(
        inputs={
            "Từ ngày": date(2026, 2, 1),
            "Đến ngày": date(2026, 2, 28),
            "Chọn đơn hàng để xem chi tiết": "#101 — Trần Thị B — 2026-02-01 — 99,000",
        }
    )
    detail_101 = {
        "order": {
            "id": 101,
            "order_date": date(2026, 2, 1),
            "total_amount": 99000,
            "note": "",
        },
        "customer": {
            "id": 2,
            "full_name": "Trần Thị B",
            "phone": "0900000002",
            "email": "",
        },
        "items": [
            {
                "book_id": 10,
                "book_title": "Book 79k",
                "quantity": 1,
                "unit_price": 99000,
                "line_total": 99000,
            },
        ],
    }
    order_service = FakeOrderService(
        orders=sample_orders(),
        details={
            101: detail_101,
        },
    )

    monkeypatch.setattr(orders_page, "st", fake_st)

    orders_page.render_orders_page(order_service_module=order_service)

    assert len(fake_st.dataframes) == 2
    assert len(fake_st.dataframes[0]) == 1
    assert fake_st.dataframes[0].iloc[0]["Mã đơn"] == 101
    assert order_service.get_order_detail_calls == [101]


def test_render_orders_page_rejects_invalid_date_range(monkeypatch):
    fake_st = FakeStreamlit(
        inputs={
            "Từ ngày": date(2026, 2, 28),
            "Đến ngày": date(2026, 2, 1),
        }
    )
    order_service = FakeOrderService(orders=sample_orders())

    monkeypatch.setattr(orders_page, "st", fake_st)

    orders_page.render_orders_page(order_service_module=order_service)

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert "Từ ngày không được lớn hơn Đến ngày" in error_calls[0][1]
    assert fake_st.dataframes == []
    assert order_service.get_order_detail_calls == []


def test_render_order_detail_shows_two_items(monkeypatch):
    fake_st = FakeStreamlit()
    order_service = FakeOrderService(
        details={
            100: sample_order_detail(),
        }
    )

    monkeypatch.setattr(orders_page, "st", fake_st)

    orders_page.render_order_detail(
        100,
        order_service_module=order_service,
    )

    assert order_service.get_order_detail_calls == [100]
    assert ("subheader", "Chi tiết đơn hàng") in fake_st.calls
    assert ("markdown", "**Mã đơn:** #100") in fake_st.calls
    assert ("markdown", "**Khách hàng:** Nguyễn Văn A") in fake_st.calls

    assert len(fake_st.dataframes) == 1
    assert len(fake_st.dataframes[0]) == 2

    assert (
        "success",
        "Tổng tiền đơn hàng: 268,000 VND",
    ) in fake_st.calls


def test_render_order_detail_shows_not_found_error(monkeypatch):
    fake_st = FakeStreamlit()
    order_service = FakeOrderService(details={})

    monkeypatch.setattr(orders_page, "st", fake_st)

    orders_page.render_order_detail(
        999,
        order_service_module=order_service,
    )

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert "Không tìm thấy đơn hàng #999" in error_calls[0][1]


def test_render_order_detail_shows_service_validation_error(monkeypatch):
    fake_st = FakeStreamlit()
    order_service = FakeOrderService(
        detail_error=ValidationError("Không tìm thấy đơn hàng.")
    )

    monkeypatch.setattr(orders_page, "st", fake_st)

    orders_page.render_order_detail(
        999,
        order_service_module=order_service,
    )

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert error_calls[0][1] == "Không tìm thấy đơn hàng."


def test_render_orders_page_shows_list_error(monkeypatch):
    fake_st = FakeStreamlit()
    order_service = FakeOrderService(
        list_error=RuntimeError("Database error")
    )

    monkeypatch.setattr(orders_page, "st", fake_st)

    orders_page.render_orders_page(order_service_module=order_service)

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert "Lỗi khi tải danh sách đơn hàng" in error_calls[0][1]
    assert "Database error" in error_calls[0][1]