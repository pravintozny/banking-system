from decimal import Decimal, InvalidOperation

from .errors import ValidationError


MAX_AMOUNT = Decimal("1000000000")  # per-operation cap; keeps cents within SQLite int64


def to_cents(value):
    """Parse a positive monetary amount (str/int/float) into integer cents."""
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValidationError("amount must be a number")
    if not d.is_finite():
        raise ValidationError("amount must be a number")
    if d <= 0:
        raise ValidationError("amount must be positive")
    if d > MAX_AMOUNT:
        raise ValidationError("amount exceeds the maximum allowed")
    if d != d.quantize(Decimal("0.01")):
        raise ValidationError("amount must have at most 2 decimal places")
    return int(d * 100)


def from_cents(cents):
    return f"{Decimal(cents) / 100:.2f}"
