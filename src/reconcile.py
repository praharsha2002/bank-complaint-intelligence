"""CF-8/CF-9: cross-layer reconciliation (command-line entry point used by Airflow and CI).

Exits with an error if any check fails, so the Airflow task / CI job turns red.

Usage:  python src/reconcile.py --run-date 2026-12-20 [--skip-ingest-check]
"""
import argparse
import datetime as dt
import logging

from cfpb_pipeline import config
from cfpb_pipeline.logs import setup_logging
from cfpb_pipeline.reconcile import run_checks

log = logging.getLogger("reconcile")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-date", required=True, type=dt.date.fromisoformat)
    parser.add_argument("--skip-ingest-check", action="store_true",
                        help="CI has no daily ingest run, so skip that one check")
    args = parser.parse_args()
    setup_logging()
    with config.connect() as conn:
        results = run_checks(conn, args.run_date, include_ingest_check=not args.skip_ingest_check)
    failed = [r for r in results if not r.passed]
    if failed:
        raise SystemExit(f"{len(failed)} reconciliation check(s) failed: see audit.reconciliation")
    log.info("All %s reconciliation checks passed.", len(results))


if __name__ == "__main__":
    main()