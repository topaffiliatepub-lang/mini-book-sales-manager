from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from app.infrastructure.database import SessionLocal
from app.infrastructure.repositories.export_repository import ExportRepository
from app.shared.exceptions import ValidationError


ExportRequest = dict[str, Any]
ExportData = dict[str, Any]


def _has_records(records: Any) -> bool:
    """
    Check whether a repository result contains at least one record.
    """
    if records is None:
        return False

    try:
        return len(records) > 0
    except TypeError:
        return bool(records)


def _get_value(record: Any, keys: tuple[str, ...], default: Any = None) -> Any:
    """
    Read value from dict, SQLAlchemy Row/RowMapping, or normal object.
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


def _to_float(value: Any) -> float:
    if value is None or value == "":
        return 0.0

    if isinstance(value, Decimal):
        return float(value)

    return float(value)


def _to_int(value: Any) -> int:
    if value is None or value == "":
        return 0

    return int(value)


def _to_text(value: Any) -> str:
    if value is None:
        return ""

    return str(value).strip()


def _to_excel_date(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.date()

    return value


def _to_request_date(value: Any) -> date | None:
    """
    Normalize export request date input.

    Supported:
    - None
    - empty string
    - datetime.date
    - datetime.datetime
    - string: YYYY-MM-DD
    - string: DD/MM/YYYY
    - string: DD-MM-YYYY
    """
    if value is None or value == "":
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        value = value.strip()

        for date_format in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
            try:
                return datetime.strptime(value, date_format).date()
            except ValueError:
                continue

    raise ValidationError(
        "Ngày không đúng định dạng ngày. "
        "Vui lòng dùng YYYY-MM-DD, DD/MM/YYYY hoặc DD-MM-YYYY."
    )


def validate_export_date_range(
    date_from: Any = None,
    date_to: Any = None,
) -> tuple[date | None, date | None]:
    """
    Validate and normalize date range for Excel export request.
    """
    normalized_date_from = _to_request_date(date_from)
    normalized_date_to = _to_request_date(date_to)

    if (
        normalized_date_from is not None
        and normalized_date_to is not None
        and normalized_date_from > normalized_date_to
    ):
        raise ValidationError("Ngày bắt đầu không được lớn hơn ngày kết thúc.")

    return normalized_date_from, normalized_date_to


def _to_record_date(value: Any) -> date | None:
    """
    Normalize order_date from repository records for in-service filtering.
    """
    if value is None or value == "":
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        value = value.strip()

        for date_format in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
            try:
                return datetime.strptime(value, date_format).date()
            except ValueError:
                continue

    return None


def _filter_orders_by_date_range(
    orders: Any,
    *,
    date_from: date | None,
    date_to: date | None,
) -> list[Any]:
    """
    Filter orders in service when repository does not support date filtering.
    """
    filtered_orders: list[Any] = []

    for order in orders or []:
        order_date = _to_record_date(
            _get_value(order, ("order_date", "date"), default=None)
        )

        if date_from is not None:
            if order_date is None or order_date < date_from:
                continue

        if date_to is not None:
            if order_date is None or order_date > date_to:
                continue

        filtered_orders.append(order)

    return filtered_orders


def _get_orders_for_export_compatible(
    repository: ExportRepository,
    *,
    date_from: date | None,
    date_to: date | None,
) -> list[Any]:
    """
    Call repository.get_orders_for_export() in a backward-compatible way.

    Supported repository styles:
    1. get_orders_for_export(date_from, date_to)
    2. get_orders_for_export(date_from=<...>, date_to=<...>)
    3. get_orders_for_export() and filter in service
    """
    method = repository.get_orders_for_export

    try:
        return list(
            method(
                date_from=date_from,
                date_to=date_to,
            )
            or []
        )
    except TypeError as exc:
        if "unexpected keyword" not in str(exc):
            pass
        else:
            try:
                all_orders = list(method() or [])
                return _filter_orders_by_date_range(
                    all_orders,
                    date_from=date_from,
                    date_to=date_to,
                )
            except TypeError:
                raise

    try:
        return list(method(date_from, date_to) or [])
    except TypeError:
        all_orders = list(method() or [])
        return _filter_orders_by_date_range(
            all_orders,
            date_from=date_from,
            date_to=date_to,
        )


def _unique_values(values: list[Any]) -> list[Any]:
    """
    Return unique non-empty values while preserving first-seen order.
    """
    unique_items: list[Any] = []
    seen: set[Any] = set()

    for value in values:
        if value is None or value == "":
            continue

        if value in seen:
            continue

        seen.add(value)
        unique_items.append(value)

    return unique_items


def validate_export_data_available(orders: Any) -> None:
    """
    Validate that export has at least one order.
    """
    if not _has_records(orders):
        raise ValidationError(
            "Không có đơn hàng nào phù hợp để xuất Excel. "
            "Vui lòng đổi khoảng ngày hoặc tạo đơn hàng trước khi xuất."
        )


def _validate_related_data_available(records: Any, data_name: str) -> None:
    """
    Validate that related data needed for Excel export exists.
    """
    if not _has_records(records):
        raise ValidationError(f"Không có dữ liệu {data_name} để xuất Excel.")


def _validate_export_request_with_repository(
    *,
    date_from: Any = None,
    date_to: Any = None,
    repository: ExportRepository,
) -> ExportRequest:
    """
    Internal validator that uses an already-created repository instance.
    """
    normalized_date_from, normalized_date_to = validate_export_date_range(
        date_from,
        date_to,
    )

    orders = _get_orders_for_export_compatible(
        repository,
        date_from=normalized_date_from,
        date_to=normalized_date_to,
    )

    validate_export_data_available(orders)

    return {
        "date_from": normalized_date_from,
        "date_to": normalized_date_to,
        "orders": orders,
    }


def validate_export_request(
    date_from: Any = None,
    date_to: Any = None,
    *,
    repository: ExportRepository | None = None,
) -> ExportRequest:
    """
    Validate an Excel export request.

    If repository is injected, use it directly for tests.
    If not, open a SQLAlchemy session and create ExportRepository(session).
    """
    if repository is not None:
        return _validate_export_request_with_repository(
            date_from=date_from,
            date_to=date_to,
            repository=repository,
        )

    with SessionLocal() as session:
        export_repository = ExportRepository(session)

        return _validate_export_request_with_repository(
            date_from=date_from,
            date_to=date_to,
            repository=export_repository,
        )


def _normalize_orders(raw_orders: Any) -> list[dict[str, Any]]:
    normalized_orders: list[dict[str, Any]] = []

    for row in raw_orders or []:
        normalized_orders.append(
            {
                "order_id": _get_value(row, ("order_id", "id"), default=None),
                "customer_id": _get_value(row, ("customer_id",), default=None),
                "order_date": _to_excel_date(
                    _get_value(row, ("order_date", "date"), default=None)
                ),
                "total_amount": _to_float(
                    _get_value(row, ("total_amount", "revenue", "amount"), default=0)
                ),
                "note": _to_text(_get_value(row, ("note", "notes"), default="")),
            }
        )

    return normalized_orders


def _normalize_order_items(raw_order_items: Any) -> list[dict[str, Any]]:
    normalized_items: list[dict[str, Any]] = []

    for row in raw_order_items or []:
        normalized_items.append(
            {
                "order_item_id": _get_value(row, ("order_item_id", "id"), default=None),
                "order_id": _get_value(row, ("order_id",), default=None),
                "book_id": _get_value(row, ("book_id",), default=None),
                "quantity": _to_int(_get_value(row, ("quantity",), default=0)),
                "unit_price": _to_float(_get_value(row, ("unit_price",), default=0)),
                "line_total": _to_float(_get_value(row, ("line_total",), default=0)),
            }
        )

    return normalized_items


def _normalize_customers(raw_customers: Any) -> list[dict[str, Any]]:
    normalized_customers: list[dict[str, Any]] = []

    for row in raw_customers or []:
        normalized_customers.append(
            {
                "customer_id": _get_value(row, ("customer_id", "id"), default=None),
                "full_name": _to_text(
                    _get_value(row, ("full_name", "name", "customer_name"), default="")
                ),
                "phone": _to_text(
                    _get_value(row, ("phone", "phone_number"), default="")
                ),
                "email": _to_text(_get_value(row, ("email",), default="")),
                "address": _to_text(_get_value(row, ("address",), default="")),
            }
        )

    return normalized_customers


def _normalize_books(raw_books: Any) -> list[dict[str, Any]]:
    normalized_books: list[dict[str, Any]] = []

    for row in raw_books or []:
        normalized_books.append(
            {
                "book_id": _get_value(row, ("book_id", "id"), default=None),
                "title": _to_text(_get_value(row, ("title", "book_title"), default="")),
                "author": _to_text(_get_value(row, ("author",), default="")),
                "isbn": _to_text(_get_value(row, ("isbn",), default="")),
                "selling_price": _to_float(
                    _get_value(row, ("selling_price", "price"), default=0)
                ),
                "status": _to_text(_get_value(row, ("status",), default="")),
            }
        )

    return normalized_books


def _prepare_export_data_with_repository(
    *,
    date_from: Any = None,
    date_to: Any = None,
    repository: ExportRepository,
) -> ExportData:
    export_request = _validate_export_request_with_repository(
        date_from=date_from,
        date_to=date_to,
        repository=repository,
    )

    normalized_date_from = export_request["date_from"]
    normalized_date_to = export_request["date_to"]
    raw_orders = export_request["orders"]

    orders = _normalize_orders(raw_orders)

    order_ids = _unique_values([order["order_id"] for order in orders])
    customer_ids = _unique_values([order["customer_id"] for order in orders])

    raw_order_items = repository.get_order_items_for_export(order_ids)
    _validate_related_data_available(raw_order_items, "dòng chi tiết đơn hàng")

    order_items = _normalize_order_items(raw_order_items)
    book_ids = _unique_values([item["book_id"] for item in order_items])

    raw_customers = repository.get_customers_for_export(customer_ids)
    _validate_related_data_available(raw_customers, "khách hàng liên quan")

    raw_books = repository.get_books_for_export(book_ids)
    _validate_related_data_available(raw_books, "sách liên quan")

    customers = _normalize_customers(raw_customers)
    books = _normalize_books(raw_books)

    return {
        "date_from": normalized_date_from,
        "date_to": normalized_date_to,
        "orders": orders,
        "order_items": order_items,
        "customers": customers,
        "books": books,
    }


def prepare_export_data(
    date_from: Any = None,
    date_to: Any = None,
    *,
    repository: ExportRepository | None = None,
) -> ExportData:
    """
    Prepare clean export data for 4 Excel sheets:
    - orders
    - order_items
    - customers
    - books
    """
    if repository is not None:
        return _prepare_export_data_with_repository(
            date_from=date_from,
            date_to=date_to,
            repository=repository,
        )

    with SessionLocal() as session:
        export_repository = ExportRepository(session)

        return _prepare_export_data_with_repository(
            date_from=date_from,
            date_to=date_to,
            repository=export_repository,
        )