"""Fault 6: a password or key stops working, with no release involved.

payments: the card provider revokes our API key.
orders: someone changes the database password without telling the service.
"""

from faults import common

CHANGE_PASSWORD = """
ALTER ROLE CURRENT_USER PASSWORD 'rotated-elsewhere';
SELECT count(pg_terminate_backend(pid)) FROM pg_stat_activity
WHERE usename = current_user AND pid <> pg_backend_pid();
"""


def inject(service: str = "payments") -> None:
    if service == "payments":
        common.set_switch("payments", "key_revoked", {})
    elif service == "orders":
        # Existing connections stay logged in, so they have to be closed as well.
        common.sql(CHANGE_PASSWORD)
    else:
        raise ValueError("the gateway has no credentials")


def reset(service: str = "payments") -> None:
    common.clear_switches()
    if service == "orders":
        common.sql("ALTER ROLE CURRENT_USER PASSWORD :'password';")
        common.restart("orders")
