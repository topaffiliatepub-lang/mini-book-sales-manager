from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from sqlalchemy.orm import Session

from app.infrastructure.database import SessionLocal
from app.infrastructure.models import Customer
from app.infrastructure.repositories.customer_repository import CustomerRepository
from app.shared.exceptions import NotFoundError
from app.shared.validators import (
    validate_email_optional,
    validate_required_text,
)


@contextmanager
def _session_scope(session: Session | None = None) -> Iterator[Session]:
    """
    Provide a database session for service functions.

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


def validate_customer_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """
    Validate and normalize customer input data.

    Expected input:
    {
        "full_name": "Nguyễn Văn An",
        "phone": "0901234567",
        "email": "an@example.com",
        "address": "Quận 1, TP.HCM",
        "note": "Khách quen",
    }

    Returns normalized payload:
    {
        "full_name": "Nguyễn Văn An",
        "phone": "0901234567",
        "email": "an@example.com",
        "address": "Quận 1, TP.HCM",
        "note": "Khách quen",
    }
    """

    full_name = validate_required_text(payload.get("full_name"), "Họ tên khách hàng")
    phone = validate_required_text(payload.get("phone"), "Số điện thoại")

    email = validate_email_optional(payload.get("email"), "Email")

    raw_address = payload.get("address")
    address = (
        str(raw_address).strip()
        if raw_address is not None and str(raw_address).strip()
        else None
    )

    raw_note = payload.get("note")
    note = (
        str(raw_note).strip()
        if raw_note is not None and str(raw_note).strip()
        else None
    )

    return {
        "full_name": full_name,
        "phone": phone,
        "email": email,
        "address": address,
        "note": note,
    }


def create_customer(
    payload: dict[str, Any],
    *,
    session: Session | None = None,
) -> Customer:
    """
    Create a new customer after validating input payload.
    """

    clean_payload = validate_customer_payload(payload)

    with _session_scope(session) as db_session:
        repository = CustomerRepository(db_session)

        return repository.add(
            full_name=clean_payload["full_name"],
            phone=clean_payload["phone"],
            email=clean_payload["email"],
            address=clean_payload["address"],
            note=clean_payload["note"],
        )


def update_customer(
    customer_id: int,
    payload: dict[str, Any],
    *,
    session: Session | None = None,
) -> Customer:
    """
    Update an existing customer.

    Raises:
        NotFoundError: If the customer does not exist.
    """

    clean_payload = validate_customer_payload(payload)

    with _session_scope(session) as db_session:
        repository = CustomerRepository(db_session)
        customer = repository.get_by_id(customer_id)

        if customer is None:
            raise NotFoundError("Không tìm thấy khách hàng.")

        return repository.update(
            customer,
            full_name=clean_payload["full_name"],
            phone=clean_payload["phone"],
            email=clean_payload["email"],
            address=clean_payload["address"],
            note=clean_payload["note"],
        )


def list_customers(*, session: Session | None = None) -> list[Customer]:
    """
    Return all customers.
    """

    with _session_scope(session) as db_session:
        repository = CustomerRepository(db_session)
        return repository.list_all()