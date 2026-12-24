"""Orders' Postgres tables and connection pool."""

import os

from psycopg_pool import ConnectionPool

MAX_CONNECTIONS = 10
FIRST_PRICES = [("mug", 1200), ("notebook", 800), ("backpack", 6500), ("lamp", 3400)]

# open=False: connect when the service starts, not when this file is imported.
pool = ConnectionPool(
    os.environ.get("ORDERS_DATABASE_URL", ""),
    min_size=1,
    max_size=MAX_CONNECTIONS,
    timeout=2,  # seconds to wait for a free connection before failing
    open=False,
)


def start() -> None:
    pool.open(wait=True, timeout=30)
    with pool.connection() as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS orders (
                   id SERIAL PRIMARY KEY,
                   customer_email TEXT NOT NULL,
                   item TEXT NOT NULL,
                   quantity INTEGER NOT NULL,
                   total_cents INTEGER NOT NULL,
                   status TEXT NOT NULL,
                   created_at TIMESTAMPTZ NOT NULL DEFAULT now()
               )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS products (
                   item TEXT PRIMARY KEY,
                   price_cents INTEGER
               )"""
        )
        for product in FIRST_PRICES:
            connection.execute(
                "INSERT INTO products VALUES (%s, %s) ON CONFLICT DO NOTHING", product
            )


def stop() -> None:
    pool.close()


def connections_in_use() -> int:
    stats = pool.get_stats()
    return stats.get("pool_size", 0) - stats.get("pool_available", 0)


def get_price(item: str) -> int:
    with pool.connection() as connection:
        row = connection.execute(
            "SELECT price_cents FROM products WHERE item = %s", (item,)
        ).fetchone()
    if row is None:
        raise LookupError(item)
    return row[0]


def save_order(email: str, item: str, quantity: int, total_cents: int) -> int:
    with pool.connection() as connection:
        row = connection.execute(
            """INSERT INTO orders (customer_email, item, quantity, total_cents, status)
               VALUES (%s, %s, %s, %s, 'pending') RETURNING id""",
            (email, item, quantity, total_cents),
        ).fetchone()
    return row[0]


def set_status(order_id: int, status: str) -> None:
    with pool.connection() as connection:
        connection.execute(
            "UPDATE orders SET status = %s WHERE id = %s", (status, order_id)
        )
