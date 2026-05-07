from __future__ import annotations

import inspect
from decimal import Decimal

import pytest

import app.application.services.book_service as book_service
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


class FakeBookRepository:
    def __init__(self, existing_book=None):
        self.existing_book = existing_book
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

    def get_by_id(self, book_id):
        self.get_by_id_calls.append(book_id)
        return self.existing_book

    find_by_id = get_by_id

    def update(self, book_id=None, payload=None, **kwargs):
        normalized_payload = payload if payload is not None else kwargs
        self.update_calls.append(
            {
                "book_id": book_id,
                "payload": normalized_payload,
            }
        )

        if self.existing_book is None:
            return None

        updated = dict(self.existing_book)
        updated.update(normalized_payload)
        return updated


def _patch_book_service_dependencies(monkeypatch, fake_repository):
    if hasattr(book_service, "BookRepository"):
        monkeypatch.setattr(
            book_service,
            "BookRepository",
            lambda session=None: fake_repository,
        )

    if hasattr(book_service, "SessionLocal"):
        monkeypatch.setattr(
            book_service,
            "SessionLocal",
            lambda: _DummySession(),
        )


def _call_create_book(monkeypatch, payload, fake_repository):
    _patch_book_service_dependencies(monkeypatch, fake_repository)

    signature = inspect.signature(book_service.create_book)
    parameters = signature.parameters

    kwargs = {}

    if "payload" in parameters:
        kwargs["payload"] = payload

    if "repository" in parameters:
        kwargs["repository"] = fake_repository

    if "book_repository" in parameters:
        kwargs["book_repository"] = fake_repository

    if kwargs:
        return book_service.create_book(**kwargs)

    return book_service.create_book(payload)


def _call_update_book(monkeypatch, book_id, payload, fake_repository):
    _patch_book_service_dependencies(monkeypatch, fake_repository)

    signature = inspect.signature(book_service.update_book)
    parameters = signature.parameters

    kwargs = {}

    if "book_id" in parameters:
        kwargs["book_id"] = book_id

    if "payload" in parameters:
        kwargs["payload"] = payload

    if "repository" in parameters:
        kwargs["repository"] = fake_repository

    if "book_repository" in parameters:
        kwargs["book_repository"] = fake_repository

    if kwargs:
        return book_service.update_book(**kwargs)

    return book_service.update_book(book_id, payload)


def test_validate_book_payload_accepts_valid_payload():
    payload = {
        "title": "Nhà Giả Kim",
        "author": "Paulo Coelho",
        "category": "Tiểu thuyết",
        "selling_price": "79000",
        "status": "active",
        "note": "Sách bán chạy",
    }

    result = book_service.validate_book_payload(payload)

    assert result["title"] == "Nhà Giả Kim"
    assert result["author"] == "Paulo Coelho"
    assert result["category"] == "Tiểu thuyết"
    assert result["selling_price"] == Decimal("79000")


def test_validate_book_payload_rejects_missing_title():
    payload = {
        "title": "   ",
        "author": "Paulo Coelho",
        "category": "Tiểu thuyết",
        "selling_price": "79000",
        "status": "active",
        "note": "",
    }

    with pytest.raises(ValidationError) as exc_info:
        book_service.validate_book_payload(payload)

    assert "title" in str(exc_info.value).lower() or "tên" in str(exc_info.value).lower()


def test_validate_book_payload_rejects_negative_price():
    payload = {
        "title": "Nhà Giả Kim",
        "author": "Paulo Coelho",
        "category": "Tiểu thuyết",
        "selling_price": "-1",
        "status": "active",
        "note": "",
    }

    with pytest.raises(ValidationError) as exc_info:
        book_service.validate_book_payload(payload)

    assert "giá" in str(exc_info.value).lower() or "price" in str(exc_info.value).lower()


def test_create_book_rejects_missing_title_before_repository_call(monkeypatch):
    fake_repository = FakeBookRepository()

    payload = {
        "title": "   ",
        "author": "Paulo Coelho",
        "category": "Tiểu thuyết",
        "selling_price": "79000",
        "status": "active",
        "note": "",
    }

    with pytest.raises(ValidationError):
        _call_create_book(monkeypatch, payload, fake_repository)

    assert fake_repository.create_calls == []


def test_create_book_rejects_negative_price_before_repository_call(monkeypatch):
    fake_repository = FakeBookRepository()

    payload = {
        "title": "Nhà Giả Kim",
        "author": "Paulo Coelho",
        "category": "Tiểu thuyết",
        "selling_price": "-1000",
        "status": "active",
        "note": "",
    }

    with pytest.raises(ValidationError):
        _call_create_book(monkeypatch, payload, fake_repository)

    assert fake_repository.create_calls == []


def test_update_book_rejects_negative_price_before_repository_call(monkeypatch):
    fake_repository = FakeBookRepository(
        existing_book={
            "id": 1,
            "title": "Nhà Giả Kim",
            "author": "Paulo Coelho",
            "category": "Tiểu thuyết",
            "selling_price": Decimal("79000"),
            "status": "active",
            "note": "",
        }
    )

    payload = {
        "title": "Nhà Giả Kim bản mới",
        "author": "Paulo Coelho",
        "category": "Tiểu thuyết",
        "selling_price": "-500",
        "status": "active",
        "note": "",
    }

    with pytest.raises(ValidationError):
        _call_update_book(monkeypatch, 1, payload, fake_repository)

    assert fake_repository.update_calls == []


def test_update_book_raises_not_found_when_book_missing(monkeypatch):
    fake_repository = FakeBookRepository(existing_book=None)

    payload = {
        "title": "Nhà Giả Kim",
        "author": "Paulo Coelho",
        "category": "Tiểu thuyết",
        "selling_price": "79000",
        "status": "active",
        "note": "",
    }

    with pytest.raises(NotFoundError if NotFoundError is not Exception else Exception) as exc_info:
        _call_update_book(monkeypatch, 999, payload, fake_repository)

    message = str(exc_info.value).lower()

    assert (
        "không tồn tại" in message
        or "không tìm thấy" in message
        or "not found" in message
    )