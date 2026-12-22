# Decisions and open questions

Changes to the build plan. "Accepted" means Anoop has confirmed it, and it replaces
the matching part of the plan. New suggestions start as "Proposed"; the plan stands
until they are accepted.

## Blocking questions

| # | Question | Needed for | Answer |
|---|---|---|---|
| Q1 | What are the official requirements, rejection rules and 16-point scorecard? | M0 gate | |
| Q2 | When are the two discovery sessions, demo, live trial and timed test? | M0 gate | |
| Q3 | Which LLM provider and model, and what total budget? | M2 | |

## Changes to the plan

| # | Problem in the plan | Proposed change | Status |
|---|---|---|---|
| D1 | Config rollback can't fix a code regression, and other faults may have no valid fix | Allow rollback to a previous release (code and config). Define the correct action per fault | Accepted 2026-12-22 |
| D2 | Adding harder held-out cases after seeing results changes the test | Judge difficulty on dev only, by the end of M2, then freeze held-out | Accepted 2026-12-22 |
| D3 | The mentor's 8 blind cases must be held-out, but a script makes the split | Assign those 8 first, then split the other 52 into 20 dev and 32 held-out | Accepted 2026-12-22 |
| D4 | The mentor can't be timed on cases they designed | Use 8 different unseen cases, or have someone else design the blind ones | Accepted 2026-12-22 |
| D5 | Held-out labels are visible to Anoop and Claude Code while tuning | Keep them outside the repo until scoring | Accepted 2026-12-22 |
| D6 | "Unknown cause" cases need faults beyond the six types | Approve a few extra injectors for these cases only | Accepted 2026-12-22 |
| D7 | GitHub commits enrich deployments, but evals only use replay | Save commits in each case bundle | Accepted 2026-12-22 |
| D8 | Only log evidence has an ID format | Add IDs for metrics, deployments and config diffs | Accepted 2026-12-22 |
| D9 | "Evidence involves the blamed service" can't apply to false alarms | Define separate checks for `false_alarm` | Accepted 2026-12-22 |
| D10 | `logs.jsonl` can't hold plain-text lines and stay valid JSONL | Store raw logs as `logs.raw`, and cleaned ones as `logs.jsonl` with stable IDs | Accepted 2026-12-22 |
| D11 | Masking could hide a rotated credential | Show "changed" without the value | Accepted 2026-12-22 |
| D12 | A bad credential can also be a bad config | Write a labelling tie-break rule | Accepted 2026-12-22 |

## Cuts

| # | Cut | Status |
|---|---|---|
| C1 | Drop the RCAEval import and list it as a limitation | Accepted 2026-12-22 |
| C2 | Public site is replay-only; show the live shop in the video | Accepted 2026-12-22 |
| C3 | Keep the console to plain, working screens | Accepted 2026-12-22 |
| C4 | Script case variants from a few recorded runs per fault, and disclose it | Accepted 2026-12-22 |
