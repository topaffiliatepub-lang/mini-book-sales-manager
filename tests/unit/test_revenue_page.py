from __future__ import annotations

from datetime import date

import app.pages.revenue_page as revenue_page
from app.shared.exceptions import ValidationError


class FakeColumn:
    def __init__(self, fake_streamlit, index):
        self.fake_streamlit = fake_streamlit
        self.index = index

    def metric(self, label, value):
        self.fake_streamlit.calls.append(("metric", self.index, label, value))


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

    def info(self, text):
        self.calls.append(("info", text))

    def error(self, text):
        self.calls.append(("error", text))

    def date_input(self, label, value=None):
        self.calls.append(("date_input", label, value))
        return self.inputs.get(label, value)

    def columns(self, count):
        self.calls.append(("columns", count))
        return [FakeColumn(self, index) for index in range(count)]

    def dataframe(self, dataframe, use_container_width=False, hide_index=False):
        self.calls.append(("dataframe", use_container_width, hide_index))
        self.dataframes.append(dataframe)


class FakeRevenueService:
    def __init__(self, summary=None, error=None):
        self.summary = summary or {}
        self.error = error
        self.get_dashboard_summary_called_with = None

    def get_dashboard_summary(self, date_from=None, date_to=None):
        self.get_dashboard_summary_called_with = (date_from, date_to)

        if self.error is not None:
            raise self.error

        return self.summary


def zero_summary():
    return {
        "total_revenue": 0,
        "order_count": 0,
        "total_quantity": 0,
        "best_selling_books": [],
    }


def revenue_summary():
    return {
        "total_revenue": 268000,
        "order_count": 2,
        "total_quantity": 3,
        "best_selling_books": [
            {
                "book_id": 10,
                "book_title": "Book 79k",
                "quantity_sold": 2,
                "revenue": 158000,
            },
            {
                "book_id": 11,
                "book_title": "Book 189k",
                "quantity_sold": 1,
                "revenue": 189000,
            },
        ],
    }


def test_format_best_selling_books_for_table_returns_display_rows():
    rows = revenue_page.format_best_selling_books_for_table(
        revenue_summary()["best_selling_books"]
    )

    assert rows == [
        {
            "Mã sách": 10,
            "Tên sách": "Book 79k",
            "Số lượng bán": 2,
            "Doanh thu": 158000.0,
        },
        {
            "Mã sách": 11,
            "Tên sách": "Book 189k",
            "Số lượng bán": 1,
            "Doanh thu": 189000.0,
        },
    ]


def test_get_summary_values_support_expected_keys():
    summary = revenue_summary()

    assert revenue_page.get_total_revenue(summary) == 268000.0
    assert revenue_page.get_order_count(summary) == 2
    assert revenue_page.get_total_quantity(summary) == 3
    assert revenue_page.get_top_book_name(summary) == "Book 79k"


def test_render_revenue_page_shows_zero_empty_state(monkeypatch):
    fake_st = FakeStreamlit()
    revenue_service = FakeRevenueService(summary=zero_summary())

    monkeypatch.setattr(revenue_page, "st", fake_st)

    revenue_page.render_revenue_page(revenue_service_module=revenue_service)

    assert revenue_service.get_dashboard_summary_called_with == (None, None)

    assert ("header", "Doanh thu") in fake_st.calls
    assert ("subheader", "Bộ lọc") in fake_st.calls
    assert ("columns", 4) in fake_st.calls

    assert ("metric", 0, "Tổng doanh thu", "0 VND") in fake_st.calls
    assert ("metric", 1, "Số đơn", 0) in fake_st.calls
    assert ("metric", 2, "Số lượng sách bán", 0) in fake_st.calls
    assert ("metric", 3, "Sách bán chạy", "-") in fake_st.calls

    info_calls = [call for call in fake_st.calls if call[0] == "info"]

    assert len(info_calls) == 2
    assert "Doanh thu hiện là 0" in info_calls[0][1]
    assert "Chưa có dữ liệu sách bán chạy" in info_calls[1][1]

    assert fake_st.dataframes == []


def test_render_revenue_page_shows_kpis_and_best_selling_table(monkeypatch):
    fake_st = FakeStreamlit()
    revenue_service = FakeRevenueService(summary=revenue_summary())

    monkeypatch.setattr(revenue_page, "st", fake_st)

    revenue_page.render_revenue_page(revenue_service_module=revenue_service)

    assert revenue_service.get_dashboard_summary_called_with == (None, None)

    assert ("metric", 0, "Tổng doanh thu", "268,000 VND") in fake_st.calls
    assert ("metric", 1, "Số đơn", 2) in fake_st.calls
    assert ("metric", 2, "Số lượng sách bán", 3) in fake_st.calls
    assert ("metric", 3, "Sách bán chạy", "Book 79k") in fake_st.calls

    assert len(fake_st.dataframes) == 1
    assert len(fake_st.dataframes[0]) == 2
    assert list(fake_st.dataframes[0].columns) == [
        "Mã sách",
        "Tên sách",
        "Số lượng bán",
        "Doanh thu",
    ]


def test_render_revenue_page_passes_date_range_to_service(monkeypatch):
    fake_st = FakeStreamlit(
        inputs={
            "Từ ngày": date(2026, 1, 1),
            "Đến ngày": date(2026, 1, 31),
        }
    )
    revenue_service = FakeRevenueService(summary=revenue_summary())

    monkeypatch.setattr(revenue_page, "st", fake_st)

    revenue_page.render_revenue_page(revenue_service_module=revenue_service)

    assert revenue_service.get_dashboard_summary_called_with == (
        date(2026, 1, 1),
        date(2026, 1, 31),
    )


def test_render_revenue_page_rejects_invalid_date_range(monkeypatch):
    fake_st = FakeStreamlit(
        inputs={
            "Từ ngày": date(2026, 2, 1),
            "Đến ngày": date(2026, 1, 31),
        }
    )
    revenue_service = FakeRevenueService(summary=revenue_summary())

    monkeypatch.setattr(revenue_page, "st", fake_st)

    revenue_page.render_revenue_page(revenue_service_module=revenue_service)

    assert revenue_service.get_dashboard_summary_called_with is None

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert "Từ ngày không được lớn hơn Đến ngày" in error_calls[0][1]


def test_render_revenue_page_shows_service_validation_error(monkeypatch):
    fake_st = FakeStreamlit()
    revenue_service = FakeRevenueService(
        error=ValidationError("Ngày bắt đầu không được lớn hơn ngày kết thúc.")
    )

    monkeypatch.setattr(revenue_page, "st", fake_st)

    revenue_page.render_revenue_page(revenue_service_module=revenue_service)

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert error_calls[0][1] == "Ngày bắt đầu không được lớn hơn ngày kết thúc."


def test_render_revenue_page_shows_unexpected_service_error(monkeypatch):
    fake_st = FakeStreamlit()
    revenue_service = FakeRevenueService(
        error=RuntimeError("Database error")
    )

    monkeypatch.setattr(revenue_page, "st", fake_st)

    revenue_page.render_revenue_page(revenue_service_module=revenue_service)

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert "Lỗi khi tải dữ liệu doanh thu" in error_calls[0][1]
    assert "Database error" in error_calls[0][1]