"""Cross-layer reconciliation: every layer must agree with the one it was built from."""
import datetime as dt
import logging
from dataclasses import dataclass

import psycopg

log = logging.getLogger(__name__)

LAYER_CHECKS = [
    ("silver rows = fact rows",
     "SELECT count(*) FROM silver.complaints",
     "SELECT count(*) FROM marts.fact_complaints"),
    ("fact rows = gold mart total",
     "SELECT count(*) FROM marts.fact_complaints",
     "SELECT coalesce(sum(complaints), 0) FROM marts.mart_bank_monthly"),
    ("silver peer-bank rows = current snapshot rows",
     "SELECT count(*) FROM silver.complaints WHERE is_peer_bank",
     "SELECT count(*) FROM snapshots.snap_complaint_response WHERE dbt_valid_to IS NULL"),
    ("silver complaint IDs unique",
     "SELECT count(*) FROM silver.complaints",
     "SELECT count(DISTINCT complaint_id) FROM silver.complaints"),
]
INGEST_CHECK = (
    "today's ingest run succeeded (1 = yes)",
    "SELECT 1",
    """SELECT count(*) FROM (
           SELECT status FROM audit.load_runs
           WHERE pipeline_step = 'daily_ingest' AND source LIKE %(run_date_like)s
           ORDER BY run_id DESC LIMIT 1) last_run
       WHERE status = 'success'""",
)


@dataclass(frozen=True)
class CheckResult:
    name: str
    expected: int
    actual: int

    @property
    def passed(self) -> bool:
        return self.expected == self.actual


def run_checks(conn: psycopg.Connection, run_date: dt.date, include_ingest_check: bool = True) -> list[CheckResult]:
    checks = LAYER_CHECKS + ([INGEST_CHECK] if include_ingest_check else [])
    params = {"run_date_like": f"%run_date={run_date.isoformat()}%"}
    conn.execute("""CREATE TABLE IF NOT EXISTS audit.reconciliation (
                        checked_at TIMESTAMPTZ NOT NULL DEFAULT now(), run_date DATE NOT NULL,
                        check_name TEXT NOT NULL, expected BIGINT, actual BIGINT, passed BOOLEAN NOT NULL)""")
    results = []
    for name, expected_sql, actual_sql in checks:
        result = CheckResult(name, conn.execute(expected_sql, params).fetchone()[0],
                             conn.execute(actual_sql, params).fetchone()[0])
        conn.execute("""INSERT INTO audit.reconciliation (run_date, check_name, expected, actual, passed)
                        VALUES (%s, %s, %s, %s, %s)""",
                     (run_date, result.name, result.expected, result.actual, result.passed))
        log.info("%s  %s  (expected %s, actual %s)", "PASS" if result.passed else "FAIL",
                 result.name, f"{result.expected:,}", f"{result.actual:,}")
        results.append(result)
    return results