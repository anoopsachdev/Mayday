"""The daily sales report, which runs in the background inside orders.

When its switch is on, it takes a database connection for each batch and never
gives one back, until none are left for customers.
"""

import threading
import time

from psycopg_pool import PoolTimeout

from shop.common import switches
from shop.orders import db

stopping = threading.Event()


def run(telemetry) -> None:
    held = []
    last_taken = 0.0
    while not stopping.wait(0.5):
        stuck = switches.get("orders", "stuck_report")
        if stuck is None:
            while held:
                db.pool.putconn(held.pop())
            continue
        waited = time.monotonic() - last_taken
        if len(held) >= db.MAX_CONNECTIONS or waited < stuck["every_seconds"]:
            continue
        try:
            held.append(db.pool.getconn(timeout=1))
            last_taken = time.monotonic()
            telemetry.log("INFO", f"daily report: loading batch {len(held)}")
        except PoolTimeout:
            pass  # customers have the rest; try again shortly
    while held:
        db.pool.putconn(held.pop())


def start(telemetry) -> None:
    stopping.clear()
    threading.Thread(target=run, args=(telemetry,), daemon=True).start()


def stop() -> None:
    stopping.set()
    time.sleep(0.6)  # let the job hand its connections back
