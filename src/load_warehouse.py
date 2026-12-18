"""CF-6: load the clean CF-3 Parquet file into PostgreSQL (silver.complaints).

How it works (and why):
  * DuckDB streams the Parquet file in batches of 200,000 rows, so memory stays small.
  * Each batch is turned into CSV text in memory and sent with PostgreSQL COPY,
    the fastest way to bulk-load Postgres (far faster than INSERT).
  * Rows go into a NEW table (silver.complaints_new). Only when the row counts
    reconcile is it swapped in for the old table, inside one transaction:
    readers never see a half-loaded table, and a failed run changes nothing.
    Running it twice gives the same result (idempotent).
  * Every run is recorded in audit.load_runs (rows, status, duration, error).

Reads:   data/clean/complaints_clean.parquet (CF-3), .env (connection settings)
Writes:  silver.complaints, audit.load_runs

Usage:   python src/load_warehouse.py                 (all 17.7M complaints)
         python src/load_warehouse.py --scope non-bureau   (smaller: excludes credit bureaus)
"""
import argparse
import io
import os
import time
from pathlib import Path

import duckdb
import psycopg
import pyarrow.csv as pacsv
from dotenv import load_dotenv

REPO = Path(__file__).resolve().parent.parent
PARQUET = REPO / "data" / "clean" / "complaints_clean.parquet"
BATCH_ROWS = 200_000

# DuckDB type -> PostgreSQL type
PG_TYPES = {"BIGINT": "BIGINT", "INTEGER": "INTEGER", "DATE": "DATE",
            "BOOLEAN": "BOOLEAN", "VARCHAR": "TEXT", "DOUBLE": "DOUBLE PRECISION"}


def connect() -> psycopg.Connection:
    load_dotenv(REPO / ".env")
    return psycopg.connect(
        host=os.getenv("WAREHOUSE_HOST", "localhost"),
        port=os.getenv("WAREHOUSE_PORT", "5434"),
        dbname=os.environ["WAREHOUSE_DB"],
        user=os.environ["WAREHOUSE_USER"],
        password=os.environ["WAREHOUSE_PASSWORD"],
    )


def start_run(audit, source: str) -> int:
    row = audit.execute(
        """INSERT INTO audit.load_runs (pipeline_step, target_table, source, started_at, status)
           VALUES ('load_warehouse', 'silver.complaints', %s, now(), 'running') RETURNING run_id""",
        (source,)).fetchone()
    return row[0]


def finish_run(audit, run_id: int, status: str, rows_source=None, rows_loaded=None, error=None) -> None:
    audit.execute(
        """UPDATE audit.load_runs
           SET finished_at = now(), status = %s, rows_source = %s, rows_loaded = %s, error_message = %s,
               duration_seconds = round(extract(epoch FROM now() - started_at)::numeric, 1)
           WHERE run_id = %s""",
        (status, rows_source, rows_loaded, error, run_id))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scope", choices=["all", "non-bureau"], default="all")
    args = parser.parse_args()
    where = "" if args.scope == "all" else "WHERE NOT is_credit_bureau"

    duck = duckdb.connect()
    source_sql = f"SELECT * FROM read_parquet('{PARQUET.as_posix()}') {where}"
    rows_source = duck.execute(f"SELECT count(*) FROM ({source_sql})").fetchone()[0]
    schema = duck.execute(f"DESCRIBE {source_sql}").fetchall()
    columns = [name for name, *_ in schema]
    column_ddl = ",\n    ".join(f"{name} {PG_TYPES[dtype]}" for name, dtype, *_ in schema)

    # A separate autocommit connection for the audit log: its rows are saved
    # even if the main load fails and is rolled back.
    audit = connect()
    audit.autocommit = True
    run_id = start_run(audit, f"{PARQUET.name} (scope={args.scope})")
    print(f"Run {run_id}: loading {rows_source:,} rows into silver.complaints ...")
    t0 = time.time()

    try:
        with connect() as conn:            # one transaction: commits at the end, rolls back on error
            conn.execute("DROP TABLE IF EXISTS silver.complaints_new")
            conn.execute(f"""
                CREATE TABLE silver.complaints_new (
                    {column_ddl},
                    load_run_id BIGINT NOT NULL DEFAULT {run_id},
                    loaded_at   TIMESTAMPTZ NOT NULL DEFAULT now()
                )""")

            loaded = 0
            reader = duck.sql(source_sql).to_arrow_reader(BATCH_ROWS)
            with conn.cursor().copy(
                    f"COPY silver.complaints_new ({', '.join(columns)}) FROM STDIN WITH (FORMAT csv)") as copy:
                for batch in reader:
                    buffer = io.BytesIO()
                    pacsv.write_csv(batch, buffer, pacsv.WriteOptions(include_header=False))
                    copy.write(buffer.getvalue())
                    loaded += batch.num_rows
                    print(f"   {loaded:>12,} rows  ({time.time() - t0:,.0f}s)")

            # Reconcile BEFORE swapping: source rows must equal loaded rows.
            rows_loaded = conn.execute("SELECT count(*) FROM silver.complaints_new").fetchone()[0]
            if rows_loaded != rows_source:
                raise RuntimeError(f"Row count mismatch: source {rows_source:,} vs loaded {rows_loaded:,}")

            print("Adding primary key and indexes ...")
            conn.execute("ALTER TABLE silver.complaints_new ADD CONSTRAINT complaints_new_pkey PRIMARY KEY (complaint_id)")
            conn.execute("CREATE INDEX complaints_new_month_idx ON silver.complaints_new (received_month)")
            conn.execute("CREATE INDEX complaints_new_company_idx ON silver.complaints_new (company_group)")

            # Atomic swap: old table out, new table in, index names tidied.
            conn.execute("DROP TABLE IF EXISTS silver.complaints CASCADE")
            conn.execute("ALTER TABLE silver.complaints_new RENAME TO complaints")
            conn.execute("ALTER INDEX silver.complaints_new_pkey RENAME TO complaints_pkey")
            conn.execute("ALTER INDEX silver.complaints_new_month_idx RENAME TO complaints_month_idx")
            conn.execute("ALTER INDEX silver.complaints_new_company_idx RENAME TO complaints_company_idx")

        with connect() as conn:            # refresh planner statistics (outside the big transaction)
            conn.execute("ANALYZE silver.complaints")

        finish_run(audit, run_id, "success", rows_source, rows_loaded)
        print(f"PASS  Reconciled: Parquet {rows_source:,} = Postgres {rows_loaded:,}")
        print(f"Done in {time.time() - t0:,.0f}s. Run {run_id} recorded in audit.load_runs.")
    except Exception as err:
        finish_run(audit, run_id, "failed", rows_source, None, str(err)[:500])
        print(f"FAIL  Run {run_id}: {err}")
        raise SystemExit(1)
    finally:
        audit.close()


if __name__ == "__main__":
    main()