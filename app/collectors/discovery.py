import ipaddress
import logging
from app.core.database import get_connection

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

PROVIDERS = ["aws", "azure", "on-premises"]
ENVIRONMENTS = ["production", "staging", "development"]
ASSET_TYPES = ["web-server", "database", "worker", "cache"]

def discover_assets(total=1000):
    with get_connection() as conn:
        run_id = conn.execute(
            """
            INSERT INTO discovery_runs (source, status)
            VALUES (%s, %s) RETURNING id
            """,
            ("simulated-enterprise", "running")
        ).fetchone()[0]
        conn.commit()

        try:
            with conn.transaction():
                for i in range(total):
                    provider = PROVIDERS[i % 3]
                    environment = ENVIRONMENTS[(i // 3) % 3]
                    asset_type = ASSET_TYPES[i % 4]
                    hostname = f"{provider}-{asset_type}-{i:04d}"
                    region = "lab-region-01"

                    network = ipaddress.ip_network(
                        f"10.20.{i // 250}.0/24"
                    )

                    address = str(
                        network.network_address + (i % 250) + 1
                    )

                    asset_id = conn.execute(
                        """
                        INSERT INTO infrastructure_assets
                        (hostname, provider, region,
                         asset_type, environment)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (hostname, provider, environment)
                        DO UPDATE SET updated_at = NOW()
                        RETURNING id
                        """,
                        (hostname, provider, region,
                         asset_type, environment)
                    ).fetchone()[0]

                    subnet_id = conn.execute(
                        """
                        INSERT INTO network_subnets
                        (name, cidr, environment, region)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (cidr, environment)
                        DO UPDATE SET name = EXCLUDED.name
                        RETURNING id
                        """,
                        (f"subnet-{i // 250}", str(network),
                         environment, region)
                    ).fetchone()[0]

                    conn.execute(
                        """
                        INSERT INTO ip_addresses
                        (address, asset_id, subnet_id)
                        SELECT %s, %s, %s
                        WHERE NOT EXISTS (
                            SELECT 1 FROM ip_addresses
                            WHERE asset_id = %s
                            AND address = %s
                        )
                        """,
                        (address, asset_id, subnet_id,
                         asset_id, address)
                    )

                    if (i + 1) % 100 == 0:
                        logging.info(
                            "Processed %s/%s assets", i + 1, total
                        )

                conn.execute(
                    """
                    UPDATE discovery_runs
                    SET status = 'completed',
                        records_discovered = %s,
                        completed_at = NOW()
                    WHERE id = %s
                    """,
                    (total, run_id)
                )

            logging.info("Discovery completed successfully")

        except Exception:
            conn.execute(
                """
                UPDATE discovery_runs
                SET status = 'failed',
                    records_failed = %s,
                    completed_at = NOW()
                WHERE id = %s
                """,
                (total, run_id)
            )
            conn.commit()
            logging.exception("Discovery failed")
            raise

if __name__ == "__main__":
    discover_assets()
