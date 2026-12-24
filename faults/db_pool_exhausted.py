"""Fault 3: a background report takes orders' database connections and keeps them."""

from faults import common


def inject(service: str = "orders", every_seconds: float = 0.5) -> None:
    common.set_switch(service, "stuck_report", {"every_seconds": every_seconds})


def reset(service: str = "orders") -> None:
    common.clear_switches()
