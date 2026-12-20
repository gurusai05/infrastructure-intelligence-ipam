# Infrastructure Intelligence IPAM
## Performance Engineering Report

Date: December 16, 2026

### Objective

Improve API throughput, reduce request latency, and validate
reliability under concurrent workloads.

### Architecture Evolution

- V1: Original API with a single Uvicorn worker.
- V2: Introduced PostgreSQL connection pooling.
- V3: Scaled Uvicorn to four workers.
- V4: Scaled Uvicorn to eight workers.

### Test Environment

- Docker-based local infrastructure
- FastAPI and Uvicorn
- PostgreSQL
- ApacheBench
- 12 logical CPUs available to Docker
- 3.823 GiB Docker memory capacity
- Endpoint: /api/v1/summary

### Comparative Benchmark

Workload: 5,000 requests, concurrency of 100.

| Version | RPS | P95 (ms) | P99 (ms) | Failed |
|---------|-----|----------|----------|--------|
| V1 | 80.56 | 1432 | 1510 | 0 |
| V2 | 137.61 | 962 | 1056 | 0 |
| V3 | 423.62 | 409 | 550 | 0 |
| V4 | 1007.22 | 190 | 398 | 0 |

### Performance Improvements

- Throughput increased by approximately 12.5x.
- P95 latency decreased by 86.7%.
- Execution time decreased by 92%.
- No failed requests reported in comparative tests.

### Sustained Load Validation

- Total requests: 50,000
- Concurrency: 100
- Workers: 8
- Throughput: 1092.56 requests/sec
- Execution time: 45.764 seconds
- Median latency: 82 ms
- P95 latency: 179 ms
- P99 latency: 247 ms
- Maximum latency: 997 ms
- Failed requests: 0

### Engineering Findings

Connection pooling and multi-worker scaling improved observed
throughput and latency under the tested workloads.

Increasing worker count did not produce uniform improvements
at every concurrency level. At low concurrency, eight workers
showed higher tail latency than four workers.

Eight workers delivered the highest observed throughput
under the tested high-concurrency workloads.

### Architectural Decision

Retain eight Uvicorn workers as the current high-load
configuration, pending further resource utilization,
repeatability, and long-duration reliability testing.

### Limitations

- Benchmarks were conducted in a local Docker environment.
- Testing covered a single API endpoint.
- Results do not establish production capacity.
- The longest benchmark lasted approximately 46 seconds.
- Additional repeated tests are required to quantify variability.
- Database contention and resource saturation require further analysis.
- Mixed read/write workloads and failure recovery remain untested.
