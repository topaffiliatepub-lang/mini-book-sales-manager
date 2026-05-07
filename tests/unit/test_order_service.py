from __future__ import annotations

import inspect
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

import app.application.services.order_service as order_service
from app.shared.exceptions import ValidationError

try:
    from app.shared.exceptions import NotFoundError
except Exception:
    NotFoundError = Exception


@dataclass
class CustomerRow:
    id: int
    full_name: str
    phone: str
    email: str
    address: str
    note: str = ""


@dataclass
class BookRow:
    id: int
    title: str
    author: str
    category: str
    selling_price: Decimal
    status: str
    note: str = ""


class _DummySession:
    def __init__(self):
        self.committed = False
        self.rolled_back = False
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        self.closed = True


class FakeCustomerRepository:
    def __init__(self, customers: dict[int, CustomerRow] | None = None):
        self.customers = customers or {}
        self.get_by_id_calls: list[int] = []

    def get_by_id(self, customer_id: int):
        self.get_by_id_calls.append(customer_id)
        return self.customers.get(customer_id)

    find_by_id = get_by_id


class FakeBookRepository:
    def __init__(self, books: dict[int, BookRow] | None = None):
        self.books = books or {}
        self.get_by_id_calls: list[int] = []

    def get_by_id(self, book_id: int):
        self.get_by_id_calls.append(book_id)
        return self.books.get(book_id)

    find_by_id = get_by_id


class FakeOrderRepository:
    def __init__(self):
        self.save_calls: list[dict[str, Any]] = []
        self.header_calls: list[dict[str, Any]] = []
        self.item_calls: list[dict[str, Any]] = []

    def save_order_with_items(self, *args, **kwargs):
        if kwargs:
            payload = {
                "customer_id": kwargs.get("customer_id"),
                "order_date": kwargs.get("order_date"),
                "total_amount": kwargs.get("total_amount"),
                "note": kwargs.get("note"),
                "items": kwargs.get("items") or kwargs.get("order_items") or [],
            }
        else:
            customer_id, order_date, total_amount, note, items = args[:5]
            payload = {
                "customer_id": customer_id,
                "order_date": order_date,
                "total_amount": total_amount,
                "note": note,
                "items": items,
            }

        self.save_calls.append(payload)

        return {
            "id": len(self.save_calls),
            **payload,
        }

    create_order = save_order_with_items

    def add_order_header(self, *args, **kwargs):
        if kwargs:
            payload = {
                "customer_id": kwargs.get("customer_id"),
                "order_date": kwargs.get("order_date"),
                "total_amount": kwargs.get("total_amount"),
                "note": kwargs.get("note"),
            }
        else:
            customer_id, order_date, total_amount, note = args[:4]
            payload = {
                "customer_id": customer_id,
                "order_date": order_date,
                "total_amount": total_amount,
                "note": note,
            }

        self.header_calls.append(payload)
        return len(self.header_calls)

    def add_order_items(self, order_id, items):
        self.item_calls.append(
            {
                "order_id": order_id,
                "items": items,
            }
        )
        return items


def _get_value(record: Any, keys: tuple[str, ...], default: Any = None) -> Any:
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


def _to_decimal(value: Any) -> Decimal:
    if isinstance(value, Decimal):
        return value

    return Decimal(str(value))


def _patch_order_service_dependencies(
    monkeypatch,
    *,
    fake_customer_repository: FakeCustomerRepository,
    fake_book_repository: FakeBookRepository,
    fake_order_repository: FakeOrderRepository,
):
    if hasattr(order_service, "CustomerRepository"):
        monkeypatch.setattr(
            order_service,
            "CustomerRepository",
            lambda session=None: fake_customer_repository,
        )

    if hasattr(order_service, "BookRepository"):
        monkeypatch.setattr(
            order_service,
            "BookRepository",
            lambda session=None: fake_book_repository,
        )

    if hasattr(order_service, "OrderRepository"):
        monkeypatch.setattr(
            order_service,
            "OrderRepository",
            lambda session=None: fake_order_repository,
        )

    if hasattr(order_service, "SessionLocal"):
        monkeypatch.setattr(
            order_service,
            "SessionLocal",
            lambda: _DummySession(),
        )


