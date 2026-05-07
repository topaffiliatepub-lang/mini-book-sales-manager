from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.infrastructure.database import SessionLocal
from app.infrastructure.models import Book, Customer, Order
from app.infrastructure.repositories.book_repository import BookRepository
from app.infrastructure.repositories.customer_repository import CustomerRepository
from app.infrastructure.repositories.order_repository import OrderRepository
from app.shared.constants import BOOK_STATUS_ACTIVE
from app.shared.exceptions import NotFoundError, ValidationError
from app.shared.validators import validate_positive_integer


@contextmanager
def _session_scope(session: Session | None = None) -> Iterator[Session]:
    """
    Provide a database session for order service functions.

    If a session is passed in:
    - Use that session.
    - Do not commit/rollback/close automatically.

    If no session is passed in:
    - Create a new session.
    - Commit on success.
    - Rollback on error.
    - Close at the end.
    """

    if session is not None:
        yield session
        return

    local_session = SessionLocal()

    try:
        yield local_session
        local_session.commit()
    except Exception:
        local_session.rollback()
        raise
    finally:
        local_session.close()


def _normalize_order_date(value: object | None) -> datetime:
    """
    Normalize order_date input into a datetime object.

    Accepted values:
    - None or empty string: use current datetime
    - datetime object
    - date object
    - ISO date string: "2026-01-03"
    - ISO datetime string: "2026-01-03T14:30:00"
    """

    if value is None:
        return datetime.now()

    if isinstance(value, datetime):
        return value

    if isinstance(value, date):
        return datetime.combine(value, time.min)

    if isinstance(value, str):
        cleaned_value = value.strip()

        if not cleaned_value:
            return datetime.now()

        try:
            return datetime.fromisoformat(cleaned_value)
        except ValueError:
            try:
                parsed_date = date.fromisoformat(cleaned_value)
                return datetime.combine(parsed_date, time.min)
            except ValueError:
                raise ValidationError("Ngày đơn hàng không hợp lệ.")

    raise ValidationError("Ngày đơn hàng không hợp lệ.")


def _normalize_filter_datetime(
    value: object | None,
    *,
    field_name: str,
    end_of_day: bool = False,
) -> datetime | None:
    """
    Normalize optional date filter input.

    Accepted values:
    - None or empty string: return None
    - datetime object
    - date object
    - ISO date string: "2026-01-03"
    - ISO datetime string: "2026-01-03T14:30:00"

    For date-only values:
    - date_from uses 00:00:00
    - date_to uses 23:59:59.999999
    """

    if value is None:
        return None

    target_time = time.max if end_of_day else time.min

    if isinstance(value, datetime):
        return value

    if isinstance(value, date):
        return datetime.combine(value, target_time)

    if isinstance(value, str):
        cleaned_value = value.strip()

        if not cleaned_value:
            return None

        try:
            if len(cleaned_value) == 10:
                parsed_date = date.fromisoformat(cleaned_value)
                return datetime.combine(parsed_date, target_time)

            return datetime.fromisoformat(cleaned_value)

        except ValueError:
            raise ValidationError(f"{field_name} không hợp lệ.")

    raise ValidationError(f"{field_name} không hợp lệ.")


def _normalize_optional_note(value: object | None) -> str | None:
    """
    Normalize optional note field.

    Empty note is converted to None.
    """

    if value is None:
        return None

    cleaned_value = str(value).strip()

    if not cleaned_value:
        return None

    return cleaned_value


def _normalize_optional_keyword(value: object | None) -> str | None:
    """
    Normalize optional search keyword.

    Empty keyword is converted to None.
    """

    if value is None:
        return None

    cleaned_value = str(value).strip()

    if not cleaned_value:
        return None

    return cleaned_value


def validate_order_items(items: object) -> list[dict[str, int]]:
    """
    Validate and normalize order item input.
    """

    if not isinstance(items, list):
        raise ValidationError("Danh sách sách trong đơn hàng không hợp lệ.")

    if not items:
        raise ValidationError("Đơn hàng phải có ít nhất một dòng sách.")

    normalized_items: list[dict[str, int]] = []

    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValidationError(f"Dòng sách {index} không hợp lệ.")

        book_id = validate_positive_integer(
            item.get("book_id"),
            f"Sách ở dòng {index}",
        )

        quantity = validate_positive_integer(
            item.get("quantity"),
            f"Số lượng ở dòng {index}",
        )

        normalized_items.append(
            {
                "book_id": book_id,
                "quantity": quantity,
            }
        )

    return normalized_items


def validate_order_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """
    Validate and normalize order input data.
    """

    if not isinstance(payload, dict):
        raise ValidationError("Dữ liệu đơn hàng không hợp lệ.")

    customer_id = validate_positive_integer(
        payload.get("customer_id"),
        "Khách hàng",
    )

    order_date = _normalize_order_date(payload.get("order_date"))
    note = _normalize_optional_note(payload.get("note"))
    items = validate_order_items(payload.get("items"))

    return {
        "customer_id": customer_id,
        "order_date": order_date,
        "note": note,
        "items": items,
    }


