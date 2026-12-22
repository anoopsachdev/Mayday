"""The telemetry store: one SQLite file holding logs, metrics and releases.

Every shop service writes to it. Mayday will read from it, and never writes.
"""

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY,
    service TEXT NOT NULL,
    line TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS metrics (
    time TEXT NOT NULL,
    service TEXT NOT NULL,
    seconds REAL NOT NULL,
    requests INTEGER NOT NULL,
    errors INTEGER NOT NULL,
    p95_latency_ms REAL,
    memory_mb REAL NOT NULL,
    db_connections INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS deployments (
    id INTEGER PRIMARY KEY,
    time TEXT NOT NULL,
    service TEXT NOT NULL,
    version TEXT NOT NULL,
    code TEXT NOT NULL,
    config TEXT NOT NULL,
    commit_message TEXT NOT NULL
);
"""


def now() -> str:
    """Current UTC time, for example 2026-12-22T10:15:30.123Z."""
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def db_path() -> str:
    return os.environ.get("TELEMETRY_DB_PATH", "data/telemetry.db")


@contextmanager
def connect():
    """Open the store, save changes if all went well, and always close it."""
    # Three services share this file, so wait up to 10 seconds for a lock.
    db = sqlite3.connect(db_path(), timeout=10)
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()


def create_tables() -> None:
    Path(db_path()).parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        # WAL mode lets one service write while the others read.
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)


def add_logs(service: str, lines: list[str]) -> None:
    with connect() as db:
        db.executemany(
            "INSERT INTO logs (service, line) VALUES (?, ?)",
            [(service, line) for line in lines],
        )


def add_metrics(row: dict) -> None:
    with connect() as db:
        db.execute(
            """INSERT INTO metrics VALUES (:time, :service, :seconds, :requests,
               :errors, :p95_latency_ms, :memory_mb, :db_connections)""",
            row,
        )


def add_release(
    service: str, version: str, code: str, config: dict, message: str
) -> None:
    with connect() as db:
        db.execute(
            """INSERT INTO deployments
               (time, service, version, code, config, commit_message)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (now(), service, version, code, json.dumps(config), message),
        )


def current_release(service: str) -> dict | None:
    """The newest release of a service, or None if it was never released."""
    with connect() as db:
        row = db.execute(
            "SELECT * FROM deployments WHERE service = ? ORDER BY id DESC LIMIT 1",
            (service,),
        ).fetchone()
    if row is None:
        return None
    return {**dict(row), "config": json.loads(row["config"])}
