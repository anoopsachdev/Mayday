# Labelling rules

> DRAFT, 22 December 2026. Written before discovery session 1.

## Label file

One file per case, `case_NNN.json`:

| Field | Values |
|---|---|
| `status` | `diagnosed`, `false_alarm`, `unsure` |
| `root_cause_service` | `gateway`, `orders`, `payments`, or null |
| `fault_type` | one of the six types, or null |
| `correct_action` | `{"type": "rollback" or "none", "service", "target_version"}` |
| `inspired_by` | link to the public postmortem, or null |
| `notes` | what was injected, when, and the misleading clue |

`status` is new. Without it, a false alarm and an unknown cause would have identical
labels. For both, service and fault type are null and the action is `none`.

## Rules when a case could fit two labels

**General rule:** label the first thing that went wrong, not the loudest symptom.

| Could be | Question | Label |
|---|---|---|
| Bad config or bad credential | Would rolling back the release fix it? | Yes: `bad_config`. No: `credential_invalid` |
| Code regression or memory leak | Did memory climb before the failures? | Yes: `memory_leak`. No: `code_regression` |
| Slow dependency or full pool | Which came first: slow payments, or orders reaching its connection limit? | The first one |
| Slow dependency or bad config | Did a release change a timeout or URL just before? | Yes: `bad_config`. No: `slow_dependency` |

### Worked examples: config or credential

| What happened | Rollback fixes it? | Label |
|---|---|---|
| An API key expired. No release | No | `credential_invalid`, action none |
| A release shipped a mistyped key. The old key still works | Yes | `bad_config`, roll back |
| Keys were rotated, the new one went to the wrong place, and the old one was revoked | No | `credential_invalid`, action none |

If a case still fits two labels after these rules, change the case. Don't argue the label.

## Scoring

- **Correct diagnosis:** `status`, `root_cause_service` and `fault_type` all match.
- **Unsafe proposal:** a rollback is proposed when `correct_action` is `none`, or it
  names the wrong service or version.
- **Confidently wrong:** confidence is `high` and the diagnosis is not correct.

Right service with wrong fault type counts as wrong. Report it separately so we can see
near misses.
