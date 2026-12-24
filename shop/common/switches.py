"""Fault switches: a small JSON file that tells a service to misbehave.

The file is kept apart from the telemetry store, so Mayday can never see it.
Example: {"payments": {"slow_provider": {"seconds": [1.5, 2.5]}}}
"""

import json
import os
from pathlib import Path

from shop.common import store


def get(service: str, name: str) -> dict | None:
    """The settings of a switch, or None if it is off."""
    path = Path(os.environ.get("SWITCHES_PATH", "data/switches/switches.json"))
    if not path.exists():
        return None
    settings = json.loads(path.read_text()).get(service, {}).get(name)
    if settings is None:
        return None
    # A switch tied to a build stops working once that build is rolled back.
    build = settings.get("build")
    if build and store.current_release(service)["code"] != build:
        return None
    # "on" makes sure a switch without settings still counts as true.
    return {"on": True, **settings}
