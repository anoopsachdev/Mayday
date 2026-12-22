# Case format, evidence and split

> DRAFT, 22 December 2026. Written before discovery session 1.

## Files in a case

| File | Contents |
|---|---|
| `alert.json` | service, symptom, start time |
| `logs.raw` | original messy lines, JSON and plain text mixed |
| `logs.jsonl` | cleaned lines, each with a stable ID |
| `metrics.csv` | one row per service per minute: request rate, error rate, p95 latency, memory, database connections |
| `deployments.json` | time, service, version, config diff, commit message |

- Logs and metrics cover 60 minutes before the alert and 10 minutes after.
- The first 30 minutes are the normal period used for comparison.
- Deployments go back 24 hours.
- Tools read the cleaned logs. `logs.raw` is kept to show the cleaning.

## Evidence IDs

| Evidence | Format | Example |
|---|---|---|
| Log line | `log:<number>` | `log:123` |
| Metric | `metric:<service>:<name>:<from>-<to>` | `metric:orders:p95_latency:1000-1010` |
| Release | `deploy:<service>:<version>` | `deploy:orders:v14` |
| Config change | `config:<service>:<version>:<key>` | `config:orders:v14:PAYMENTS_URL` |
| Dependency | `dep:<from>:<to>` | `dep:orders:payments` |

Every tool result includes the IDs for what it returned. An ID counts as valid only if a
tool returned it **during this investigation**.

Secrets in config changes appear as `changed` or `unchanged`, never as values (D11).

## Evidence checks by status

| Status | Must have | If not |
|---|---|---|
| `diagnosed` | All IDs valid; at least one about the blamed service; at least one other theory tested | `unsure` |
| `false_alarm` | All IDs valid; a metric showing the alerted service is normal; at least one fault theory ruled out | `unsure` |
| `unsure` | Nothing more. Invalid IDs are removed and logged | |

## Making the cases

1. Record real runs of the shop with a fault injected.
2. Make variants by script: shift the times, change traffic and noise, and swap the
   misleading clue. Never edit the lines that prove the cause.
3. **Never use one recording for both dev and held-out.** Otherwise held-out cases are
   near copies of dev cases and the scores mean little.

Minimum recordings: 3 per fault (1 dev, 2 held-out), and 1 for each false alarm and
unknown cause. That is 18 + 12 = 30 recordings, minus any the blind designer makes.

## Split

| Group | Faults | False alarms | Unknown | Total |
|---|---|---|---|---|
| Dev | 16 | 2 | 2 | 20 |
| Held-out, made by us | 26 | 3 | 3 | 32 |
| Held-out, blind | 6 | 1 | 1 | 8 |
| **Total** | **48** | **6** | **6** | **60** |

- The blind designer makes one case per fault type, one false alarm and one unknown. We
  know that mix, but not which case is which.
- Of the 7 cases we make per fault type, dev gets 3 for four types and 2 for the other
  two. A script with a fixed seed chooses.
- The blind designer can't also be the person timed in the before-and-after test (D4).

## Keeping the answers hidden

- Dev labels are in `evals/labels/`. Held-out labels stay in a folder outside the repo
  until scoring. The blind designer keeps theirs until then.
- Case numbers are shuffled, so a number says nothing about the fault.
- A test checks that no case file contains a fault type name or the word "inject".
- **Honest limit:** Anoop builds 32 of the held-out cases, so only the 8 blind ones are
  truly unseen. Report their score separately.
