from psycopg.rows import dict_row
from app.core.database import pool


VALIDATION_QUERIES = {
    "duplicate_ip": {
        "severity": "critical",
        "query": """
            SELECT subnet_id,
                   host(address) AS ip_address,
                   COUNT(*) AS occurrences
            FROM ip_addresses
            GROUP BY subnet_id, host(address)
            HAVING COUNT(*) > 1
        """
    },
    "subnet_overlap": {
        "severity": "high",
        "query": """
            SELECT a.id AS subnet_1,
                   a.cidr::text AS cidr_1,
                   b.id AS subnet_2,
                   b.cidr::text AS cidr_2,
                   a.environment,
                   a.region
            FROM network_subnets a
            JOIN network_subnets b
                ON a.id < b.id
                AND a.environment = b.environment
                AND a.region IS NOT DISTINCT FROM b.region
                AND a.cidr && b.cidr
        """
    },
    "invalid_ip_assignment": {
        "severity": "high",
        "query": """
            SELECT i.id AS ip_id,
                   host(i.address) AS ip_address,
                   n.cidr::text AS assigned_subnet
            FROM ip_addresses i
            LEFT JOIN network_subnets n
                ON i.subnet_id = n.id
            WHERE n.id IS NULL
               OR NOT (host(i.address)::inet <<= n.cidr)
        """
    }
}


def validate_network():
    results = []

    with pool.connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:
            for issue_type, config in VALIDATION_QUERIES.items():
                cursor.execute(config["query"])
                issues = cursor.fetchall()

                results.append({
                    "check": issue_type,
                    "severity": config["severity"],
                    "status": "failed" if issues else "passed",
                    "issue_count": len(issues),
                    "issues": issues
                })

    total_issues = sum(
        result["issue_count"] for result in results
    )

    return {
        "status": "healthy" if total_issues == 0 else "issues_detected",
        "checks_performed": len(results),
        "total_issues": total_issues,
        "results": results
    }
