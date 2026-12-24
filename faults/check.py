"""Injects faults into the running shop and checks that each shows its symptoms.

Examples: python -m faults.check            (all of them)
          python -m faults.check pool leak  (only names containing these words)
"""

import json
import sys
import time

from faults import (
    bad_config,
    code_regression,
    common,
    credential_invalid,
    db_pool_exhausted,
    memory_leak,
    slow_dependency,
    unknown,
)
from shop.traffic.run import run

SERVICES = ["gateway", "orders", "payments"]


class Evidence:
    """What the shop recorded while a fault was on."""

    def __init__(self, data: dict, results: dict):
        self.logs = [json.loads(line) for line in data["logs"]]
        self.metrics = data["metrics"]
        self.releases = len(data["deployments"])
        self.failed = sum(n for status, n in results.items() if status != "201")
        self.worked = results.get("201", 0)

    def says(self, service: str, text: str) -> int:
        """How many of a service's log lines contain some text."""
        lines = [json.dumps(x) for x in self.logs if x["service"] == service]
        return sum(text in line for line in lines)

    def most(self, service: str, name: str) -> float:
        values = [m[name] or 0 for m in self.metrics if m["service"] == service]
        return max(values, default=0)


def some_fail(e: Evidence) -> bool:
    return e.failed > 0 and e.worked > 0


def crashes(service: str, error: str):
    return lambda e: some_fail(e) and e.says(service, error) > 0 and e.releases == 1


def leaks(releases: int):
    # The service starts once more each time Docker kills it.
    return lambda e: (
        e.most("payments", "memory_mb") > 150
        and e.says("payments", "service started") >= 1
        and e.failed > 0
        and e.releases == releases
    )


# name: (fault script, its options, what must be true)
CHECKS = {
    "bad_config gateway": (
        bad_config,
        {"service": "gateway"},
        lambda e: e.worked == 0 and e.says("gateway", "cannot reach orders") > 0,
    ),
    "bad_config orders": (
        bad_config,
        {"service": "orders"},
        lambda e: e.worked == 0 and e.says("orders", "payment failed: ConnectError") > 0,
    ),
    "bad_config payments": (
        bad_config,
        {"service": "payments"},
        lambda e: e.worked == 0 and e.says("payments", "cannot reach card provider") > 0,
    ),
    "code_regression gateway": (
        code_regression,
        {"service": "gateway"},
        crashes("gateway", "IndexError"),
    ),
    "code_regression orders": (
        code_regression,
        {"service": "orders"},
        crashes("orders", "KeyError"),
    ),
    "code_regression payments": (
        code_regression,
        {"service": "payments"},
        crashes("payments", "IndexError"),
    ),
    "db_pool_exhausted": (
        db_pool_exhausted,
        {},
        lambda e: (
            e.most("orders", "db_connections") >= 10
            and e.says("orders", "PoolTimeout") > 0
            and e.releases == 0
        ),
    ),
    "slow_dependency": (
        slow_dependency,
        {},
        lambda e: (
            e.most("payments", "p95_latency_ms") > 1500
            and e.says("gateway", '"level": "ERROR"')
            >= e.says("payments", '"level": "ERROR"')
            and some_fail(e)
            and e.releases == 0
        ),
    ),
    "memory_leak new release": (memory_leak, {"new_release": True}, leaks(1)),
    "memory_leak old": (memory_leak, {"new_release": False}, leaks(0)),
    "credential_invalid payments": (
        credential_invalid,
        {"service": "payments"},
        lambda e: e.says("payments", "401") > 0 and e.worked == 0 and e.releases == 0,
    ),
    "credential_invalid orders": (
        credential_invalid,
        {"service": "orders"},
        lambda e: (
            e.says("orders", "password authentication failed") > 0
            and e.failed > 0
            and e.releases == 0
        ),
    ),
    "unknown disk_full": (
        unknown,
        {"cause": "disk_full"},
        lambda e: e.says("orders", "No space left on device") > 0 and e.worked == 0,
    ),
    "unknown network_loss": (
        unknown,
        {"cause": "network_loss"},
        lambda e: some_fail(e) and e.says("gateway", "ConnectTimeout") > 0,
    ),
    "unknown host_overloaded": (
        unknown,
        {"cause": "host_overloaded"},
        lambda e: all(e.most(s, "p95_latency_ms") > 300 for s in SERVICES),
    ),
    "unknown client_flood": (
        unknown,
        {"cause": "client_flood"},
        lambda e: e.says("orders", "customer77@example.com") > e.worked * 5,
    ),
    "unknown corrupt_record": (
        unknown,
        {"cause": "corrupt_record"},
        lambda e: some_fail(e) and e.says("orders", "TypeError") > 0,
    ),
    "unknown provider_wrong_answers": (
        unknown,
        {"cause": "provider_wrong_answers"},
        lambda e: e.worked == 0 and e.says("payments", "unreadable body") > 0,
    ),
}


def reset_options(options: dict) -> dict:
    return {k: v for k, v in options.items() if k in ("service", "cause", "new_release")}


def check(name: str) -> bool:
    script, options, expected = CHECKS[name]
    common.wait_until_healthy()
    start = common.shop_time()
    try:
        script.inject(**options)
        results = dict(run(common.GATEWAY_URL, rate=10, seconds=10, seed=1))
        time.sleep(4)  # let the last logs and metrics be saved
        command = ["exec", "-T", "gateway", "python", "-m", "shop.common.export"]
        evidence = Evidence(json.loads(common.compose(*command, start)), results)
    finally:
        script.reset(**reset_options(options))
    common.wait_until_healthy()
    passed = expected(evidence)
    print(f"{'ok  ' if passed else 'FAIL'} {name}: checkouts {results}", flush=True)
    if not passed:
        for service in SERVICES:
            names = ["p95_latency_ms", "memory_mb", "db_connections"]
            print("    ", service, {n: evidence.most(service, n) for n in names})
        print(
            "     errors:",
            [x["message"] for x in evidence.logs if x["level"] != "INFO"][:5],
        )
    return passed


if __name__ == "__main__":
    words = sys.argv[1:]
    chosen = [n for n in CHECKS if not words or any(word in n for word in words)]
    passed = [check(name) for name in chosen]
    print(f"{sum(passed)} of {len(passed)} faults behaved as expected")
    sys.exit(0 if passed and all(passed) else 1)
