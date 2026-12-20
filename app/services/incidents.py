import hashlib
import json

from psycopg.types.json import Jsonb
from app.core.database import pool
from app.validators.network import VALIDATION_QUERIES


def generate_fingerprint(issue_type, issue):
    if issue_type == "duplicate_ip":
        identity = [
            issue["subnet_id"],
            issue["ip_address"]
        ]
    elif issue_type == "subnet_overlap":
        identity = sorted([
            issue["subnet_1"],
            issue["subnet_2"]
        ])
    elif issue_type == "invalid_ip_assignment":
        identity = [issue["ip_id"]]
    else:
        raise ValueError(f"Unknown issue type: {issue_type}")

    payload = json.dumps(
        [issue_type, identity],
        sort_keys=True
    )

    return hashlib.sha256(payload.encode()).hexdigest()


def reconcile_incidents():
    active_fingerprints = []
    detected = 0

    with pool.connection() as conn:
        with conn.transaction():
            with conn.cursor() as cursor:

                cursor.execute(
                    "SELECT pg_advisory_xact_lock(20261216)"
                )


                from psycopg.rows import dict_row

                with conn.cursor(row_factory=dict_row) as scan:
                    for issue_type, config in VALIDATION_QUERIES.items():
                        scan.execute(config["query"])
                        issues = scan.fetchall()

                        for issue in issues:
                            fingerprint = generate_fingerprint(
                                issue_type, issue
                            )

                            active_fingerprints.append(fingerprint)
                            detected += 1

                            cursor.execute("""
                                INSERT INTO validation_events (
                                    fingerprint,
                                    issue_type,
                                    severity,
                                    description,
                                    details
                                )
                                VALUES (%s, %s, %s, %s, %s)
                                ON CONFLICT (fingerprint)
                                WHERE resolved = FALSE
                                DO UPDATE SET
                                    last_seen_at = NOW(),
                                    occurrence_count =
                                        validation_events.occurrence_count + 1,
                                    details = EXCLUDED.details,
                                    severity = EXCLUDED.severity,
                                    description = EXCLUDED.description
                            """, (
                                fingerprint,
                                issue_type,
                                config["severity"],
                                f"{issue_type}: {issue}",
                                Jsonb(issue)
                            ))

                cursor.execute("""
                    UPDATE validation_events
                    SET resolved = TRUE,
                        resolved_at = NOW()
                    WHERE resolved = FALSE
                      AND issue_type = ANY(%s::text[])
                      AND NOT (
                          fingerprint = ANY(%s::text[])
                      )
                """, (
                    list(VALIDATION_QUERIES),
                    active_fingerprints
                ))

                resolved_count = cursor.rowcount

    return {
        "status": "completed",
        "active_incidents": detected,
        "newly_resolved": resolved_count
    }

