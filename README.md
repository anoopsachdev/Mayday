# Mayday

An on-call incident investigator. When an alert fires, Mayday tests theories against
logs, metrics and recent deployments, names the likely root cause with evidence, and
proposes one fix that runs only after an engineer approves it.

**Status: Milestone 1, in progress. The demo shop and its faults are built. The cases
and investigator are not. Mentor discovery sessions are still to be held.**

## Results

| Version | What it is | Correct diagnosis (held-out) |
|---|---|---|
| B0 | Rules only | NOT MEASURED |
| V1 | One LLM call | NOT MEASURED |
| V2 | Agent with tools and evidence checks | NOT MEASURED |
| V3 | V2 after feedback and optimisation | NOT MEASURED |

Minutes from alert to correct root cause, without and with Mayday: NOT MEASURED.
This metric still has to be agreed with the mentor in discovery session 1.

## Run it locally

The investigator isn't built yet. Goal: replay mode running in under 10 minutes.

To run the demo shop you need Docker.

1. Copy `.env.example` to `.env` and fill in the three `POSTGRES_` values.
2. Start the shop:

   ```bash
   docker compose up --build --wait
   ```

3. Send it traffic, after installing the packages below. Every checkout should return 201:

   ```bash
   .venv/bin/python -m shop.traffic.run --rate 5 --seconds 30
   ```

4. Break it on purpose, one fault at a time, and check the symptoms. Leave out the last
   word to check every fault:

   ```bash
   METRICS_INTERVAL_SECONDS=2 docker compose up -d --wait
   ```

   ```bash
   .venv/bin/python -m faults.check slow_dependency
   ```

5. Stop it. The data is kept:

   ```bash
   docker compose down
   ```

To run the tests, which need neither Docker nor Postgres:

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
```

```bash
.venv/bin/pytest
```

## Repository layout

| Folder | Will contain |
|---|---|
| `shop/` | Demo shop: gateway, orders, payments, traffic script |
| `faults/` | One inject/reset file per fault type |
| `mayday/` | Agent, telemetry sources, approved actions, LLM client, API |
| `console/` | React console |
| `cases/` | Case bundles, without labels |
| `evals/` | Labels, scoring and results |
| `docs/` | Plan, decisions, discovery notes and reports |
| `tests/` | Tests |

## Documents

- [Build plan](docs/Mayday_Build_Plan.pdf)
- [Decisions and open questions](docs/DECISIONS.md)
- [Code walkthrough](docs/CODE_WALKTHROUGH.md)
- [Discovery notes template](docs/discovery/TEMPLATE.md)
- [Scorecard](docs/SCORECARD.md)

## Data

All customers, emails and phone numbers in this project are synthetic.
