"""Fault 4: the card provider becomes slow, so payments does too."""

from faults import common


def inject(service: str = "payments", seconds: tuple = (1.2, 2.6)) -> None:
    common.set_switch(service, "slow_provider", {"seconds": seconds})


def reset(service: str = "payments") -> None:
    common.clear_switches()
