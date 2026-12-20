import os
import logging
import psycopg
from psycopg_pool import ConnectionPool

logger = logging.getLogger("ipam-database")

def get_connection():
    return psycopg.connect(**connection_config())

def connection_config():
    return {
        "host": os.getenv("DB_HOST", "postgres"),
        "port": 5432,
        "dbname": os.environ["POSTGRES_DB"],
        "user": os.environ["POSTGRES_USER"],
        "password": os.environ["POSTGRES_PASSWORD"],
        "connect_timeout": 5
    }

def recover_pool(failed_pool):
    logger.warning(
        "pool_recovery_triggered worker_pid=%s pool_stats=%s",
        os.getpid(),
        failed_pool.get_stats()
    )

    failed_pool.resize(
        min_size=2,
        max_size=10
    )

pool = ConnectionPool(
    kwargs=connection_config(),
    min_size=2,
    max_size=10,
    timeout=10,
    reconnect_timeout=15,
    reconnect_failed=recover_pool,
    check=ConnectionPool.check_connection,
    open=False
)
