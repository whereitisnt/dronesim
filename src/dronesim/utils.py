from math import isfinite
from typing import SupportsFloat, SupportsIndex, SupportsInt

_TEXT_TYPES = (str, bytes, bytearray)


def number_like(value):
    """Check for numeric conversion support, excluding booleans and text."""
    return not isinstance(value, bool) and isinstance(
        value, (SupportsFloat, SupportsInt, SupportsIndex)
    )


def finite_number(value) -> float | None:
    """Return a finite float or None, without parsing text or accepting booleans."""
    if type(value) is float:
        return value if isfinite(value) else None
    if type(value) is not int and (
        isinstance(value, _TEXT_TYPES) or not number_like(value)
    ):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if isfinite(number) else None


def positive_integer(value) -> int | None:
    """Return a positive integer or None, without parsing text or truncating."""
    if type(value) is int:
        return value if value > 0 else None
    if isinstance(value, _TEXT_TYPES) or not number_like(value):
        return None

    try:
        integer = int(value)
        return integer if integer > 0 and value == integer else None
    except (TypeError, ValueError, OverflowError):
        return None


def normalize_dimensions(width, height) -> tuple[int, int]:
    """Return positive integer dimensions in (width, height) order."""
    width = positive_integer(width)
    height = positive_integer(height)

    if width is not None and height is not None:
        return width, height

    raise ValueError("Dimensions must be positive integers")
