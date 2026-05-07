from __future__ import annotations

from decimal import Decimal

import pytest

from app.shared.exceptions import ValidationError
from app.shared.validators import (
    validate_email_optional,
    validate_non_negative_money,
    validate_positive_integer,
    validate_required_text,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("Clean Code", "Clean Code"),
        ("  Clean Code  ", "Clean Code"),
        ("Nguyễn Văn A", "Nguyễn Văn A"),
    ],
)
def test_validate_required_text_accepts_non_empty_text(value, expected):
    result = validate_required_text(value, "Tên")

    assert result == expected


@pytest.mark.parametrize(
    "value",
    [
        "",
        "   ",
        None,
    ],
)
def test_validate_required_text_rejects_empty_text(value):
    with pytest.raises(ValidationError) as exc_info:
        validate_required_text(value, "Tên")

    assert "Tên" in str(exc_info.value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0, Decimal("0")),
        (1000, Decimal("1000")),
        ("1000", Decimal("1000")),
        ("1000.50", Decimal("1000.50")),
        (Decimal("79000"), Decimal("79000")),
    ],
)
def test_validate_non_negative_money_accepts_zero_and_positive_values(
    value,
    expected,
):
    result = validate_non_negative_money(value, "Giá bán")

    assert result == expected


@pytest.mark.parametrize(
    "value",
    [
        -1,
        -1000,
        "-1",
        Decimal("-0.01"),
    ],
)
def test_validate_non_negative_money_rejects_negative_values(value):
    with pytest.raises(ValidationError) as exc_info:
        validate_non_negative_money(value, "Giá bán")

    assert "Giá bán" in str(exc_info.value)


@pytest.mark.parametrize(
    "value",
    [
        "",
        "abc",
        None,
    ],
)
def test_validate_non_negative_money_rejects_invalid_money_values(value):
    with pytest.raises(ValidationError) as exc_info:
        validate_non_negative_money(value, "Giá bán")

    assert "Giá bán" in str(exc_info.value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (1, 1),
        (2, 2),
        ("3", 3),
        (Decimal("4"), 4),
    ],
)
def test_validate_positive_integer_accepts_positive_values(value, expected):
    result = validate_positive_integer(value, "Số lượng")

    assert result == expected


@pytest.mark.parametrize(
    "value",
    [
        0,
        -1,
        "0",
        "-2",
    ],
)
def test_validate_positive_integer_rejects_zero_and_negative_values(value):
    with pytest.raises(ValidationError) as exc_info:
        validate_positive_integer(value, "Số lượng")

    assert "Số lượng" in str(exc_info.value)


@pytest.mark.parametrize(
    "value",
    [
        "",
        "abc",
        None,
        "1.5",
    ],
)
def test_validate_positive_integer_rejects_invalid_integer_values(value):
    with pytest.raises(ValidationError) as exc_info:
        validate_positive_integer(value, "Số lượng")

    assert "Số lượng" in str(exc_info.value)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("a@example.com", "a@example.com"),
        ("  a@example.com  ", "a@example.com"),
        ("nguyen.van.a@example.com", "nguyen.van.a@example.com"),
    ],
)
def test_validate_email_optional_accepts_valid_email(value, expected):
    result = validate_email_optional(value, "Email")

    assert result == expected


@pytest.mark.parametrize(
    "value",
    [
        "",
        "   ",
        None,
    ],
)
def test_validate_email_optional_accepts_empty_email(value):
    result = validate_email_optional(value, "Email")

    assert result in ("", None)


@pytest.mark.parametrize(
    "value",
    [
        "abc",
        "abc@",
        "@example.com",
        "abc@example",
        "abc example@example.com",
    ],
)
def test_validate_email_optional_rejects_invalid_email(value):
    with pytest.raises(ValidationError) as exc_info:
        validate_email_optional(value, "Email")

    assert "Email" in str(exc_info.value)