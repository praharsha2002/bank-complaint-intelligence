"""CF-8: cross-layer reconciliation, run at the end of every pipeline run.

Checks that every layer agrees with the one it was built from, writes one row per check
to audit.reconciliation, and exits with an error if any check fails (so Airflow marks
the run as failed and the problem is visible the same day).

Usage:  python src/reconcile.py --run-date 2026-12-18
"""
import argparse
import datetime as dt
import logging
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

REPO = Path(__file__).resolve().parent.parent
load_dotenv(REPO / ".env")
log = logging.getLogger("reconcile")

# (check name, expected-value SQL, actual-value SQL)
CHECKS = [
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
    ("today's ingest run succeeded (1 = yes)",
     "SELECT 1",
     """SELECT count(*) FROM (
            SELECT status FROM audit.load_runs
            WHERE pipeline_step = 'daily_ingest' AND source LIKE %(run_date_like)s
            ORDER BY run_id DESC LIMIT 1) last_run
        WHERE status = 'success'"""),
]


def connect() -> psycopg.Connection:
    return psycopg.connect(host=os.getenv("WAREHOUSE_HOST", "localhost"),
                           port=os.getenv("WAREHOUSE_PORT", "5434"),
                           dbname=os.environ["WAREHOUSE_DB"], user=os.environ["WAREHOUSE_USER"],
                           password=os.environ["WAREHOUSE_PASSWORD"])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-date", required=True, type=dt.date.fromisoformat)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    params = {"run_date_like": f"%run_date={args.run_date.isoformat()}%"}

    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit.reconciliation (
                checked_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
                run_date    DATE        NOT NULL,
                check_name  TEXT        NOT NULL,
                expected    BIGINT,
                actual      BIGINT,
                passed      BOOLEAN     NOT NULL
            )""")
        failures = 0
        for name, expected_sql, actual_sql in CHECKS:
            expected = conn.execute(expected_sql, params).fetchone()[0]
            actual = conn.execute(actual_sql, params).fetchone()[0]
            passed = expected == actual
            failures += not passed
            conn.execute("""INSERT INTO audit.reconciliation (run_date, check_name, expected, actual, passed)
                            VALUES (%s, %s, %s, %s, %s)""", (args.run_date, name, expected, actual, passed))
            log.info("%s  %s  (expected %s, actual %s)", "PASS" if passed else "FAIL",
                     name, f"{expected:,}", f"{actual:,}")
    if failures:
        raise SystemExit(f"{failures} reconciliation check(s) failed: see audit.reconciliation")
    log.info("All %s reconciliation checks passed.", len(CHECKS))


if __name__ == "__main__":
    main()