def _call_validate_order_payload(payload):
    signature = inspect.signature(order_service.validate_order_payload)
    parameters = signature.parameters

    if "payload" in parameters:
        return order_service.validate_order_payload(payload=payload)

    return order_service.validate_order_payload(payload)

def _build_validated_payload_for_calculation(
    items,
    *,
    fake_customer_repository: FakeCustomerRepository,
    fake_book_repository: FakeBookRepository,
) -> dict[str, Any]:
    books_by_id: dict[int, Any] = {}

    for item in items:
        book_id = item["book_id"]
        book = fake_book_repository.get_by_id(book_id)

        if book is not None:
            books_by_id[book_id] = book

    customer = fake_customer_repository.get_by_id(1)

    return {
        "customer_id": 1,
        "order_date": date(2026, 5, 6),
        "note": "Đóng gói cẩn thận",
        "customer": customer,
        "items": items,
        "order_items": items,
        "validated_items": items,
        "books_by_id": books_by_id,
    }

def _normalize_calculated_items_result(result: Any) -> list[dict[str, Any]]:
    if isinstance(result, list):
        return result

    if isinstance(result, dict):
        if "items" in result:
            return result["items"]
        if "order_items" in result:
            return result["order_items"]
        if "calculated_items" in result:
            return result["calculated_items"]

    raise TypeError(f"Không đọc được kết quả calculate_order_items(): {type(result)}")


def _call_calculate_order_items(
    monkeypatch,
    items,
    *,
    fake_customer_repository: FakeCustomerRepository,
    fake_book_repository: FakeBookRepository,
    fake_order_repository: FakeOrderRepository,
):
    _patch_order_service_dependencies(
        monkeypatch,
        fake_customer_repository=fake_customer_repository,
        fake_book_repository=fake_book_repository,
        fake_order_repository=fake_order_repository,
    )

    validated_payload = _build_validated_payload_for_calculation(
        items,
        fake_customer_repository=fake_customer_repository,
        fake_book_repository=fake_book_repository,
    )

    signature = inspect.signature(order_service.calculate_order_items)
    parameters = signature.parameters

    if "validated_payload" in parameters:
        result = order_service.calculate_order_items(
            validated_payload=validated_payload
        )
        return _normalize_calculated_items_result(result)

    if "payload" in parameters:
        result = order_service.calculate_order_items(
            payload=validated_payload
        )
        return _normalize_calculated_items_result(result)

    result = order_service.calculate_order_items(validated_payload)
    return _normalize_calculated_items_result(result)


def _call_calculate_total_amount(items):
    signature = inspect.signature(order_service.calculate_total_amount)
    parameters = signature.parameters

    if "items" in parameters:
        return order_service.calculate_total_amount(items=items)

    if "order_items" in parameters:
        return order_service.calculate_total_amount(order_items=items)

    return order_service.calculate_total_amount(items)


def _call_create_order(
    monkeypatch,
    payload,
    *,
    fake_customer_repository: FakeCustomerRepository,
    fake_book_repository: FakeBookRepository,
    fake_order_repository: FakeOrderRepository,
):
    _patch_order_service_dependencies(
        monkeypatch,
        fake_customer_repository=fake_customer_repository,
        fake_book_repository=fake_book_repository,
        fake_order_repository=fake_order_repository,
    )

    signature = inspect.signature(order_service.create_order)
    parameters = signature.parameters
    kwargs = {}

    if "payload" in parameters:
        kwargs["payload"] = payload

    if "customer_repository" in parameters:
        kwargs["customer_repository"] = fake_customer_repository

    if "book_repository" in parameters:
        kwargs["book_repository"] = fake_book_repository

    if "order_repository" in parameters:
        kwargs["order_repository"] = fake_order_repository

    if kwargs:
        return order_service.create_order(**kwargs)

    return order_service.create_order(payload)


