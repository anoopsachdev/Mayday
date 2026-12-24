"""Works out what an order costs, in cents."""

DISCOUNT_PERCENT = {"WELCOME10": 10, "WINTER20": 20}


def total(unit_price: int, quantity: int, discount_code: str | None) -> int:
    """An unknown discount code gives no discount."""
    amount = unit_price * quantity
    percent = DISCOUNT_PERCENT.get(discount_code, 0)
    return amount - amount * percent // 100


def total_v2(unit_price: int, quantity: int, discount_code: str | None) -> int:
    """New build. Its bug: codes are stored in capitals but looked up in lower case."""
    amount = unit_price * quantity
    if discount_code is None:
        return amount
    percent = DISCOUNT_PERCENT[discount_code.strip().lower()]
    return amount - amount * percent // 100
