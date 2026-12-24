"""Gateway: the shop's front door. Passes each checkout to orders."""

import random
import time

import httpx
from fastapi import HTTPException, Request
from pydantic import BaseModel, Field

from shop.common import store, switches
from shop.common.service import call, make_app
from shop.common.telemetry import Telemetry
from shop.gateway import loyalty

telemetry = Telemetry("gateway")
app = make_app(
    telemetry,
    first_config={"ORDERS_URL": "http://orders:8000", "ORDERS_TIMEOUT_SECONDS": 3},
)


class Checkout(BaseModel):
    customer_email: str
    item: str
    quantity: int = Field(ge=1, le=20)
    discount_code: str | None = None


def lose_some_requests() -> None:
    """Pretend the network to orders dropped this request, if that switch is on."""
    loss = switches.get("gateway", "network_loss")
    if loss and random.random() < loss["share"]:
        time.sleep(1)
        raise httpx.ConnectTimeout("no reply to connection attempt")


@app.post("/checkout", status_code=201)
def checkout(body: Checkout, request: Request):
    config = store.current_release("gateway")["config"]
    request_id = request.state.request_id
    count_points = loyalty.points
    if switches.get("gateway", "new_code"):
        count_points = loyalty.points_v2
    points = count_points(body.quantity)

    try:
        lose_some_requests()
        order = call(
            config["ORDERS_URL"] + "/orders",
            body.model_dump(),
            request_id,
            config["ORDERS_TIMEOUT_SECONDS"],
        )
        return {**order, "loyalty_points": points}
    except httpx.TimeoutException as error:
        reason = f"{type(error).__name__}: {error}"
        telemetry.log("ERROR", f"orders timed out: {reason}", request_id=request_id)
        raise HTTPException(504, "orders timed out") from None
    except httpx.HTTPStatusError as error:
        status = error.response.status_code
        if status < 500:
            # The customer's mistake, such as an unknown item. Not our failure.
            raise HTTPException(status, error.response.json()["detail"]) from None
        telemetry.log("ERROR", f"orders returned {status}", request_id=request_id)
        raise HTTPException(502, "orders failed") from None
    except httpx.HTTPError as error:
        telemetry.log("ERROR", f"cannot reach orders: {error}", request_id=request_id)
        raise HTTPException(502, "orders unreachable") from None
