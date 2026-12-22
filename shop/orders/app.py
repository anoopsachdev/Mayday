"""Orders: prices an order, saves it, and asks payments to charge for it."""

import httpx
from fastapi import HTTPException, Request
from pydantic import BaseModel, Field

from shop.common import store
from shop.common.service import call, make_app
from shop.common.telemetry import Telemetry
from shop.orders import db

PRICES_CENTS = {"mug": 1200, "notebook": 800, "backpack": 6500, "lamp": 3400}
DISCOUNT_PERCENT = {"WELCOME10": 10, "WINTER20": 20}

telemetry = Telemetry("orders", count_db_connections=db.connections_in_use)
app = make_app(
    telemetry,
    first_config={"PAYMENTS_URL": "http://payments:8000", "PAYMENTS_TIMEOUT_SECONDS": 2},
    on_start=db.start,
    on_stop=db.stop,
)


class Order(BaseModel):
    customer_email: str
    item: str
    quantity: int = Field(ge=1, le=20)
    discount_code: str | None = None


def price(item: str, quantity: int, discount_code: str | None) -> int:
    """Total in cents. An unknown discount code gives no discount."""
    total = PRICES_CENTS[item] * quantity
    percent = DISCOUNT_PERCENT.get(discount_code, 0)
    return total - total * percent // 100


@app.post("/orders", status_code=201)
def create_order(body: Order, request: Request):
    if body.item not in PRICES_CENTS:
        raise HTTPException(404, f"unknown item: {body.item}")

    config = store.current_release("orders")["config"]
    request_id = request.state.request_id
    total = price(body.item, body.quantity, body.discount_code)
    order_id = db.save_order(body.customer_email, body.item, body.quantity, total)
    telemetry.log(
        "INFO",
        f"order {order_id} created for {body.customer_email}",
        request_id=request_id,
        total_cents=total,
    )

    # No database connection is held here, so slow payments can't use up the pool.
    try:
        call(
            config["PAYMENTS_URL"] + "/charge",
            {"order_id": order_id, "amount_cents": total},
            request_id,
            config["PAYMENTS_TIMEOUT_SECONDS"],
        )
    except httpx.HTTPError as error:
        db.set_status(order_id, "payment_failed")
        reason = f"{type(error).__name__}: {error}"
        telemetry.log("ERROR", f"payment failed: {reason}", request_id=request_id)
        timed_out = isinstance(error, httpx.TimeoutException)
        raise HTTPException(504 if timed_out else 502, "payment failed") from None

    db.set_status(order_id, "paid")
    return {"order_id": order_id, "total_cents": total, "status": "paid"}