def _extract_saved_order_payload(fake_order_repository: FakeOrderRepository) -> dict[str, Any]:
    if fake_order_repository.save_calls:
        return fake_order_repository.save_calls[0]

    if fake_order_repository.header_calls or fake_order_repository.item_calls:
        header = fake_order_repository.header_calls[0] if fake_order_repository.header_calls else {}
        items = fake_order_repository.item_calls[0]["items"] if fake_order_repository.item_calls else []
        return {
            "customer_id": header.get("customer_id"),
            "order_date": header.get("order_date"),
            "total_amount": header.get("total_amount"),
            "note": header.get("note"),
            "items": items,
        }

    return {}


def _sample_customers() -> dict[int, CustomerRow]:
    return {
        1: CustomerRow(
            id=1,
            full_name="Nguyễn Văn A",
            phone="0901234567",
            email="a@example.com",
            address="Hà Nội",
            note="",
        )
    }


def _sample_books() -> dict[int, BookRow]:
    return {
        1: BookRow(
            id=1,
            title="Nhà Giả Kim",
            author="Paulo Coelho",
            category="Tiểu thuyết",
            selling_price=Decimal("79000"),
            status="active",
            note="",
        ),
        2: BookRow(
            id=2,
            title="Clean Code",
            author="Robert C. Martin",
            category="Programming",
            selling_price=Decimal("189000"),
            status="active",
            note="",
        ),
        3: BookRow(
            id=3,
            title="Inactive Book",
            author="Author X",
            category="Other",
            selling_price=Decimal("50000"),
            status="inactive",
            note="",
        ),
    }


def _sample_order_payload() -> dict[str, Any]:
    return {
        "customer_id": 1,
        "order_date": date(2026, 5, 6),
        "note": "Đóng gói cẩn thận",
        "items": [
            {"book_id": 1, "quantity": 1},
            {"book_id": 2, "quantity": 2},
        ],
    }


def test_validate_order_payload_accepts_valid_payload():
    payload = _sample_order_payload()

    result = _call_validate_order_payload(payload)

    assert _get_value(result, ("customer_id",), default=None) == 1
    assert _get_value(result, ("note",), default="") == "Đóng gói cẩn thận"

    normalized_items = _get_value(result, ("items", "order_items"), default=[])
    assert len(normalized_items) == 2


def test_validate_order_payload_rejects_zero_quantity():
    payload = _sample_order_payload()
    payload["items"] = [
        {"book_id": 1, "quantity": 0},
        {"book_id": 2, "quantity": 1},
    ]

    with pytest.raises(ValidationError) as exc_info:
        _call_validate_order_payload(payload)

    message = str(exc_info.value).lower()
    assert "số lượng" in message or "quantity" in message


def test_calculate_order_items_returns_line_totals_and_snapshot_unit_price(monkeypatch):
    fake_customer_repository = FakeCustomerRepository(_sample_customers())
    fake_book_repository = FakeBookRepository(_sample_books())
    fake_order_repository = FakeOrderRepository()

    items = [
        {"book_id": 1, "quantity": 1},
        {"book_id": 2, "quantity": 2},
    ]

    result = _call_calculate_order_items(
        monkeypatch,
        items,
        fake_customer_repository=fake_customer_repository,
        fake_book_repository=fake_book_repository,
        fake_order_repository=fake_order_repository,
    )

    assert len(result) == 2

    first_item = result[0]
    second_item = result[1]

    assert _get_value(first_item, ("book_id",), default=None) == 1
    assert _to_decimal(_get_value(first_item, ("unit_price",), default=0)) == Decimal("79000")
    assert _to_decimal(_get_value(first_item, ("line_total",), default=0)) == Decimal("79000")

    assert _get_value(second_item, ("book_id",), default=None) == 2
    assert _to_decimal(_get_value(second_item, ("unit_price",), default=0)) == Decimal("189000")
    assert _to_decimal(_get_value(second_item, ("line_total",), default=0)) == Decimal("378000")


