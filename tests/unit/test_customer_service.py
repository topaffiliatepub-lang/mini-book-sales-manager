from __future__ import annotations

import inspect

import pytest

import app.application.services.customer_service as customer_service
from app.shared.exceptions import ValidationError

try:
    from app.shared.exceptions import NotFoundError
except Exception:
    NotFoundError = Exception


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
    def __init__(self, existing_customer=None):
        self.existing_customer = existing_customer
        self.create_calls = []
        self.update_calls = []
        self.get_by_id_calls = []

    def create(self, payload=None, **kwargs):
        normalized_payload = payload if payload is not None else kwargs
        self.create_calls.append(normalized_payload)
        return {
            "id": 1,
            **normalized_payload,
        }

    add = create

    def get_by_id(self, customer_id):
        self.get_by_id_calls.append(customer_id)
        return self.existing_customer

    find_by_id = get_by_id

    def update(self, customer_id=None, payload=None, **kwargs):
        normalized_payload = payload if payload is not None else kwargs
        self.update_calls.append(
            {
                "customer_id": customer_id,
                "payload": normalized_payload,
            }
        )

        if self.existing_customer is None:
            return None

        updated = dict(self.existing_customer)
        updated.update(normalized_payload)
        return updated


def _patch_customer_service_dependencies(monkeypatch, fake_repository):
    if hasattr(customer_service, "CustomerRepository"):
        monkeypatch.setattr(
            customer_service,
            "CustomerRepository",
            lambda session=None: fake_repository,
        )

    if hasattr(customer_service, "SessionLocal"):
        monkeypatch.setattr(
            customer_service,
            "SessionLocal",
            lambda: _DummySession(),
        )


def _call_create_customer(monkeypatch, payload, fake_repository):
    _patch_customer_service_dependencies(monkeypatch, fake_repository)

    signature = inspect.signature(customer_service.create_customer)
    parameters = signature.parameters

    kwargs = {}

    if "payload" in parameters:
        kwargs["payload"] = payload

    if "repository" in parameters:
        kwargs["repository"] = fake_repository

    if "customer_repository" in parameters:
        kwargs["customer_repository"] = fake_repository

    if kwargs:
        return customer_service.create_customer(**kwargs)

    return customer_service.create_customer(payload)


def _call_update_customer(monkeypatch, customer_id, payload, fake_repository):
    _patch_customer_service_dependencies(monkeypatch, fake_repository)

    signature = inspect.signature(customer_service.update_customer)
    parameters = signature.parameters

    kwargs = {}

    if "customer_id" in parameters:
        kwargs["customer_id"] = customer_id

    if "payload" in parameters:
        kwargs["payload"] = payload

    if "repository" in parameters:
        kwargs["repository"] = fake_repository

    if "customer_repository" in parameters:
        kwargs["customer_repository"] = fake_repository

    if kwargs:
        return customer_service.update_customer(**kwargs)

    return customer_service.update_customer(customer_id, payload)


def test_validate_customer_payload_accepts_valid_payload():
    payload = {
        "full_name": "Nguyễn Văn A",
        "phone": "0901234567",
        "email": "a@example.com",
        "address": "Hà Nội",
        "note": "Khách thân thiết",
    }

    result = customer_service.validate_customer_payload(payload)

    assert result["full_name"] == "Nguyễn Văn A"
    assert result["phone"] == "0901234567"
    assert result["email"] == "a@example.com"


def test_validate_customer_payload_rejects_missing_phone():
    payload = {
        "full_name": "Nguyễn Văn A",
        "phone": "   ",
        "email": "a@example.com",
        "address": "Hà Nội",
        "note": "",
    }

    with pytest.raises(ValidationError) as exc_info:
        customer_service.validate_customer_payload(payload)

    assert "phone" in str(exc_info.value).lower() or "điện thoại" in str(exc_info.value).lower()


def test_validate_customer_payload_rejects_invalid_email():
    payload = {
        "full_name": "Nguyễn Văn A",
        "phone": "0901234567",
        "email": "abc@",
        "address": "Hà Nội",
        "note": "",
    }

    with pytest.raises(ValidationError) as exc_info:
        customer_service.validate_customer_payload(payload)

    assert "email" in str(exc_info.value).lower()


def test_create_customer_rejects_missing_phone_before_repository_call(monkeypatch):
    fake_repository = FakeCustomerRepository()

    payload = {
        "full_name": "Nguyễn Văn A",
        "phone": "   ",
        "email": "a@example.com",
        "address": "Hà Nội",
        "note": "",
    }

    with pytest.raises(ValidationError):
        _call_create_customer(monkeypatch, payload, fake_repository)

    assert fake_repository.create_calls == []


def test_create_customer_rejects_invalid_email_before_repository_call(monkeypatch):
    fake_repository = FakeCustomerRepository()

    payload = {
        "full_name": "Nguyễn Văn A",
        "phone": "0901234567",
        "email": "abc@",
        "address": "Hà Nội",
        "note": "",
    }

    with pytest.raises(ValidationError):
        _call_create_customer(monkeypatch, payload, fake_repository)

    assert fake_repository.create_calls == []


def test_update_customer_rejects_invalid_email_before_repository_call(monkeypatch):
    fake_repository = FakeCustomerRepository(
        existing_customer={
            "id": 1,
            "full_name": "Nguyễn Văn A",
            "phone": "0901234567",
            "email": "a@example.com",
            "address": "Hà Nội",
            "note": "",
        }
    )

    payload = {
        "full_name": "Nguyễn Văn A cập nhật",
        "phone": "0901234567",
        "email": "abc@",
        "address": "Hà Nội",
        "note": "",
    }

    with pytest.raises(ValidationError):
        _call_update_customer(monkeypatch, 1, payload, fake_repository)

    assert fake_repository.update_calls == []


def test_update_customer_raises_not_found_when_customer_missing(monkeypatch):
    fake_repository = FakeCustomerRepository(existing_customer=None)

    payload = {
        "full_name": "Nguyễn Văn A",
        "phone": "0901234567",
        "email": "a@example.com",
        "address": "Hà Nội",
        "note": "",
    }

    with pytest.raises(NotFoundError if NotFoundError is not Exception else Exception) as exc_info:
        _call_update_customer(monkeypatch, 999, payload, fake_repository)

    message = str(exc_info.value).lower()

    assert (
        "không tồn tại" in message
        or "không tìm thấy" in message
        or "not found" in message
    )