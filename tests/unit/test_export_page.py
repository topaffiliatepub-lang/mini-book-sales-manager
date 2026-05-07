from __future__ import annotations

from datetime import date
from io import BytesIO

import app.pages.export_page as export_page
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
        self.downloads = []

    def header(self, text):
        self.calls.append(("header", text))

    def caption(self, text):
        self.calls.append(("caption", text))

    def subheader(self, text):
        self.calls.append(("subheader", text))

    def info(self, text):
        self.calls.append(("info", text))

    def success(self, text):
        self.calls.append(("success", text))

    def error(self, text):
        self.calls.append(("error", text))

    def form(self, key):
        self.calls.append(("form", key))
        return FakeForm(self)

    def date_input(self, label, value=None):
        self.calls.append(("date_input", label, value))
        return self.inputs.get(label, value)

    def form_submit_button(self, label):
        self.calls.append(("form_submit_button", label))
        return label in self.submitted_buttons

    def download_button(
        self,
        label,
        data,
        file_name,
        mime,
        use_container_width=False,
    ):
        self.calls.append(
            (
                "download_button",
                label,
                file_name,
                mime,
                use_container_width,
            )
        )
        self.downloads.append(
            {
                "label": label,
                "data": data,
                "file_name": file_name,
                "mime": mime,
                "use_container_width": use_container_width,
            }
        )
        return False


class FakeExportService:
    def __init__(self, export_data=None, error=None):
        self.export_data = export_data or sample_export_data()
        self.error = error
        self.prepare_export_data_calls = []

    def prepare_export_data(self, date_from=None, date_to=None):
        self.prepare_export_data_calls.append((date_from, date_to))

        if self.error is not None:
            raise self.error

        return self.export_data


class FakeExcelExporter:
    def __init__(self, excel_file=b"excel-bytes", error=None):
        self.excel_file = excel_file
        self.error = error
        self.create_excel_file_calls = []

    def create_excel_file(self, export_data):
        self.create_excel_file_calls.append(export_data)

        if self.error is not None:
            raise self.error

        return self.excel_file


def sample_export_data():
    return {
        "date_from": date(2026, 1, 1),
        "date_to": date(2026, 1, 31),
        "orders": [
            {
                "order_id": 1,
                "customer_id": 1,
                "order_date": date(2026, 1, 31),
                "total_amount": 268000,
                "note": "",
            }
        ],
        "order_items": [
            {
                "order_item_id": 1,
                "order_id": 1,
                "book_id": 10,
                "quantity": 1,
                "unit_price": 79000,
                "line_total": 79000,
            },
            {
                "order_item_id": 2,
                "order_id": 1,
                "book_id": 11,
                "quantity": 1,
                "unit_price": 189000,
                "line_total": 189000,
            },
        ],
        "customers": [
            {
                "customer_id": 1,
                "full_name": "Nguyễn Văn A",
                "phone": "0900000001",
                "email": "a@example.com",
                "address": "Hà Nội",
            }
        ],
        "books": [
            {
                "book_id": 10,
                "title": "Book 79k",
                "author": "Author A",
                "isbn": "",
                "selling_price": 79000,
                "status": "active",
            },
            {
                "book_id": 11,
                "title": "Book 189k",
                "author": "Author B",
                "isbn": "",
                "selling_price": 189000,
                "status": "active",
            },
        ],
    }


def test_build_export_filename_without_date_range():
    result = export_page.build_export_filename()

    assert result == "mini_book_sales_export_all.xlsx"


def test_build_export_filename_with_date_range():
    result = export_page.build_export_filename(
        date_from=date(2026, 1, 1),
        date_to=date(2026, 1, 31),
    )

    assert result == "mini_book_sales_export_2026-01-01_to_2026-01-31.xlsx"


def test_coerce_excel_file_to_bytes_accepts_bytes():
    assert export_page.coerce_excel_file_to_bytes(b"abc") == b"abc"


def test_coerce_excel_file_to_bytes_accepts_bytesio():
    excel_file = BytesIO(b"abc")

    assert export_page.coerce_excel_file_to_bytes(excel_file) == b"abc"


