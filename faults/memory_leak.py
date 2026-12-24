"""Fault 5: a service keeps memory on every request until Docker kills it.

With new_release=True the leak arrives in a new build, so a rollback fixes it.
Without it, the leak was there all along and no rollback can help.
"""

from faults import common


def inject(
    service: str = "payments", mb_per_request: float = 3, new_release: bool = True
) -> None:
    settings = {"mb_per_request": mb_per_request}
    if new_release:
        new = common.release(service, "Cache recent results", new_build=True)
        settings["build"] = new["code"]
    common.set_switch(service, "memory_leak", settings)


def reset(service: str = "payments", new_release: bool = True) -> None:
    if new_release:
        common.roll_back(service)
    common.clear_switches()
    common.restart(service)  # gives back the memory it still holds
