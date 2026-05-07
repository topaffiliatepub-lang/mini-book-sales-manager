from decimal import Decimal, InvalidOperation
import re

from app.shared.exceptions import ValidationError


def validate_required_text(value: str | None, field_name: str) -> str:
    """
    Validate that a text field is not empty.

    Args:
        value: Input text value.
        field_name: User-facing field name for error message.

    Returns:
        Cleaned text value.

    Raises:
        ValidationError: If value is empty.
    """
    if value is None:
        raise ValidationError(f"{field_name} là bắt buộc.")

    cleaned_value = str(value).strip()

    if not cleaned_value:
        raise ValidationError(f"{field_name} là bắt buộc.")

    return cleaned_value


def validate_non_negative_money(value: object, field_name: str) -> Decimal:
    """
    Validate that a money value is a number greater than or equal to 0.

    Args:
        value: Input money value.
        field_name: User-facing field name for error message.

    Returns:
        Decimal money value.

    Raises:
        ValidationError: If value is invalid or negative.
    """
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError(f"{field_name} phải là số hợp lệ.")

    if amount < 0:
        raise ValidationError(f"{field_name} không được âm.")

    return amount


def validate_positive_integer(value: object, field_name: str) -> int:
    """
    Validate that a value is a positive integer.

    Args:
        value: Input quantity value.
        field_name: User-facing field name for error message.

    Returns:
        Positive integer value.

    Raises:
        ValidationError: If value is not a positive integer.
    """
    try:
        number = int(value)
    except (ValueError, TypeError):
        raise ValidationError(f"{field_name} phải là số nguyên dương.")

    if number <= 0:
        raise ValidationError(f"{field_name} phải lớn hơn 0.")

    if str(value).strip() != str(number):
        raise ValidationError(f"{field_name} phải là số nguyên dương.")

    return number


def validate_email_optional(value: str | None, field_name: str = "Email") -> str | None:
    """
    Validate optional email field.

    Args:
        value: Email value. Can be empty.
        field_name: User-facing field name.

    Returns:
        Cleaned email value or None.

    Raises:
        ValidationError: If email is not empty and has invalid format.
    """
    if value is None:
        return None

    cleaned_value = str(value).strip()

    if not cleaned_value:
        return None

    email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

    if not re.match(email_pattern, cleaned_value):
        raise ValidationError(f"{field_name} không hợp lệ.")

    return cleaned_value