"""What every shop service shares: request logging, health check and calls."""

import asyncio
import random
import time
import traceback
import uuid
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from shop.common import store, switches
from shop.common.telemetry import Telemetry


def make_app(telemetry: Telemetry, first_config: dict, on_start=None, on_stop=None):
    """Build a FastAPI app that logs and measures every request."""
    service = telemetry.service

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        store.create_tables()
        if store.current_release(service) is None:
            store.add_release(service, "v1", "build-1", first_config, "First release")
        if on_start:
            on_start()
        telemetry.start()
        telemetry.log("INFO", "service started")
        yield
        telemetry.log("INFO", "service stopping")
        telemetry.stop()
        if on_stop:
            on_stop()

    leaked: list[bytes] = []  # only grows while the memory_leak switch is on

    app = FastAPI(title=service, lifespan=lifespan)

    @app.middleware("http")
    async def log_request(request: Request, call_next):
        if request.url.path == "/health":
            return await call_next(request)

        # The gateway creates the ID; the other services pass it along.
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        request.state.request_id = request_id
        start = time.monotonic()
        if overload := switches.get("host", "overloaded"):
            await asyncio.sleep(random.uniform(*overload["seconds"]))
        if leak := switches.get(service, "memory_leak"):
            leaked.append(random.randbytes(int(leak["mb_per_request"] * 1_000_000)))
        try:
            response = await call_next(request)
        except Exception as error:
            telemetry.log(
                "ERROR",
                f"unhandled {type(error).__name__}: {error}",
                request_id=request_id,
                stack="".join(traceback.format_exception(error, limit=-3)),
            )
            response = JSONResponse({"detail": "internal error"}, status_code=500)

        latency_ms = round((time.monotonic() - start) * 1000, 1)
        failed = response.status_code >= 500
        telemetry.record_request(latency_ms, failed)
        telemetry.log(
            "ERROR" if failed else "INFO",
            f"{request.method} {request.url.path} {response.status_code}",
            request_id=request_id,
            status=response.status_code,
            latency_ms=latency_ms,
        )
        response.headers["X-Request-ID"] = request_id
        return response

    @app.get("/health")
    def health():
        return {"service": service, "status": "ok"}

    return app


def call(url: str, body: dict, request_id: str, timeout: float) -> dict:
    """Send a POST to another service. Raises httpx.HTTPError if it fails."""
    response = httpx.post(
        url, json=body, headers={"X-Request-ID": request_id}, timeout=timeout
    )
    response.raise_for_status()
    return response.json()
