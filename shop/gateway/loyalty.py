"""Loyalty points shown to the customer after a checkout."""

POINTS_BY_QUANTITY = [0, 10, 25]


def points(quantity: int) -> int:
    return quantity * 10


def points_v2(quantity: int) -> int:
    """New build. Its bug: the table has no entry for 3 or more items."""
    return POINTS_BY_QUANTITY[quantity]
