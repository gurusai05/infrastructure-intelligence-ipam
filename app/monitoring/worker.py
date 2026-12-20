import json
import logging
import os
import signal
import threading
import time

from datetime import datetime, timezone
from app.core.database import pool
from app.services.incidents import reconcile_incidents
from prometheus_client import start_http_server
from app.observability.monitor_metrics import (
    SCAN_TOTAL,
    SCAN_FAILURES,
    SCAN_DURATION,
    LAST_SUCCESS,
    ACTIVE_INCIDENTS,
    CONSECUTIVE_FAILURES,
    SCAN_HEALTHY
)


SCAN_INTERVAL = max(
    1, int(os.getenv("MONITOR_INTERVAL", "30"))
)

MAX_RETRY_DELAY = 120

shutdown = threading.Event()

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s"
)

logger = logging.getLogger("ipam-monitor")


def log_event(event, level=logging.INFO, **details):
    logger.log(level, json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "level": logging.getLevelName(level),
        "service": "ipam-monitor",
        "event": event,
        **details
    }))


def handle_shutdown(signum, frame):
    shutdown.set()


def run_monitor():
    consecutive_failures = 0
    successful_scans = 0

    signal.signal(signal.SIGTERM, handle_shutdown)
    signal.signal(signal.SIGINT, handle_shutdown)

    log_event(
        "monitor_started",
        interval_seconds=SCAN_INTERVAL
    )

    try:
        start_http_server(9101, addr="0.0.0.0")
        pool.open()

        while not shutdown.is_set():
            started = time.monotonic()

            try:
                result = reconcile_incidents()

                SCAN_TOTAL.inc()
                SCAN_DURATION.observe(time.monotonic() - started)
                LAST_SUCCESS.set_to_current_time()
                ACTIVE_INCIDENTS.set(result["active_incidents"])
                CONSECUTIVE_FAILURES.set(0)
                SCAN_HEALTHY.set(1)

                successful_scans += 1
                consecutive_failures = 0

                log_event(
                    "scan_completed",
                    scan_number=successful_scans,
                    duration_ms=round(
                        (time.monotonic() - started) * 1000,
                        2
                    ),
                    active_incidents=result["active_incidents"],
                    newly_resolved=result["newly_resolved"]
                )

                delay = SCAN_INTERVAL

            except Exception as exc:
                consecutive_failures += 1

                SCAN_FAILURES.inc()
                CONSECUTIVE_FAILURES.set(consecutive_failures)
                SCAN_HEALTHY.set(0)

                delay = min(
                    MAX_RETRY_DELAY,
                    5 * (2 ** min(consecutive_failures - 1, 5))
                )

                log_event(
                    "scan_failed",
                    level=logging.ERROR,
                    error_type=type(exc).__name__,
                    consecutive_failures=consecutive_failures,
                    retry_in_seconds=delay
                )

            shutdown.wait(delay)

    finally:
        pool.close()

        log_event(
            "monitor_stopped",
            successful_scans=successful_scans
        )


if __name__ == "__main__":
    run_monitor()

