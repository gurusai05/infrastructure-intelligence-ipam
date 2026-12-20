from prometheus_client import Counter, Gauge, Histogram

SCAN_TOTAL = Counter(
    "ipam_monitor_scans_total",
    "Total successful monitoring scans"
)

SCAN_FAILURES = Counter(
    "ipam_monitor_failures_total",
    "Total failed monitoring scans"
)

SCAN_DURATION = Histogram(
    "ipam_monitor_scan_duration_seconds",
    "Successful monitoring scan duration in seconds",
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1,
             0.25, 0.5, 1, 2.5, 5, 10, 30)
)

LAST_SUCCESS = Gauge(
    "ipam_monitor_last_success_timestamp_seconds",
    "Unix timestamp of last successful scan"
)

ACTIVE_INCIDENTS = Gauge(
    "ipam_active_incidents",
    "Active incidents observed during last successful scan"
)

CONSECUTIVE_FAILURES = Gauge(
    "ipam_monitor_consecutive_failures",
    "Current consecutive monitoring failures"
)

SCAN_HEALTHY = Gauge(
    "ipam_monitor_scan_healthy",
    "Whether the latest monitoring scan succeeded"
)
