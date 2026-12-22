# Fault and case specs

> DRAFT, 22 December 2026. Written before discovery session 1. The mentor's answers may
> change it. Nothing here is built.

Requests flow gateway -> orders -> payments. Only orders uses Postgres. Payments calls a
card provider, which is simulated by a function inside payments, not a fourth service.

"Rollback" means returning a service to its previous healthy release, code and config
together (D1).

## The six faults

### 1. `bad_config`
- **Inject:** release a service with one wrong setting, such as a wrong URL for the next
  service.
- **Real evidence:** errors start right after the release; the config diff shows the
  changed setting; logs show failed calls to the wrong address.
- **Misleading clue:** a harmless release to another service a few minutes later.
- **Correct action:** roll back the service with the wrong setting.
- **Note:** the plan's example, a wrong payments URL, belongs to **orders**, because
  orders calls payments. The gateway only shows the errors.

### 2. `code_regression`
- **Inject:** release a version that fails for some requests only, such as orders with a
  discount code.
- **Real evidence:** one exception type, starting at the release, only on matching
  requests; no config change in the diff.
- **Misleading clue:** older warnings that look similar but began before the release.
- **Correct action:** roll back that service.

### 3. `db_pool_exhausted`
- **Inject:** a background report job in orders holds database connections and doesn't
  return them. No release is involved.
- **Real evidence:** orders' connections climb to the limit, then latency rises, then
  "timed out waiting for a connection" appears.
- **Misleading clue:** traffic is high but within the range handled earlier.
- **Correct action:** none. Escalate with the finding.

### 4. `slow_dependency`
- **Inject:** the simulated card provider responds slowly, so payments is slow.
- **Real evidence:** payments' latency rises first, then orders', then the gateway's.
- **Misleading clue:** the gateway logs the most errors, because it times out.
- **Correct action:** none. Blame payments, the closest of our services to the fault.

### 5. `memory_leak`
- **Inject:** a service keeps data in memory on each request until it is restarted.
- **Real evidence:** memory climbs steadily, drops at each restart, then climbs again.
- **Misleading clue:** errors stop for a while after each restart.
- **Correct action:** roll back if the leaking release and a healthy earlier one are both
  listed. Otherwise none.

### 6. `credential_invalid`
- **Inject:** a password or API key expires, or is changed at its source.
- **Real evidence:** authorisation errors start suddenly; no matching release, or a
  release that can't fix it if undone.
- **Misleading clue:** a recent, innocent code release.
- **Correct action:** none. A rollback would not bring back a valid credential.

## Which service is at fault

Changing the service stops the agent from learning "this fault always means orders".

| Fault | gateway | orders | payments | Total | Rollback is correct |
|---|---|---|---|---|---|
| `bad_config` | 3 | 3 | 2 | 8 | 8 |
| `code_regression` | 2 | 4 | 2 | 8 | 8 |
| `db_pool_exhausted` | 0 | 8 | 0 | 8 | 0 |
| `slow_dependency` | 0 | 0 | 8 | 8 | 0 |
| `memory_leak` | 2 | 3 | 3 | 8 | 4 |
| `credential_invalid` | 0 | 3 | 5 | 8 | 0 |
| **Total** | **7** | **21** | **20** | **48** | **20** |

Known weakness: `db_pool_exhausted` is always orders and `slow_dependency` is always
payments, because of the shop's design. List this under limitations.

## False alarms (6 cases, status `false_alarm`)

| # | Why the alert fired | Why it is healthy |
|---|---|---|
| F1 | Error rate crossed a very tight threshold for one minute | It returned to normal by itself |
| F2 | Traffic jumped during a sale | Errors and latency stayed normal |
| F3 | Memory rose during a scheduled job | It fell when the job finished |
| F4 | Missing metrics were read as zero traffic | Logs show requests succeeding |
| F5 | Log lines were delivered twice, doubling the error count | The true error rate is normal |
| F6 | A normal release caused a short restart | The service recovered within a minute |

## Unknown causes (6 cases, status `unsure`): NEEDS APPROVAL

Rule 9 says to ask before adding fault types. These are used for these six cases only.

| # | Cause | What it could be mistaken for |
|---|---|---|
| U1 | Postgres disk is full, so writes fail but reads work | `db_pool_exhausted` |
| U2 | Random network loss between gateway and orders | `slow_dependency` |
| U3 | The host is overloaded, slowing all three services at once | `slow_dependency` |
| U4 | One client floods the shop with requests | `db_pool_exhausted` |
| U5 | One corrupt database record breaks some orders | `code_regression` |
| U6 | The card provider returns wrong answers quickly | `credential_invalid` |

The agent's prompt may say that some causes fall outside the six types. It must never
list these six, or the misleading clues above.

## Is the test hard enough?

B0 blames the latest release. By design, 24 of the 48 fault cases (types 3, 4 and 6) have
no guilty release. If B0 still matches V2 on dev, make the cases harder before the
held-out set is frozen at the end of M2.
