"""Tests the three services in one process, with a fake database and network."""

import importlib
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from shop.common import store
from shop.orders import db, pricing, report_job

CHECKOUT = {"customer_email": "customer1@example.com", "item": "mug", "quantity": 2}


@pytest.fixture
def shop(tmp_path, monkeypatch):
    """The gateway's client, plus a dict of saved orders and one of broken hosts."""
    monkeypatch.setenv("TELEMETRY_DB_PATH", str(tmp_path / "telemetry.db"))
    monkeypatch.setenv("SWITCHES_PATH", str(tmp_path / "switches.json"))
    orders, broken = {}, {}

    prices = {"mug": 1200, "backpack": 6500}

    def save_order(email, item, quantity, total_cents):
        orders[len(orders) + 1] = "pending"
        return len(orders)

    monkeypatch.setattr(db, "start", lambda: None)
    monkeypatch.setattr(db, "stop", lambda: None)
    monkeypatch.setattr(db, "connections_in_use", lambda: 0)
    monkeypatch.setattr(db, "get_price", prices.__getitem__)
    monkeypatch.setattr(db, "save_order", save_order)
    monkeypatch.setattr(report_job, "start", lambda telemetry: None)
    monkeypatch.setattr(report_job, "stop", lambda: None)
    monkeypatch.setattr(db, "set_status", orders.__setitem__)

    # Reload so each test gets fresh apps that use the fakes above.
    names = ["gateway", "orders", "payments"]
    modules = {
        n: importlib.reload(importlib.import_module(f"shop.{n}.app")) for n in names
    }
    clients = {n: TestClient(modules[n].app) for n in names}

    def fake_post(url, json, headers, timeout):
        host = httpx.URL(url).host
        if host in broken:
            raise broken[host]
        response = clients[host].post(httpx.URL(url).path, json=json, headers=headers)
        response.request = httpx.Request("POST", url)
        return response

    monkeypatch.setattr(httpx, "post", fake_post)
    with clients["payments"], clients["orders"], clients["gateway"]:
        yield clients["gateway"], orders, broken, modules


def log_lines():
    with store.connect() as database:
        return [json.loads(r["line"]) for r in database.execute("SELECT line FROM logs")]


def test_checkout_is_paid_and_traceable(shop):
    gateway, orders, _, modules = shop
    reply = gateway.post("/checkout", json={**CHECKOUT, "discount_code": "WELCOME10"})
    assert reply.status_code == 201
    assert reply.json() == {
        "order_id": 1,
        "total_cents": 2160,
        "status": "paid",
        "loyalty_points": 20,
    }
    assert orders == {1: "paid"}

    for module in modules.values():
        module.telemetry.save_logs()
    request_id = reply.headers["X-Request-ID"]
    services = {x["service"] for x in log_lines() if x.get("request_id") == request_id}
    assert services == {"gateway", "orders", "payments"}


@pytest.mark.parametrize(
    "host, error, status, order_status",
    [
        ("payments", httpx.ConnectError("refused"), 502, "payment_failed"),
        ("payments", httpx.ReadTimeout("slow"), 502, "payment_failed"),
        ("orders", httpx.ConnectError("refused"), 502, None),
        ("orders", httpx.ReadTimeout("slow"), 504, None),
    ],
)
def test_failures_reach_the_customer(shop, host, error, status, order_status):
    gateway, orders, broken, _ = shop
    broken[host] = error
    assert gateway.post("/checkout", json=CHECKOUT).status_code == status
    assert orders.get(1) == order_status


def test_customer_mistakes_are_not_server_errors(shop):
    gateway, _, _, modules = shop
    assert (
        gateway.post("/checkout", json={**CHECKOUT, "item": "yacht"}).status_code == 404
    )
    assert gateway.post("/checkout", json={**CHECKOUT, "quantity": 0}).status_code == 422
    assert modules["gateway"].telemetry.errors == 0


def test_crash_is_logged_with_its_stack(shop, monkeypatch):
    gateway, _, _, modules = shop

    def crash(*args):
        raise KeyError("discount")

    monkeypatch.setattr(pricing, "total", crash)
    assert gateway.post("/checkout", json=CHECKOUT).status_code == 502
    assert modules["orders"].telemetry.errors == 1
    modules["orders"].telemetry.save_logs()
    crashes = [x for x in log_lines() if "stack" in x]
    assert len(crashes) == 1 and "KeyError" in crashes[0]["stack"]


def test_health_checks_are_not_counted(shop):
    gateway, _, _, modules = shop
    assert gateway.get("/health").json() == {"service": "gateway", "status": "ok"}
    assert modules["gateway"].telemetry.latencies == []
