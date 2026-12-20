import time

from prometheus_client import (
    Counter,
    Histogram,
    CollectorRegistry,
    multiprocess,
    generate_latest,
    CONTENT_TYPE_LATEST
)

from starlette.responses import Response


HTTP_REQUESTS = Counter(
    "ipam_http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"]
)

HTTP_DURATION = Histogram(
    "ipam_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=(
        0.005, 0.01, 0.025, 0.05,
        0.1, 0.25, 0.5, 1.0,
        2.5, 5.0, 10.0
    )
)


async def metrics_middleware(request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)

    started = time.perf_counter()
    status = 500

    try:
        response = await call_next(request)
        status = response.status_code
        return response

    finally:
        route = request.scope.get("route")
        endpoint = getattr(route, "path", "unmatched")

        HTTP_REQUESTS.labels(
            method=request.method,
            endpoint=endpoint,
            status=str(status)
        ).inc()

        HTTP_DURATION.labels(
            method=request.method,
            endpoint=endpoint
        ).observe(time.perf_counter() - started)


def metrics_endpoint():
    registry = CollectorRegistry()
    multiprocess.MultiProcessCollector(registry)

    return Response(
        content=generate_latest(registry),
        headers={"Content-Type": CONTENT_TYPE_LATEST}
    )