def ensure_customer_exists(
    customer_id: int,
    *,
    session: Session,
) -> Customer:
    """
    Return customer if it exists.
    """

    customer_repository = CustomerRepository(session)
    customer = customer_repository.get_by_id(customer_id)

    if customer is None:
        raise NotFoundError("Không tìm thấy khách hàng.")

    return customer


def ensure_book_exists_and_active(
    book_id: int,
    *,
    line_number: int,
    session: Session,
) -> Book:
    """
    Return book if it exists and is active.
    """

    book_repository = BookRepository(session)
    book = book_repository.get_by_id(book_id)

    if book is None:
        raise NotFoundError(f"Không tìm thấy sách ở dòng {line_number}.")

    if book.status != BOOK_STATUS_ACTIVE:
        raise ValidationError(f"Sách ở dòng {line_number} đã ngừng bán.")

    return book


def validate_order_references(
    clean_payload: dict[str, Any],
    *,
    session: Session | None = None,
) -> dict[str, Any]:
    """
    Validate that customer and books referenced by an order exist.
    """

    with _session_scope(session) as db_session:
        customer = ensure_customer_exists(
            clean_payload["customer_id"],
            session=db_session,
        )

        books_by_id: dict[int, Book] = {}

        for index, item in enumerate(clean_payload["items"], start=1):
            book = ensure_book_exists_and_active(
                item["book_id"],
                line_number=index,
                session=db_session,
            )

            books_by_id[book.id] = book

        return {
            **clean_payload,
            "customer": customer,
            "books_by_id": books_by_id,
        }


def calculate_total_amount(
    calculated_items: list[dict[str, int | Decimal]],
) -> Decimal:
    """
    Calculate total amount from calculated order items.

    Expected item format:
    {
        "book_id": 1,
        "quantity": 2,
        "unit_price": Decimal("79000"),
        "line_total": Decimal("158000"),
    }
    """

    total_amount = Decimal("0")

    for item in calculated_items:
        total_amount += Decimal(str(item["line_total"]))

    return total_amount


def calculate_order_items(
    validated_payload: dict[str, Any],
) -> dict[str, Any]:
    """
    Calculate order item prices and order total amount.
    """

    books_by_id: dict[int, Book] = validated_payload["books_by_id"]

    calculated_items: list[dict[str, int | Decimal]] = []

    for item in validated_payload["items"]:
        book_id = int(item["book_id"])
        quantity = int(item["quantity"])

        book = books_by_id[book_id]

        unit_price = Decimal(str(book.selling_price))
        line_total = unit_price * quantity

        calculated_items.append(
            {
                "book_id": book_id,
                "quantity": quantity,
                "unit_price": unit_price,
                "line_total": line_total,
            }
        )

    total_amount = calculate_total_amount(calculated_items)

    return {
        **validated_payload,
        "items": calculated_items,
        "total_amount": total_amount,
    }


def create_order(
    payload: dict[str, Any],
    *,
    session: Session | None = None,
) -> Order:
    """
    Create an order with multiple order items.
    """

    clean_payload = validate_order_payload(payload)

    with _session_scope(session) as db_session:
        referenced_payload = validate_order_references(
            clean_payload,
            session=db_session,
        )

        calculated_payload = calculate_order_items(referenced_payload)

        order_repository = OrderRepository(db_session)

        return order_repository.save_order_with_items(
            customer_id=calculated_payload["customer_id"],
            order_date=calculated_payload["order_date"],
            total_amount=calculated_payload["total_amount"],
            note=calculated_payload["note"],
            items=calculated_payload["items"],
        )


def list_orders(
    *,
    date_from: object | None = None,
    date_to: object | None = None,
    keyword: object | None = None,
    session: Session | None = None,
) -> list[dict[str, Any]]:
    """
    Return order summaries for the order list screen.
    """

    normalized_date_from = _normalize_filter_datetime(
        date_from,
        field_name="Ngày bắt đầu",
        end_of_day=False,
    )

    normalized_date_to = _normalize_filter_datetime(
        date_to,
        field_name="Ngày kết thúc",
        end_of_day=True,
    )

    normalized_keyword = _normalize_optional_keyword(keyword)

    with _session_scope(session) as db_session:
        order_repository = OrderRepository(db_session)

        return order_repository.list_orders(
            date_from=normalized_date_from,
            date_to=normalized_date_to,
            keyword=normalized_keyword,
        )


def get_order_detail(
    order_id: object,
    *,
    session: Session | None = None,
) -> dict[str, Any]:
    """
    Return full detail of one order.
    """

    clean_order_id = validate_positive_integer(order_id, "Đơn hàng")

    with _session_scope(session) as db_session:
        order_repository = OrderRepository(db_session)
        detail = order_repository.get_order_detail(clean_order_id)

        if detail is None:
            raise NotFoundError("Không tìm thấy đơn hàng.")

        return detail