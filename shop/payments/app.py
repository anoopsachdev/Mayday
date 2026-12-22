"""Payments: charges for an order through a simulated card provider."""

import random
import time

from fastapi import Request
from pydantic import BaseModel, Field

from shop.common.service import make_app
from shop.common.telemetry import Telemetry

telemetry = Telemetry("payments")
app = make_app(telemetry, first_config={"PROVIDER_URL": "https://cards.example.com"})


class Charge(BaseModel):
    order_id: int
    amount_cents: int = Field(ge=1)


def call_card_provider(amount_cents: int) -> str:
    """Stands in for an outside card company. Makes no real network call."""
    time.sleep(random.uniform(0.02, 0.06))
    return f"ch_{random.getrandbits(48):012x}"


@app.post("/charge")
def charge(body: Charge, request: Request):
    charge_id = call_card_provider(body.amount_cents)
    telemetry.log(
        "INFO",
        f"order {body.order_id} charged",
        request_id=request.state.request_id,
        amount_cents=body.amount_cents,
        charge_id=charge_id,
    )
    return {"charge_id": charge_id, "status": "paid"}
