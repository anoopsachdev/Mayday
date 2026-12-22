# Code walkthrough

## Demo shop (M1, in progress)

**One checkout:** the gateway receives `POST /checkout` and creates a request ID. It calls
orders, which works out the price, saves the order in Postgres and calls payments. The
same ID appears in all three services' logs, so one request can be traced.

| File | What it does |
|---|---|
| `shop/common/store.py` | Reads and writes the SQLite telemetry store: logs, metrics, releases |
| `shop/common/telemetry.py` | Collects logs and request times in memory; a background thread saves them |
| `shop/common/service.py` | Wraps every request with timing, logging and crash handling |
| `shop/gateway/app.py` | Passes checkouts to orders and turns failures into 502 or 504 |
| `shop/orders/app.py`, `db.py` | Prices and saves the order, then asks payments to charge |
| `shop/payments/app.py` | Charges through a simulated card provider |
| `shop/traffic/run.py` | Sends made-up checkouts at a steady rate |

**Choices worth explaining**

- **A release is a row in the store.** Each service reads its newest release on every
  request, so a bad release or a rollback takes effect at once, without a restart. This is
  a simulation of deploying, not real deployment.
- **Orders holds no database connection while waiting for payments.** Otherwise slow
  payments would also use up the connection pool, and two fault types would look alike.
- **Logs are put back if saving fails,** so a locked database delays them but doesn't
  lose them. Metrics for that period would be lost.
- **Only 5xx replies count as errors.** An unknown item is the customer's mistake.
