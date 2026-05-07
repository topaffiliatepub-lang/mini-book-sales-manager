from datetime import date

import pytest

from app.application.services.export_service import (
    prepare_export_data,
    validate_export_data_available,
    validate_export_request,
)
from app.shared.exceptions import ValidationError


class FakeExportRepository:
    def __init__(
        self,
        orders=None,
        order_items=None,
        customers=None,
        books=None,
    ):
        self.orders = orders
        self.order_items = order_items
        self.customers = customers
        self.books = books

        self.get_orders_for_export_called_with = None
        self.get_order_items_for_export_called_with = None
        self.get_customers_for_export_called_with = None
        self.get_books_for_export_called_with = None

    def get_orders_for_export(self, date_from=None, date_to=None):
        self.get_orders_for_export_called_with = (date_from, date_to)
        return self.orders

    def get_order_items_for_export(self, order_ids):
        self.get_order_items_for_export_called_with = order_ids
        return self.order_items

    def get_customers_for_export(self, customer_ids):
        self.get_customers_for_export_called_with = customer_ids
        return self.customers

    def get_books_for_export(self, book_ids):
        self.get_books_for_export_called_with = book_ids
        return self.books


def test_validate_export_data_available_accepts_non_empty_orders():
    orders = [
        {
            "id": 1,
            "customer_id": 1,
            "order_date": date(2026, 1, 1),
            "total_amount": 268000,
        }
    ]

    validate_export_data_available(orders)


def test_validate_export_data_available_rejects_empty_orders():
    with pytest.raises(ValidationError) as exc_info:
        validate_export_data_available([])

    assert "Không có đơn hàng" in str(exc_info.value)


def test_validate_export_request_accepts_valid_date_range_with_orders():
    orders = [
        {
            "id": 1,
            "customer_id": 1,
            "order_date": date(2026, 1, 1),
            "total_amount": 268000,
        }
    ]

    repository = FakeExportRepository(orders=orders)

    result = validate_export_request(
        "2026-01-01",
        "2026-01-31",
        repository=repository,
    )

    assert result == {
        "date_from": date(2026, 1, 1),
        "date_to": date(2026, 1, 31),
        "orders": orders,
    }

    assert repository.get_orders_for_export_called_with == (
        date(2026, 1, 1),
        date(2026, 1, 31),
    )


def test_validate_export_request_allows_empty_date_range_when_orders_exist():
    orders = [
        {
            "id": 1,
            "customer_id": 1,
            "order_date": date(2026, 1, 1),
            "total_amount": 268000,
        }
    ]

    repository = FakeExportRepository(orders=orders)

    result = validate_export_request(repository=repository)

    assert result["date_from"] is None
    assert result["date_to"] is None
    assert result["orders"] == orders

    assert repository.get_orders_for_export_called_with == (None, None)


def test_validate_export_request_rejects_invalid_date_range_before_calling_repository():
    repository = FakeExportRepository(
        orders=[
            {
                "id": 1,
                "customer_id": 1,
                "order_date": date(2026, 1, 1),
                "total_amount": 268000,
            }
        ]
    )

    with pytest.raises(ValidationError) as exc_info:
        validate_export_request(
            "2026-02-01",
            "2026-01-31",
            repository=repository,
        )

    assert "Ngày bắt đầu không được lớn hơn ngày kết thúc" in str(exc_info.value)
    assert repository.get_orders_for_export_called_with is None


def test_validate_export_request_rejects_invalid_date_format_before_calling_repository():
    repository = FakeExportRepository(
        orders=[
            {
                "id": 1,
                "customer_id": 1,
                "order_date": date(2026, 1, 1),
                "total_amount": 268000,
            }
        ]
    )

    with pytest.raises(ValidationError) as exc_info:
        validate_export_request(
            "01.01.2026",
            "2026-01-31",
            repository=repository,
        )

    assert "không đúng định dạng ngày" in str(exc_info.value)
    assert repository.get_orders_for_export_called_with is None


def test_validate_export_request_rejects_when_no_orders_available():
    repository = FakeExportRepository(orders=[])

    with pytest.raises(ValidationError) as exc_info:
        validate_export_request(
            "2026-01-01",
            "2026-01-31",
            repository=repository,
        )

    assert "Không có đơn hàng" in str(exc_info.value)

    assert repository.get_orders_for_export_called_with == (
        date(2026, 1, 1),
        date(2026, 1, 31),
    )


