import asyncio
from contextlib import suppress
import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Query, HTTPException
from psycopg.rows import dict_row
from app.core.database import pool

async def maintain_pool():
    logger = logging.getLogger("ipam-api")

    while True:
        await asyncio.sleep(10)

        try:
            await asyncio.to_thread(pool.check)
        except Exception as exc:
            logger.warning(
                "pool_maintenance_failed worker_pid=%s error_type=%s",
                os.getpid(),
                type(exc).__name__
            )

@asynccontextmanager
async def lifespan(app: FastAPI):
    pool.open()
    maintenance_task = asyncio.create_task(maintain_pool())

    try:
        yield
    finally:
        maintenance_task.cancel()

        with suppress(asyncio.CancelledError):
            await maintenance_task

        await asyncio.to_thread(pool.close)

app = FastAPI(
    lifespan=lifespan,
    title="Infrastructure Intelligence Platform",
    description="Infrastructure inventory and IPAM REST API",
    version="1.0.0"
)

def fetch_all(query, params=()):
    with pool.connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()

@app.get("/")
def root():
    return {
        "service": "Infrastructure Intelligence Platform",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
def health():
    try:
        fetch_all("SELECT 1")
        return {"status": "healthy", "database": "connected"}
    except Exception as exc:
        logging.getLogger("ipam-api").error(
            "database_health_failed worker_pid=%s error_type=%s pool_stats=%s",
            os.getpid(),
            type(exc).__name__,
            pool.get_stats()
        )
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

@app.get("/api/v1/assets")
def assets(
    provider: str | None = None,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0)
):
    return fetch_all(
        """
        SELECT * FROM infrastructure_assets
        WHERE (%s::text IS NULL OR provider = %s)
        ORDER BY id
        LIMIT %s OFFSET %s
        """,
        (provider, provider, limit, offset)
    )

@app.get("/api/v1/assets/{asset_id}")
def asset_details(asset_id: int):
    records = fetch_all(
        "SELECT * FROM infrastructure_assets WHERE id = %s",
        (asset_id,)
    )
    if not records:
        raise HTTPException(404, "Asset not found")
    return records[0]

@app.get("/api/v1/ip-addresses")
def ip_addresses(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0)
):
    return fetch_all(
        """
        SELECT i.id, i.address::text AS address,
               a.hostname, a.provider,
               n.cidr::text AS subnet, i.status
        FROM ip_addresses i
        LEFT JOIN infrastructure_assets a ON i.asset_id = a.id
        LEFT JOIN network_subnets n ON i.subnet_id = n.id
        ORDER BY i.id
        LIMIT %s OFFSET %s
        """,
        (limit, offset)
    )

@app.get("/api/v1/subnets")
def subnets():
    return fetch_all(
        """
        SELECT id, name, cidr::text AS cidr,
               environment, region
        FROM network_subnets ORDER BY id
        """
    )

@app.get("/api/v1/discovery-runs")
def discovery_runs():
    return fetch_all(
        "SELECT * FROM discovery_runs ORDER BY id DESC"
    )

@app.get("/api/v1/summary")
def summary():
    return {
        "total_assets": fetch_all(
            "SELECT COUNT(*) AS total FROM infrastructure_assets"
        )[0]["total"],
        "total_ip_addresses": fetch_all(
            "SELECT COUNT(*) AS total FROM ip_addresses"
        )[0]["total"],
        "providers": fetch_all(
            """
            SELECT provider, COUNT(*) AS total
            FROM infrastructure_assets
            GROUP BY provider ORDER BY provider
            """
        )
    }


from app.validators.network import validate_network


@app.get("/api/v1/validation/network")
def network_validation():
    return validate_network()

from app.services.incidents import reconcile_incidents


@app.post("/api/v1/incidents/reconcile")
def run_incident_reconciliation():
    return reconcile_incidents()


@app.get("/api/v1/incidents")
def list_incidents(
    resolved: bool | None = None,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0)
):
    return fetch_all("""
        SELECT
            id,
            fingerprint,
            issue_type,
            severity,
            description,
            details,
            resolved,
            created_at,
            last_seen_at,
            resolved_at,
            occurrence_count
        FROM validation_events
        WHERE (%s::boolean IS NULL OR resolved = %s::boolean)
        ORDER BY created_at DESC, id DESC
        LIMIT %s OFFSET %s
    """, (resolved, resolved, limit, offset))

from app.observability.api_metrics import (
    metrics_middleware,
    metrics_endpoint
)

app.middleware("http")(metrics_middleware)

app.add_api_route(
    "/metrics",
    metrics_endpoint,
    methods=["GET"],
    include_in_schema=False
)


