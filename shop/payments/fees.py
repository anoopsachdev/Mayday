"""The card fee we pay on each charge, in cents."""

FEE_BY_BAND = [30, 60]
BAND_CENTS = 5000


def fee(amount_cents: int) -> int:
    return 30 if amount_cents < BAND_CENTS else 60


def fee_v2(amount_cents: int) -> int:
    """New build. Its bug: there is no band for charges of 100.00 or more."""
    return FEE_BY_BAND[amount_cents // BAND_CENTS]
