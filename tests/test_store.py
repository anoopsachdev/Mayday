import json

import pytest

from shop.common import store
from shop.common.telemetry import Telemetry, p95


@pytest.fixture(autouse=True)
def temporary_store(tmp_path, monkeypatch):
    monkeypatch.setenv("TELEMETRY_DB_PATH", str(tmp_path / "telemetry.db"))
    store.create_tables()


def rows(table):
    with store.connect() as db:
        return [dict(row) for row in db.execute(f"SELECT * FROM {table}")]


def test_newest_release_is_current():
    assert store.current_release("orders") is None
    store.add_release("orders", "v1", "build-1", {"A": 1}, "first")
    store.add_release("orders", "v2", "build-2", {"A": 2}, "second")
    store.add_release("payments", "v9", "build-9", {}, "another service")
    release = store.current_release("orders")
    assert (release["version"], release["config"]) == ("v2", {"A": 2})


def test_p95():
    assert p95([]) is None
    assert p95([7]) == 7
    assert p95(list(range(1, 101))) == 95


def test_metrics_count_requests_then_reset():
    telemetry = Telemetry("orders", count_db_connections=lambda: 4)
    telemetry.record_request(10, failed=False)
    telemetry.record_request(30, failed=True)
    telemetry.save_metrics()
    telemetry.save_metrics()
    first, second = rows("metrics")
    assert (first["requests"], first["errors"], first["db_connections"]) == (2, 1, 4)
    assert first["p95_latency_ms"] == 30
    assert first["memory_mb"] > 0
    assert (second["requests"], second["errors"], second["p95_latency_ms"]) == (
        0,
        0,
        None,
    )


def test_logs_are_kept_when_saving_fails(monkeypatch):
    telemetry = Telemetry("orders")
    telemetry.log("INFO", "hello", request_id="abc")

    def broken(*args):
        raise OSError("disk problem")

    with monkeypatch.context() as patch:
        patch.setattr(store, "add_logs", broken)
        with pytest.raises(OSError):
            telemetry.save_logs()

    telemetry.save_logs()
    saved = [json.loads(row["line"]) for row in rows("logs")]
    assert [(line["message"], line["request_id"]) for line in saved] == [("hello", "abc")]
