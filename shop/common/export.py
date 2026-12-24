"""Prints everything in the telemetry store since a given time, as JSON.

Example: python -m shop.common.export 2026-12-24T10:00:00.000Z
"""

import json
import sys

from shop.common import store


def export(since: str) -> dict:
    with store.connect() as db:
        logs = [row["line"] for row in db.execute("SELECT line FROM logs ORDER BY id")]
        metrics = db.execute("SELECT * FROM metrics WHERE time >= ?", (since,)).fetchall()
        releases = db.execute(
            "SELECT * FROM deployments WHERE time >= ? ORDER BY id", (since,)
        ).fetchall()
    return {
        "logs": [line for line in logs if json.loads(line)["time"] >= since],
        "metrics": [dict(row) for row in metrics],
        "deployments": [dict(row) for row in releases],
    }


if __name__ == "__main__":
    print(json.dumps(export(sys.argv[1])))
