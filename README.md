# Infrastructure Intelligence IPAM

A containerized infrastructure inventory and observability platform designed to explore reliable, high-performance backend systems.

## Technical Stack

Python | FastAPI | PostgreSQL | Docker | Uvicorn |
Prometheus | Alertmanager | ApacheBench

## Architecture

- Infrastructure discovery and asset inventory
- IP address management and network validation
- REST APIs backed by PostgreSQL
- Database connection pooling
- Multi-worker API execution
- Infrastructure monitoring and incident lifecycle management

## Performance Engineering

| Configuration | Requests/sec | P95 latency |
|---|---:|---:|
| Single worker | 80.56 | 1432 ms |
| Connection pooling | 137.61 | 962 ms |
| Four workers | 423.62 | 409 ms |
| Eight workers | 1007.22 | 190 ms |

Throughput improved approximately 12.5x under the
5,000-request, 100-concurrency comparative workload.

### Sustained Load Test

- Requests: 50,000
- Concurrent clients: 100
- Throughput: 1092.56 requests/sec
- P95 latency: 179 ms
- Failed requests: 0

## Running the Project

Copy `.env.example` to `.env` and configure local database credentials.

Start PostgreSQL using `docker compose up -d postgres`.

Build the application image using `docker build -t ipam-local .`.

The Dockerfile defaults to the discovery collector. Running
the API requires overriding the container command with Uvicorn
and configuring the database connection.

## Evidence and Documentation

- [Performance engineering report](docs/performance-engineering.md)
- [Raw benchmark results](evidence/ipam-api-v4-20261216-135219)
- [Alert lifecycle evidence](evidence/reliability/alert-lifecycle.txt)
- [Benchmark script](scripts/benchmark.ps1)
- [Database schema](database/schema.sql)
- [Grafana dashboard](dashboard/ipam-sre-operations.json)

## Reproducing Benchmarks

With the API container running on the project's Docker network,
execute `.\scripts\benchmark.ps1 -Container ipam-api-v4`.

## Limitations

Results were measured in a local Docker environment using
synthetic workloads against a single API endpoint.
They do not establish production capacity.

The Compose file currently provisions PostgreSQL only.

## Author

Gurusai Krishna Prasad Kanagala
