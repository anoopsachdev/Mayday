"""Collects one service's logs and metrics, and saves them in the background.

Requests only add to lists in memory, so slow disk writes never slow a request.
"""

import json
import math
import os
import resource
import sys
import threading
import time
from pathlib import Path

from shop.common import store


def memory_mb() -> float:
    """Memory this process uses now. On macOS, only the peak is available."""
    statm = Path("/proc/self/statm")
    if statm.exists():
        pages = int(statm.read_text().split()[1])
        return pages * os.sysconf("SC_PAGE_SIZE") / 1_000_000
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak / 1_000_000 if sys.platform == "darwin" else peak / 1000


def p95(values: list[float]) -> float | None:
    """The value that 95% of requests were at or below. None if no requests."""
    if not values:
        return None
    return sorted(values)[math.ceil(len(values) * 0.95) - 1]


class Telemetry:
    def __init__(self, service: str, count_db_connections=lambda: 0):
        self.service = service
        self.count_db_connections = count_db_connections
        self.lock = threading.Lock()
        self.lines: list[str] = []
        self.latencies: list[float] = []
        self.errors = 0
        self.period_start = time.monotonic()
        self.stopping = threading.Event()
        self.thread: threading.Thread | None = None

    def log(self, level: str, message: str, **fields) -> None:
        entry = {"time": store.now(), "service": self.service, "level": level}
        line = json.dumps({**entry, "message": message, **fields})
        print(line, flush=True)
        with self.lock:
            self.lines.append(line)

    def record_request(self, latency_ms: float, failed: bool) -> None:
        with self.lock:
            self.latencies.append(latency_ms)
            self.errors += failed

    def save_logs(self) -> None:
        with self.lock:
            lines, self.lines = self.lines, []
        if not lines:
            return
        try:
            store.add_logs(self.service, lines)
        except Exception:
            # Put them back, so a locked database delays logs but never loses them.
            with self.lock:
                self.lines = lines + self.lines
            raise

    def save_metrics(self) -> None:
        with self.lock:
            latencies, self.latencies = self.latencies, []
            errors, self.errors = self.errors, 0
            start, self.period_start = self.period_start, time.monotonic()
        store.add_metrics(
            {
                "time": store.now(),
                "service": self.service,
                "seconds": round(time.monotonic() - start, 3),
                "requests": len(latencies),
                "errors": errors,
                "p95_latency_ms": p95(latencies),
                "memory_mb": round(memory_mb(), 1),
                "db_connections": self.count_db_connections(),
            }
        )

    def run(self) -> None:
        """Save logs every second and metrics every METRICS_INTERVAL_SECONDS."""
        interval = float(os.environ.get("METRICS_INTERVAL_SECONDS", "10"))
        next_metrics = time.monotonic() + interval
        while not self.stopping.wait(1):
            try:
                self.save_logs()
                if time.monotonic() >= next_metrics:
                    next_metrics += interval
                    self.save_metrics()
            except Exception as error:
                # Keep the thread alive: the next attempt may succeed.
                print(f"could not save telemetry: {error}", file=sys.stderr, flush=True)

    def start(self) -> None:
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self.stopping.set()
        if self.thread:
            self.thread.join()
        self.save_logs()
        self.save_metrics()