def test_render_export_page_initial_state_without_submit(monkeypatch):
    fake_st = FakeStreamlit()
    export_service = FakeExportService()
    excel_exporter = FakeExcelExporter()

    monkeypatch.setattr(export_page, "st", fake_st)

    export_page.render_export_page(
        export_service_module=export_service,
        excel_exporter_module=excel_exporter,
    )

    assert ("header", "Xuất Excel") in fake_st.calls
    assert ("subheader", "Bộ lọc xuất Excel") in fake_st.calls
    assert export_service.prepare_export_data_calls == []
    assert excel_exporter.create_excel_file_calls == []
    assert fake_st.downloads == []


def test_render_export_page_submits_and_downloads_excel_file(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Tạo file Excel"},
        inputs={
            "Từ ngày": date(2026, 1, 1),
            "Đến ngày": date(2026, 1, 31),
        },
    )
    export_data = sample_export_data()
    export_service = FakeExportService(export_data=export_data)
    excel_exporter = FakeExcelExporter(excel_file=b"excel-bytes")

    monkeypatch.setattr(export_page, "st", fake_st)

    export_page.render_export_page(
        export_service_module=export_service,
        excel_exporter_module=excel_exporter,
    )

    assert export_service.prepare_export_data_calls == [
        (date(2026, 1, 1), date(2026, 1, 31))
    ]

    assert excel_exporter.create_excel_file_calls == [export_data]

    assert ("success", "Đã tạo file Excel thành công.") in fake_st.calls

    assert len(fake_st.downloads) == 1
    assert fake_st.downloads[0]["label"] == "Tải file Excel"
    assert fake_st.downloads[0]["data"] == b"excel-bytes"
    assert (
        fake_st.downloads[0]["file_name"]
        == "mini_book_sales_export_2026-01-01_to_2026-01-31.xlsx"
    )
    assert fake_st.downloads[0]["mime"] == export_page.EXCEL_MIME_TYPE


def test_render_export_page_shows_no_data_validation_error(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Tạo file Excel"},
    )
    export_service = FakeExportService(
        error=ValidationError("Không có đơn hàng nào phù hợp để xuất Excel.")
    )
    excel_exporter = FakeExcelExporter()

    monkeypatch.setattr(export_page, "st", fake_st)

    export_page.render_export_page(
        export_service_module=export_service,
        excel_exporter_module=excel_exporter,
    )

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert "Không có đơn hàng nào phù hợp" in error_calls[0][1]
    assert excel_exporter.create_excel_file_calls == []
    assert fake_st.downloads == []


def test_render_export_page_shows_service_runtime_error(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Tạo file Excel"},
    )
    export_service = FakeExportService(error=RuntimeError("Database error"))
    excel_exporter = FakeExcelExporter()

    monkeypatch.setattr(export_page, "st", fake_st)

    export_page.render_export_page(
        export_service_module=export_service,
        excel_exporter_module=excel_exporter,
    )

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert "Lỗi khi chuẩn bị dữ liệu xuất Excel" in error_calls[0][1]
    assert "Database error" in error_calls[0][1]
    assert excel_exporter.create_excel_file_calls == []


def test_render_export_page_shows_excel_exporter_error(monkeypatch):
    fake_st = FakeStreamlit(
        submitted_buttons={"Tạo file Excel"},
    )
    export_service = FakeExportService(export_data=sample_export_data())
    excel_exporter = FakeExcelExporter(error=RuntimeError("OpenPyXL error"))

    monkeypatch.setattr(export_page, "st", fake_st)

    export_page.render_export_page(
        export_service_module=export_service,
        excel_exporter_module=excel_exporter,
    )

    error_calls = [call for call in fake_st.calls if call[0] == "error"]

    assert len(error_calls) == 1
    assert "Lỗi khi tạo file Excel" in error_calls[0][1]
    assert "OpenPyXL error" in error_calls[0][1]
    assert fake_st.downloads == []


def test_render_export_summary_reports_four_sheets(monkeypatch):
    fake_st = FakeStreamlit()

    monkeypatch.setattr(export_page, "st", fake_st)

    export_page.render_export_summary(sample_export_data())

    info_calls = [call for call in fake_st.calls if call[0] == "info"]

    assert len(info_calls) == 1
    assert "orders (1 dòng)" in info_calls[0][1]
    assert "order_items (2 dòng)" in info_calls[0][1]
    assert "customers (1 dòng)" in info_calls[0][1]
    assert "books (2 dòng)" in info_calls[0][1]