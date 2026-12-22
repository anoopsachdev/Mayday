# Mayday

An on-call incident investigator. When an alert fires, Mayday tests theories against
logs, metrics and recent deployments, names the likely root cause with evidence, and
proposes one fix that runs only after an engineer approves it.

**Status: Milestone 0, discovery. There is no application code yet.**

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

Not available yet. Goal: replay mode running in under 10 minutes.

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
- [Discovery notes template](docs/discovery/TEMPLATE.md)
- [Scorecard](docs/SCORECARD.md)

## Data

All customers, emails and phone numbers in this project are synthetic.
