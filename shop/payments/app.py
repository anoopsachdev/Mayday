"""Payments: charges for an order through a simulated card provider."""

import time

from fastapi import HTTPException, Request
from pydantic import BaseModel, Field

from shop.common import store, switches
from shop.common.service import make_app
from shop.common.telemetry import Telemetry
from shop.payments import fees, provider

telemetry = Telemetry("payments")
app = make_app(
    telemetry,
    first_config={
        "PROVIDER_URL": provider.REAL_URL,
        "PROVIDER_API_KEY": provider.VALID_KEY,
    },
)


class Charge(BaseModel):
    order_id: int
    amount_cents: int = Field(ge=1)


@app.post("/charge")
def charge(body: Charge, request: Request):
    config = store.current_release("payments")["config"]
    request_id = request.state.request_id
    find_fee = fees.fee_v2 if switches.get("payments", "new_code") else fees.fee
    fee_cents = find_fee(body.amount_cents)

    start = time.monotonic()
    try:
        charge_id = provider.charge(
            config["PROVIDER_URL"], config["PROVIDER_API_KEY"], body.amount_cents
        )
    except provider.ProviderError as error:
        telemetry.log("ERROR", str(error), request_id=request_id)
        raise HTTPException(502, "card provider failed") from None

    telemetry.log(
        "INFO",
        f"order {body.order_id} charged",
        request_id=request_id,
        amount_cents=body.amount_cents,
        fee_cents=fee_cents,
        charge_id=charge_id,
        provider_ms=round((time.monotonic() - start) * 1000),
    )
    return {"charge_id": charge_id, "status": "paid"}
