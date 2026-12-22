"""Gateway: the shop's front door. Passes each checkout to orders."""

import httpx
from fastapi import HTTPException, Request
from pydantic import BaseModel, Field

from shop.common import store
from shop.common.service import call, make_app
from shop.common.telemetry import Telemetry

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


@app.post("/checkout", status_code=201)
def checkout(body: Checkout, request: Request):
    config = store.current_release("gateway")["config"]
    request_id = request.state.request_id
    try:
        return call(
            config["ORDERS_URL"] + "/orders",
            body.model_dump(),
            request_id,
            config["ORDERS_TIMEOUT_SECONDS"],
        )
    except httpx.TimeoutException:
        telemetry.log("ERROR", "orders timed out", request_id=request_id)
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
