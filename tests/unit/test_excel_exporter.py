from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from app.exports.excel_exporter import create_excel_file


def _coerce_excel_bytes(excel_file: Any) -> bytes:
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

    raise TypeError(f"Không chuyển được create_excel_file() result sang bytes: {type(excel_file)}")


def _sample_export_data():
    return {
        "date_from": "2026-05-01",
        "date_to": "2026-05-31",
        "orders": [
            {
                "order_id": 1,
                "customer_id": 1,
                "order_date": "2026-05-06",
                "total_amount": 457000,
                "note": "Đóng gói cẩn thận",
            }
        ],
        "order_items": [
            {
                "order_item_id": 1,
                "order_id": 1,
                "book_id": 1,
                "quantity": 1,
                "unit_price": 79000,
                "line_total": 79000,
            },
            {
                "order_item_id": 2,
                "order_id": 1,
                "book_id": 2,
                "quantity": 2,
                "unit_price": 189000,
                "line_total": 378000,
            },
        ],
        "customers": [
            {
                "customer_id": 1,
                "full_name": "Nguyễn Văn A",
                "phone": "0901234567",
                "email": "a@example.com",
                "address": "Hà Nội",
            }
        ],
        "books": [
            {
                "book_id": 1,
                "title": "Nhà Giả Kim",
                "author": "Paulo Coelho",
                "isbn": "",
                "selling_price": 79000,
                "status": "active",
            },
            {
                "book_id": 2,
                "title": "Clean Code",
                "author": "Robert C. Martin",
                "isbn": "",
                "selling_price": 189000,
                "status": "active",
            },
        ],
    }


def test_create_excel_file_returns_excel_binary():
    excel_file = create_excel_file(_sample_export_data())
    excel_bytes = _coerce_excel_bytes(excel_file)

    assert isinstance(excel_bytes, bytes)
    assert len(excel_bytes) > 0


def test_create_excel_file_contains_required_four_sheets():
    excel_file = create_excel_file(_sample_export_data())
    excel_bytes = _coerce_excel_bytes(excel_file)

    workbook = load_workbook(BytesIO(excel_bytes))

    assert workbook.sheetnames == [
        "orders",
        "order_items",
        "customers",
        "books",
    ]


def test_create_excel_file_writes_orders_sheet_data_correctly():
    excel_file = create_excel_file(_sample_export_data())
    excel_bytes = _coerce_excel_bytes(excel_file)

    workbook = load_workbook(BytesIO(excel_bytes))
    worksheet = workbook["orders"]

    headers = [cell.value for cell in worksheet[1]]
    first_data_row = [cell.value for cell in worksheet[2]]

    assert headers == [
        "order_id",
        "customer_id",
        "order_date",
        "total_amount",
        "note",
    ]

    assert first_data_row[0] == 1
    assert first_data_row[1] == 1
    assert first_data_row[3] == 457000


def test_create_excel_file_writes_order_items_customers_and_books_sheet():
    excel_file = create_excel_file(_sample_export_data())
    excel_bytes = _coerce_excel_bytes(excel_file)

    workbook = load_workbook(BytesIO(excel_bytes))

    order_items_sheet = workbook["order_items"]
    customers_sheet = workbook["customers"]
    books_sheet = workbook["books"]

    assert order_items_sheet.max_row == 3
    assert customers_sheet.max_row == 2
    assert books_sheet.max_row == 3

    order_item_headers = [cell.value for cell in order_items_sheet[1]]
    customer_headers = [cell.value for cell in customers_sheet[1]]
    book_headers = [cell.value for cell in books_sheet[1]]

    assert order_item_headers == [
        "order_item_id",
        "order_id",
        "book_id",
        "quantity",
        "unit_price",
        "line_total",
    ]
    assert customer_headers == [
        "customer_id",
        "full_name",
        "phone",
        "email",
        "address",
    ]
    assert book_headers == [
        "book_id",
        "title",
        "author",
        "isbn",
        "selling_price",
        "status",
    ]