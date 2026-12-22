# Decisions and open questions

Changes to the build plan. "Proposed" means Claude suggested it and Anoop has not
confirmed it yet. Until then, the plan stands.

## Blocking questions

| # | Question | Needed for | Answer |
|---|---|---|---|
| Q1 | What are the official requirements, rejection rules and 16-point scorecard? | M0 gate | |
| Q2 | When are the two discovery sessions, demo, live trial and timed test? | M0 gate | |
| Q3 | Which LLM provider and model, and what total budget? | M2 | |

## Proposed changes

| # | Problem in the plan | Proposed change | Status |
|---|---|---|---|
| D1 | Config rollback can't fix a code regression, and other faults may have no valid fix | Allow rollback to a previous release (code and config). Define the correct action per fault | Proposed |
| D2 | Adding harder held-out cases after seeing results changes the test | Judge difficulty on dev only, by the end of M2, then freeze held-out | Proposed |
| D3 | The mentor's 8 blind cases must be held-out, but a script makes the split | Assign those 8 first, then split the other 52 into 20 dev and 32 held-out | Proposed |
| D4 | The mentor can't be timed on cases they designed | Use 8 different unseen cases, or have someone else design the blind ones | Proposed |
| D5 | Held-out labels are visible to Anoop and Claude Code while tuning | Keep them outside the repo until scoring | Proposed |
| D6 | "Unknown cause" cases need faults beyond the six types | Approve a few extra injectors for these cases only | Proposed |
| D7 | GitHub commits enrich deployments, but evals only use replay | Save commits in each case bundle | Proposed |
| D8 | Only log evidence has an ID format | Add IDs for metrics, deployments and config diffs | Proposed |
| D9 | "Evidence involves the blamed service" can't apply to false alarms | Define separate checks for `false_alarm` | Proposed |
| D10 | `logs.jsonl` can't hold plain-text lines and stay valid JSONL | Store raw logs as `logs.raw`, and cleaned ones as `logs.jsonl` with stable IDs | Proposed |
| D11 | Masking could hide a rotated credential | Show "changed" without the value | Proposed |
| D12 | A bad credential can also be a bad config | Write a labelling tie-break rule | Proposed |

## Proposed cuts

| # | Cut | Status |
|---|---|---|
| C1 | Drop the RCAEval import and list it as a limitation | Proposed |
| C2 | Public site is replay-only; show the live shop in the video | Proposed |
| C3 | Keep the console to plain, working screens | Proposed |
| C4 | Script case variants from a few recorded runs per fault, and disclose it | Proposed |
