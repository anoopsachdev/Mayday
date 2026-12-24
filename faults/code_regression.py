"""Fault 2: a new build that crashes on some requests only.

The bugs are in gateway/loyalty.py, orders/pricing.py and payments/fees.py.
"""

from faults import common

MESSAGES = {
    "gateway": "Show loyalty points after checkout",
    "orders": "Tidy up discount code handling",
    "payments": "Read card fees from a table",
}


def inject(service: str = "orders") -> None:
    new = common.release(service, MESSAGES[service], new_build=True)
    common.set_switch(service, "new_code", {"build": new["code"]})


def reset(service: str = "orders") -> None:
    common.roll_back(service)
    common.clear_switches()
