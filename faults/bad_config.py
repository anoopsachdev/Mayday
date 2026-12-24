"""Fault 1: a release with a wrong address for the next service."""

from faults import common

WRONG_ADDRESS = {
    "gateway": {"ORDERS_URL": "http://orders:8080"},
    "orders": {"PAYMENTS_URL": "http://payments-v2:8000"},
    "payments": {"PROVIDER_URL": "https://card.example.com"},
}


def inject(service: str = "orders") -> None:
    common.release(service, "Update service addresses", WRONG_ADDRESS[service])


def reset(service: str = "orders") -> None:
    common.roll_back(service)
