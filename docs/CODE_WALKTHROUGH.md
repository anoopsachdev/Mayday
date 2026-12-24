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

## Faults (M1, in progress)

Each script in `faults/` has `inject()` and `reset()`. The six extra "unknown" causes are
together in `faults/unknown.py`. `faults/check.py` injects each one into the running shop,
sends 100 checkouts, and checks that the expected symptoms were recorded.

| How a fault is caused | Used for |
|---|---|
| A bad release: a new row with a wrong setting | `bad_config` |
| A new build number, plus a switch tied to that build | `code_regression`, some `memory_leak` cases |
| A switch only | `db_pool_exhausted`, `slow_dependency`, other leaks, payments' key, three unknown causes |
| A direct change in Postgres | orders' password, full disk, corrupt record |
| Extra traffic | client flood |

**Choices worth explaining**

- **Switches live in a separate file,** `data/switches/switches.json`, not in the
  telemetry store. Mayday reads the store, so a switch there would give away the answer.
- **A switch can be tied to a build.** Once that build is rolled back the fault stops, so
  a rollback really does fix a code regression.
- **The bugs are real code,** such as `pricing.total_v2`, so the stack traces are real too.
- **The memory leak is real.** Docker limits each service to 256 MB, then kills and
  restarts it. Logs from its last second are lost, as they could be in production.

**What is simulated**

- The card provider, the lost network requests and the overloaded host are delays or
  errors in our own code.
- The full disk is a Postgres trigger that raises the real "disk full" error. Its log line
  ends with a `CONTEXT` note that mentions the trigger. Remove that note when recording
  cases, because it is a giveaway.

**When running the checks,** run one copy of the shop at a time. Three copies at once
froze an 8 GB Mac for about 30 seconds, which showed up as false gaps and slow requests in
the metrics. Recorded cases must not contain freezes like that.