def test_prepare_export_data_returns_four_sheet_data_for_one_order():
    repository = FakeExportRepository(
        orders=[
            {
                "id": 1,
                "customer_id": 10,
                "order_date": date(2026, 1, 1),
                "total_amount": 268000,
                "note": "Khách mua tại cửa hàng",
            }
        ],
        order_items=[
            {
                "id": 100,
                "order_id": 1,
                "book_id": 501,
                "quantity": 2,
                "unit_price": 89000,
                "line_total": 178000,
            },
            {
                "id": 101,
                "order_id": 1,
                "book_id": 502,
                "quantity": 1,
                "unit_price": 90000,
                "line_total": 90000,
            },
        ],
        customers=[
            {
                "id": 10,
                "full_name": "Nguyễn Văn A",
                "phone": "0900000001",
                "email": "a@example.com",
                "address": "Hà Nội",
            }
        ],
        books=[
            {
                "id": 501,
                "title": "Clean Code",
                "author": "Robert C. Martin",
                "isbn": "ISBN-001",
                "selling_price": 99000,
                "status": "active",
            },
            {
                "id": 502,
                "title": "Python Crash Course",
                "author": "Eric Matthes",
                "isbn": "ISBN-002",
                "selling_price": 90000,
                "status": "active",
            },
        ],
    )

    result = prepare_export_data(
        "2026-01-01",
        "2026-01-31",
        repository=repository,
    )

    assert result["date_from"] == date(2026, 1, 1)
    assert result["date_to"] == date(2026, 1, 31)

    assert list(result.keys()) == [
        "date_from",
        "date_to",
        "orders",
        "order_items",
        "customers",
        "books",
    ]

    assert result["orders"] == [
        {
            "order_id": 1,
            "customer_id": 10,
            "order_date": date(2026, 1, 1),
            "total_amount": 268000.0,
            "note": "Khách mua tại cửa hàng",
        }
    ]

    assert result["order_items"] == [
        {
            "order_item_id": 100,
            "order_id": 1,
            "book_id": 501,
            "quantity": 2,
            "unit_price": 89000.0,
            "line_total": 178000.0,
        },
        {
            "order_item_id": 101,
            "order_id": 1,
            "book_id": 502,
            "quantity": 1,
            "unit_price": 90000.0,
            "line_total": 90000.0,
        },
    ]

    assert result["customers"] == [
        {
            "customer_id": 10,
            "full_name": "Nguyễn Văn A",
            "phone": "0900000001",
            "email": "a@example.com",
            "address": "Hà Nội",
        }
    ]

    assert result["books"] == [
        {
            "book_id": 501,
            "title": "Clean Code",
            "author": "Robert C. Martin",
            "isbn": "ISBN-001",
            "selling_price": 99000.0,
            "status": "active",
        },
        {
            "book_id": 502,
            "title": "Python Crash Course",
            "author": "Eric Matthes",
            "isbn": "ISBN-002",
            "selling_price": 90000.0,
            "status": "active",
        },
    ]

    assert repository.get_orders_for_export_called_with == (
        date(2026, 1, 1),
        date(2026, 1, 31),
    )
    assert repository.get_order_items_for_export_called_with == [1]
    assert repository.get_customers_for_export_called_with == [10]
    assert repository.get_books_for_export_called_with == [501, 502]


def test_prepare_export_data_uses_sold_unit_price_from_order_items():
    repository = FakeExportRepository(
        orders=[
            {
                "id": 1,
                "customer_id": 10,
                "order_date": date(2026, 1, 1),
                "total_amount": 178000,
                "note": "",
            }
        ],
        order_items=[
            {
                "id": 100,
                "order_id": 1,
                "book_id": 501,
                "quantity": 2,
                "unit_price": 89000,
                "line_total": 178000,
            }
        ],
        customers=[
            {
                "id": 10,
                "full_name": "Nguyễn Văn A",
                "phone": "0900000001",
                "email": "",
                "address": "",
            }
        ],
        books=[
            {
                "id": 501,
                "title": "Clean Code",
                "author": "Robert C. Martin",
                "isbn": "ISBN-001",
                "selling_price": 120000,
                "status": "active",
            }
        ],
    )

    result = prepare_export_data(repository=repository)

    assert result["order_items"][0]["unit_price"] == 89000.0
    assert result["books"][0]["selling_price"] == 120000.0


def test_prepare_export_data_deduplicates_customer_ids_and_book_ids():
    repository = FakeExportRepository(
        orders=[
            {
                "id": 1,
                "customer_id": 10,
                "order_date": date(2026, 1, 1),
                "total_amount": 178000,
            },
            {
                "id": 2,
                "customer_id": 10,
                "order_date": date(2026, 1, 2),
                "total_amount": 90000,
            },
            {
                "id": 3,
                "customer_id": 11,
                "order_date": date(2026, 1, 3),
                "total_amount": 90000,
            },
        ],
        order_items=[
            {
                "id": 100,
                "order_id": 1,
                "book_id": 501,
                "quantity": 2,
                "unit_price": 89000,
                "line_total": 178000,
            },
            {
                "id": 101,
                "order_id": 2,
                "book_id": 501,
                "quantity": 1,
                "unit_price": 90000,
                "line_total": 90000,
            },
            {
                "id": 102,
                "order_id": 3,
                "book_id": 502,
                "quantity": 1,
                "unit_price": 90000,
                "line_total": 90000,
            },
        ],
        customers=[
            {
                "id": 10,
                "full_name": "Nguyễn Văn A",
                "phone": "0900000001",
            },
            {
                "id": 11,
                "full_name": "Trần Thị B",
                "phone": "0900000002",
            },
        ],
        books=[
            {
                "id": 501,
                "title": "Clean Code",
                "selling_price": 120000,
            },
            {
                "id": 502,
                "title": "Python Crash Course",
                "selling_price": 90000,
            },
        ],
    )

    prepare_export_data(repository=repository)

    assert repository.get_order_items_for_export_called_with == [1, 2, 3]
    assert repository.get_customers_for_export_called_with == [10, 11]
    assert repository.get_books_for_export_called_with == [501, 502]


def test_prepare_export_data_rejects_when_order_items_missing():
    repository = FakeExportRepository(
        orders=[
            {
                "id": 1,
                "customer_id": 10,
                "order_date": date(2026, 1, 1),
                "total_amount": 178000,
            }
        ],
        order_items=[],
        customers=[],
        books=[],
    )

    with pytest.raises(ValidationError) as exc_info:
        prepare_export_data(repository=repository)

    assert "Không có dữ liệu dòng chi tiết đơn hàng" in str(exc_info.value)
    assert repository.get_order_items_for_export_called_with == [1]
    assert repository.get_customers_for_export_called_with is None
    assert repository.get_books_for_export_called_with is None