def test_calculate_total_amount_sums_two_lines_correctly():
    calculated_items = [
        {
            "book_id": 1,
            "quantity": 1,
            "unit_price": Decimal("79000"),
            "line_total": Decimal("79000"),
        },
        {
            "book_id": 2,
            "quantity": 2,
            "unit_price": Decimal("189000"),
            "line_total": Decimal("378000"),
        },
    ]

    total_amount = _call_calculate_total_amount(calculated_items)

    assert _to_decimal(total_amount) == Decimal("457000")


def test_create_order_rejects_zero_quantity_before_save(monkeypatch):
    fake_customer_repository = FakeCustomerRepository(_sample_customers())
    fake_book_repository = FakeBookRepository(_sample_books())
    fake_order_repository = FakeOrderRepository()

    payload = _sample_order_payload()
    payload["items"] = [
        {"book_id": 1, "quantity": 0},
    ]

    with pytest.raises(ValidationError):
        _call_create_order(
            monkeypatch,
            payload,
            fake_customer_repository=fake_customer_repository,
            fake_book_repository=fake_book_repository,
            fake_order_repository=fake_order_repository,
        )

    assert fake_order_repository.save_calls == []
    assert fake_order_repository.header_calls == []
    assert fake_order_repository.item_calls == []


def test_create_order_rejects_inactive_book_before_save(monkeypatch):
    fake_customer_repository = FakeCustomerRepository(_sample_customers())
    fake_book_repository = FakeBookRepository(_sample_books())
    fake_order_repository = FakeOrderRepository()

    payload = _sample_order_payload()
    payload["items"] = [
        {"book_id": 3, "quantity": 1},
    ]

    with pytest.raises((ValidationError, NotFoundError if NotFoundError is not Exception else Exception)) as exc_info:
        _call_create_order(
            monkeypatch,
            payload,
            fake_customer_repository=fake_customer_repository,
            fake_book_repository=fake_book_repository,
            fake_order_repository=fake_order_repository,
        )

    message = str(exc_info.value).lower()
    assert "inactive" in message or "ngừng" in message or "không còn bán" in message

    assert fake_order_repository.save_calls == []
    assert fake_order_repository.header_calls == []
    assert fake_order_repository.item_calls == []


def test_create_order_saves_unit_price_at_time_of_sale_and_total_amount(monkeypatch):
    fake_customer_repository = FakeCustomerRepository(_sample_customers())
    fake_book_repository = FakeBookRepository(_sample_books())
    fake_order_repository = FakeOrderRepository()

    payload = _sample_order_payload()

    result = _call_create_order(
        monkeypatch,
        payload,
        fake_customer_repository=fake_customer_repository,
        fake_book_repository=fake_book_repository,
        fake_order_repository=fake_order_repository,
    )

    saved_payload = _extract_saved_order_payload(fake_order_repository)
    saved_items = saved_payload.get("items", [])

    assert saved_payload.get("customer_id") == 1
    assert _to_decimal(saved_payload.get("total_amount")) == Decimal("457000")
    assert len(saved_items) == 2

    first_item = saved_items[0]
    second_item = saved_items[1]

    assert _get_value(first_item, ("book_id",), default=None) == 1
    assert _to_decimal(_get_value(first_item, ("unit_price",), default=0)) == Decimal("79000")
    assert _to_decimal(_get_value(first_item, ("line_total",), default=0)) == Decimal("79000")

    assert _get_value(second_item, ("book_id",), default=None) == 2
    assert _to_decimal(_get_value(second_item, ("unit_price",), default=0)) == Decimal("189000")
    assert _to_decimal(_get_value(second_item, ("line_total",), default=0)) == Decimal("378000")

    fake_book_repository.books[1].selling_price = Decimal("99000")
    assert _to_decimal(_get_value(first_item, ("unit_price",), default=0)) == Decimal("79000")

    assert result is not None