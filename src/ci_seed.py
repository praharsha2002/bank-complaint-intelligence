"""CF-9: seed an empty warehouse (GitHub Actions) with the committed sample of raw complaints.

Runs the same cleaning code as the daily pipeline on tests/fixtures/raw_sample.csv, creates
silver.complaints and loads it, so dbt and reconciliation can run end to end in CI.

Usage:  python src/ci_seed.py tests/fixtures/raw_sample.csv
"""
import logging
import sys

import duckdb

from cfpb_pipeline import config, transform, warehouse
from cfpb_pipeline.logs import setup_logging

log = logging.getLogger("ci_seed")


def main(sample_csv: str) -> None:
    setup_logging()
    settings = config.get_settings()
    duck = duckdb.connect()
    duck.execute(f"CREATE TABLE raw AS SELECT * FROM read_csv('{sample_csv}', header=true, all_varchar=true)")
    rows = transform.clean(duck, "raw", settings.window_start, "2099-12-31")
    with config.connect(settings, autocommit=True) as audit:
        run_id = warehouse.start_run(audit, "ci_seed", sample_csv)
        with config.connect(settings) as conn:
            warehouse.create_silver(duck, conn, run_id)
            inserted, updated = warehouse.upsert_delta(duck, conn, run_id)
        warehouse.finish_run(audit, run_id, "success", rows, inserted + updated)
    log.info("Seeded silver.complaints: %s clean rows, %s inserted", f"{rows:,}", f"{inserted:,}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "tests/fixtures/raw_sample.csv")