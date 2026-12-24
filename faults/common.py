"""Shared tools for the fault scripts. They run on the host and need Docker Compose."""

import json
import os
import subprocess
import time
from pathlib import Path

import httpx

GATEWAY_URL = f"http://127.0.0.1:{os.environ.get('GATEWAY_PORT', '8000')}"
SWITCHES = Path(os.environ.get("SWITCHES_DIR", "data/switches")) / "switches.json"


def compose(*args: str, text: str | None = None) -> str:
    """Run a docker compose command and return what it printed."""
    result = subprocess.run(
        ["docker", "compose", *args], input=text, capture_output=True, text=True
    )
    if result.returncode != 0:
        raise RuntimeError(f"docker compose {args[0]} failed: {result.stderr.strip()}")
    return result.stdout


def set_switch(service: str, name: str, settings: dict) -> None:
    switches = json.loads(SWITCHES.read_text()) if SWITCHES.exists() else {}
    switches.setdefault(service, {})[name] = settings
    save_switches(switches)


def save_switches(switches: dict) -> None:
    SWITCHES.parent.mkdir(parents=True, exist_ok=True)
    # Write a new file and swap it in, so no service reads a half-written one.
    draft = SWITCHES.with_suffix(".tmp")
    draft.write_text(json.dumps(switches, indent=2))
    draft.replace(SWITCHES)


def clear_switches() -> None:
    save_switches({})


def release(
    service: str, message: str, config: dict | None = None, new_build: bool = False
) -> dict:
    """Release a new version of a service and return it."""
    args = [service, message, "--config", json.dumps(config or {})]
    if new_build:
        args.append("--new-build")
    command = ["exec", "-T", "gateway", "python", "-m", "shop.common.release"]
    return json.loads(compose(*command, *args))


def roll_back(service: str) -> dict:
    command = ["exec", "-T", "gateway", "python", "-m", "shop.common.release"]
    return json.loads(compose(*command, service, "--back"))


def shop_time() -> str:
    """The time inside Docker, which can differ from the Mac's clock."""
    code = "from shop.common import store; print(store.now())"
    return compose("exec", "-T", "gateway", "python", "-c", code).strip()


def sql(statement: str) -> str:
    """Run SQL in orders' database. :'password' stands for its original password."""
    psql = 'psql -qAt -v ON_ERROR_STOP=1 -v password="$POSTGRES_PASSWORD"'
    login = '-U "$POSTGRES_USER" -d "$POSTGRES_DB"'
    return compose(
        "exec", "-T", "postgres", "sh", "-c", f"{psql} {login}", text=statement
    )


def restart(service: str) -> None:
    compose("restart", "-t", "3", service)


def wait_until_healthy(seconds: float = 40) -> None:
    """Wait until three checkouts in a row succeed."""
    body = {"customer_email": "check@example.com", "item": "mug", "quantity": 1}
    deadline = time.monotonic() + seconds
    good = 0
    last = "no reply"
    while time.monotonic() < deadline:
        try:
            reply = httpx.post(f"{GATEWAY_URL}/checkout", json=body, timeout=10)
            good = good + 1 if reply.status_code == 201 else 0
            last = f"{reply.status_code} {reply.text[:200]}"
        except httpx.HTTPError as error:
            good = 0
            last = f"{type(error).__name__}: {error}"
        if good == 3:
            return
        time.sleep(0.3)
    raise RuntimeError(f"still failing after {seconds} seconds. Last reply: {last}")
