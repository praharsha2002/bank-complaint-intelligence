"""CF-8/CF-9: daily incremental ingestion (command-line entry point used by Airflow).

extract (CFPB API -> bronze) -> clean (CF-3 SQL in DuckDB) -> upsert (silver.complaints) -> audit.
The logic lives in the cfpb_pipeline package so it can be unit-tested.

Usage:  python src/daily_ingest.py --run-date 2026-12-20 [--lookback-days 30] [--skip-download]
"""
import argparse
import datetime as dt
import logging

import duckdb

from cfpb_pipeline import config, ingest, transform, warehouse
from cfpb_pipeline.logs import setup_logging

log = logging.getLogger("daily_ingest")


def main() -> None:
    settings = config.get_settings()
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-date", required=True, type=dt.date.fromisoformat)
    parser.add_argument("--lookback-days", type=int, default=settings.lookback_days)
    parser.add_argument("--skip-download", action="store_true", help="re-process existing bronze files")
    args = parser.parse_args()
    setup_logging()

    audit = config.connect(settings, autocommit=True)    # audit rows survive a failed load
    run_id = warehouse.start_run(audit, "daily_ingest",
                                 f"CFPB API run_date={args.run_date} lookback={args.lookback_days}d")
    try:
        run_dir = ingest.bronze_dir(config.BRONZE_DIR, args.run_date)
        if not args.skip_download:
            log.info("Run %s: extracting %s days ending %s", run_id, args.lookback_days + 1, args.run_date)
            ingest.extract(settings.api_url, config.BRONZE_DIR, args.run_date, args.lookback_days)
        files = sorted(run_dir.glob("*.csv"))
        if not files:
            raise RuntimeError(f"No bronze files in {run_dir}")

        duck = duckdb.connect()
        duck.execute(f"""CREATE TABLE bronze AS SELECT * FROM read_csv({[f.as_posix() for f in files]},
                         header=true, all_varchar=true, union_by_name=true,
                         delim=',', quote='"', escape='"', max_line_size=10000000)""")
        bronze_rows = duck.execute("SELECT count(*) FROM bronze").fetchone()[0]
        delta_rows = transform.clean(duck, "bronze", settings.window_start, args.run_date.isoformat())
        log.info("Bronze rows: %s, clean delta rows: %s", f"{bronze_rows:,}", f"{delta_rows:,}")

        with config.connect(settings) as conn:            # one transaction for the upsert
            inserted, updated = warehouse.upsert_delta(duck, conn, run_id)
        unchanged = delta_rows - inserted - updated
        log.info("Upsert: %s inserted, %s updated, %s unchanged", f"{inserted:,}", f"{updated:,}", f"{unchanged:,}")
        warehouse.finish_run(audit, run_id, "success", delta_rows, inserted + updated,
                             f"bronze={bronze_rows} inserted={inserted} updated={updated} unchanged={unchanged}")
    except Exception as err:
        warehouse.finish_run(audit, run_id, "failed", error=str(err)[:500])
        log.exception("Run %s failed", run_id)
        raise SystemExit(1)
    finally:
        audit.close()


if __name__ == "__main__":
    main()