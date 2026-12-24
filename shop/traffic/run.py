"""Sends made-up checkouts to the gateway at a steady rate.

Example: python -m shop.traffic.run --rate 5 --seconds 30
"""

import argparse
import random
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import httpx

ITEMS = ["mug", "notebook", "backpack", "lamp"]
CODES = [None, None, None, "WELCOME10", "WINTER20"]


def make_checkout(rng: random.Random, customer: str | None = None) -> dict:
    return {
        "customer_email": customer or f"customer{rng.randint(1, 500)}@example.com",
        "item": rng.choice(ITEMS),
        "quantity": rng.randint(1, 3),
        "discount_code": rng.choice(CODES),
    }


def send(client: httpx.Client, body: dict) -> str:
    try:
        return str(client.post("/checkout", json=body).status_code)
    except httpx.HTTPError as error:
        return type(error).__name__


def run(
    url: str, rate: float, seconds: float, seed: int, customer: str | None = None
) -> Counter:
    """Send rate * seconds checkouts and count the results by status."""
    rng = random.Random(seed)
    start = time.monotonic()
    waiting = []
    with httpx.Client(base_url=url, timeout=10) as client:
        with ThreadPoolExecutor(max_workers=50) as workers:
            for number in range(round(rate * seconds)):
                # Aim for exact send times, so slow replies don't lower the rate.
                time.sleep(max(0, start + number / rate - time.monotonic()))
                waiting.append(workers.submit(send, client, make_checkout(rng, customer)))
    return Counter(result.result() for result in waiting)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--rate", type=float, default=5, help="checkouts per second")
    parser.add_argument("--seconds", type=float, default=30)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--customer", help="send everything as this one customer")
    args = parser.parse_args()
    print(dict(run(args.url, args.rate, args.seconds, args.seed, args.customer)))
