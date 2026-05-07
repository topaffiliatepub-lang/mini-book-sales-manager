from __future__ import annotations

import inspect
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

import app.application.services.revenue_service as revenue_service
from app.shared.exceptions import ValidationError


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


class FakeRevenueRepository:
    def __init__(
        self,
        *,
        summary: dict[str, Any] | None = None,
        best_selling_books: list[dict[str, Any]] | None = None,
        daily_revenue: list[dict[str, Any]] | None = None,
    ):
        self.summary = summary
        self.best_selling_books = best_selling_books if best_selling_books is not None else []
        self.daily_revenue = daily_revenue if daily_revenue is not None else []

        self.get_revenue_summary_calls: list[tuple[Any, Any]] = []
        self.get_best_selling_books_calls: list[tuple[Any, Any, int]] = []
        self.get_daily_revenue_calls: list[tuple[Any, Any]] = []

    def get_revenue_summary(self, date_from=None, date_to=None):
        self.get_revenue_summary_calls.append((date_from, date_to))

        if self.summary is None:
            return {
                "total_revenue": Decimal("0"),
                "total_orders": 0,
                "total_quantity": 0,
                "order_count": 0,
                "total_books_sold": 0,
            }

        return self.summary

    def get_best_selling_books(self, date_from=None, date_to=None, limit=5):
        self.get_best_selling_books_calls.append((date_from, date_to, limit))
        return self.best_selling_books[:limit]

    def get_daily_revenue(self, date_from=None, date_to=None):
        self.get_daily_revenue_calls.append((date_from, date_to))
        return self.daily_revenue


def _call_get_dashboard_summary(
    *,
    repository: FakeRevenueRepository,
    date_from: Any = None,
    date_to: Any = None,
    best_selling_limit: int = 5,
):
    signature = inspect.signature(revenue_service.get_dashboard_summary)
    parameters = signature.parameters

    kwargs = {}

    if "date_from" in parameters:
        kwargs["date_from"] = date_from

    if "date_to" in parameters:
        kwargs["date_to"] = date_to

    if "best_selling_limit" in parameters:
        kwargs["best_selling_limit"] = best_selling_limit

    if "repository" in parameters:
        kwargs["repository"] = repository

    if "revenue_repository" in parameters:
        kwargs["revenue_repository"] = repository

    if kwargs:
        return revenue_service.get_dashboard_summary(**kwargs)

    return revenue_service.get_dashboard_summary(date_from, date_to, best_selling_limit, repository)


def test_get_dashboard_summary_returns_zero_when_no_data():
    fake_repository = FakeRevenueRepository()

    result = _call_get_dashboard_summary(
        repository=fake_repository,
        date_from=None,
        date_to=None,
        best_selling_limit=5,
    )

    assert _to_decimal(_get_value(result, ("total_revenue",), default=0)) == Decimal("0")
    assert _get_value(result, ("total_orders", "order_count"), default=0) == 0
    assert _get_value(result, ("total_quantity", "total_books_sold"), default=0) == 0

    best_selling_books = _get_value(result, ("best_selling_books",), default=[])
    assert best_selling_books == []


def test_get_dashboard_summary_returns_summary_and_best_selling_correctly():
    fake_repository = FakeRevenueRepository(
        summary={
            "total_revenue": Decimal("457000"),
            "total_orders": 1,
            "total_quantity": 3,
            "order_count": 1,
            "total_books_sold": 3,
        },
        best_selling_books=[
            {
                "book_id": 2,
                "title": "Clean Code",
                "book_title": "Clean Code",
                "author": "Robert C. Martin",
                "quantity_sold": 2,
                "total_quantity": 2,
                "revenue": Decimal("378000"),
                "total_revenue": Decimal("378000"),
            },
            {
                "book_id": 1,
                "title": "Nhà Giả Kim",
                "book_title": "Nhà Giả Kim",
                "author": "Paulo Coelho",
                "quantity_sold": 1,
                "total_quantity": 1,
                "revenue": Decimal("79000"),
                "total_revenue": Decimal("79000"),
            },
        ],
        daily_revenue=[
            {
                "order_day": "2026-05-06",
                "total_revenue": Decimal("457000"),
                "total_orders": 1,
            }
        ],
    )

    result = _call_get_dashboard_summary(
        repository=fake_repository,
        date_from="2026-05-01",
        date_to="2026-05-31",
        best_selling_limit=5,
    )

    assert _to_decimal(_get_value(result, ("total_revenue",), default=0)) == Decimal("457000")
    assert _get_value(result, ("total_orders", "order_count"), default=0) == 1
    assert _get_value(result, ("total_quantity", "total_books_sold"), default=0) == 3

    best_selling_books = _get_value(result, ("best_selling_books",), default=[])
    assert len(best_selling_books) == 2

    first_book = best_selling_books[0]
    assert _get_value(first_book, ("title", "book_title"), default="") == "Clean Code"
    assert _get_value(first_book, ("total_quantity", "quantity_sold"), default=0) == 2
    assert _to_decimal(_get_value(first_book, ("total_revenue", "revenue"), default=0)) == Decimal("378000")


def test_get_dashboard_summary_passes_best_selling_limit_to_repository():
    fake_repository = FakeRevenueRepository(
        summary={
            "total_revenue": Decimal("457000"),
            "total_orders": 1,
            "total_quantity": 3,
        },
        best_selling_books=[
            {"book_id": 2, "title": "Clean Code", "total_quantity": 2, "total_revenue": Decimal("378000")},
            {"book_id": 1, "title": "Nhà Giả Kim", "total_quantity": 1, "total_revenue": Decimal("79000")},
            {"book_id": 3, "title": "Book 3", "total_quantity": 1, "total_revenue": Decimal("50000")},
        ],
    )

    result = _call_get_dashboard_summary(
        repository=fake_repository,
        date_from=date(2026, 5, 1),
        date_to=date(2026, 5, 31),
        best_selling_limit=2,
    )

    best_selling_books = _get_value(result, ("best_selling_books",), default=[])

    assert len(best_selling_books) == 2
    assert fake_repository.get_best_selling_books_calls[-1][2] == 2


def test_get_dashboard_summary_rejects_invalid_best_selling_limit():
    fake_repository = FakeRevenueRepository()

    with pytest.raises(ValidationError):
        _call_get_dashboard_summary(
            repository=fake_repository,
            best_selling_limit=0,
        )