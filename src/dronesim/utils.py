from math import isfinite
from typing import SupportsFloat, SupportsIndex, SupportsInt


def number_like(value):
    """Check for numeric conversion support, excluding booleans and text."""
    return not isinstance(value, bool) and isinstance(
        value, (SupportsFloat, SupportsInt, SupportsIndex)
    )


def finite_number_value(value):
    """Return whether a non-boolean number fits in a finite float."""
    if not number_like(value):
        return False

    try:
        return isfinite(value)
    except TypeError, ValueError, OverflowError:
        return False


def positive_integer_value(value):
    """Return whether a value represents a positive integer without truncation."""
    is_text = isinstance(value, (str, bytes, bytearray))
    if not is_text and not number_like(value):
        return False

    try:
        dimension = int(value)
        if dimension <= 0:
            return False

        # Successful conversion validates integer text without comparing it to an int
        if is_text:
            return True

        # Reject values truncated by int like 1.5
        return bool(value == dimension)
    except TypeError, ValueError, OverflowError:
        return False
