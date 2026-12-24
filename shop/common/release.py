"""Releases a new version of a service, or goes back to the one before.

Runs inside a shop container and prints the new release as JSON. Examples:
  python -m shop.common.release orders "Raise timeout" --config '{"A": 1}'
  python -m shop.common.release orders "Faster pricing" --new-build
  python -m shop.common.release orders --back
"""

import argparse
import json

from shop.common import store


def all_releases(service: str) -> list[dict]:
    """Every release of a service, oldest first."""
    with store.connect() as db:
        rows = db.execute(
            "SELECT * FROM deployments WHERE service = ? ORDER BY id", (service,)
        ).fetchall()
    return [{**dict(row), "config": json.loads(row["config"])} for row in rows]


def number(name: str) -> int:
    """The number in a name such as v12 or build-12."""
    return int(name.removeprefix("build-").removeprefix("v"))


def release(service: str, message: str, changes: dict, new_build: bool) -> dict:
    releases = all_releases(service)
    current = releases[-1]
    version = f"v{max(number(r['version']) for r in releases) + 1}"
    code = current["code"]
    if new_build:
        code = f"build-{max(number(r['code']) for r in releases) + 1}"
    store.add_release(service, version, code, {**current["config"], **changes}, message)
    return store.current_release(service)


def go_back(service: str) -> dict:
    """Release the version before the current one again, code and config together."""
    old = all_releases(service)[-2]
    message = f"Roll back to {old['version']}"
    store.add_release(service, old["version"], old["code"], old["config"], message)
    return store.current_release(service)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("service", choices=["gateway", "orders", "payments"])
    parser.add_argument("message", nargs="?", default="")
    parser.add_argument("--config", type=json.loads, default={})
    parser.add_argument("--new-build", action="store_true")
    parser.add_argument("--back", action="store_true")
    args = parser.parse_args()
    if args.back:
        print(json.dumps(go_back(args.service)))
    else:
        print(
            json.dumps(release(args.service, args.message, args.config, args.new_build))
        )
