"""Stands in for an outside card company. Makes no real network call."""

import random
import time

from shop.common import switches

REAL_URL = "https://cards.example.com"
VALID_KEY = "demo-provider-key-1"


class ProviderError(Exception):
    pass


def charge(url: str, api_key: str, amount_cents: int) -> str:
    """Charge a card and return the provider's charge ID."""
    if url != REAL_URL:
        raise ProviderError(f"cannot reach card provider at {url}: name not known")

    slow = switches.get("payments", "slow_provider")
    time.sleep(random.uniform(*(slow["seconds"] if slow else (0.02, 0.06))))

    if api_key != VALID_KEY or switches.get("payments", "key_revoked"):
        raise ProviderError("card provider returned 401: API key rejected")
    if switches.get("payments", "wrong_answers"):
        raise ProviderError(
            "card provider returned 200 with an unreadable body: '<html>'"
        )
    return f"ch_{random.getrandbits(48):012x}"
