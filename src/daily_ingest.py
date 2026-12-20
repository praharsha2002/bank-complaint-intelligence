"""CF-8: daily incremental ingestion from the CFPB complaint API into silver.complaints.

Each run (one per Airflow logical date D):
  1. EXTRACT  For every day in the lookback window [D - LOOKBACK_DAYS, D], download that
              day's complaints from the CFPB API as CSV into the bronze layer:
              data/bronze/run_date=D/received_date=YYYY-MM-DD.csv  (re-runs overwrite = idempotent)
              Why a lookback? Complaints are published days after they are received, and
              companies update their response later ("In progress" -> "Closed ..."), so
              recent days are re-read to catch late arrivals and changes.
  2. CLEAN    Apply the SAME cleaning SQL as CF-3 (sql/clean/complaints_clean.sql) in DuckDB.
  3. UPSERT   COPY the cleaned rows into a staging table, then INSERT ... ON CONFLICT:
              new complaints are inserted; changed complaints are updated; unchanged
              complaints are left alone. Only inserted/updated rows get a new loaded_at,
              so the incremental dbt fact and the SCD2 snapshot process just the changes.
  4. AUDIT    Rows downloaded / inserted / updated / unchanged go to audit.load_runs.

Usage:  python src/daily_ingest.py --run-date 2026-12-18 [--lookback-days 30]
"""
import argparse
import datetime as dt
import io
import logging
import os
import re
import time
from pathlib import Path

import duckdb
import pandas as pd
import psycopg
import pyarrow.csv as pacsv
import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

REPO = Path(__file__).resolve().parent.parent
BRONZE = REPO / "data" / "bronze"
CLEAN_SQL = REPO / "sql" / "clean" / "complaints_clean.sql"
load_dotenv(REPO / ".env")

API_URL = os.getenv("CFPB_API_URL",
                    "https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/")
WINDOW_START = "2021-01-01"

log = logging.getLogger("daily_ingest")

# The raw column names our cleaning SQL expects (the bulk-download CSV headers).
# The API may label them slightly differently (e.g. "date_received", "timely"), so every
# downloaded header is normalised and mapped onto these names.
CANONICAL = {
    "date_received": "Date received", "product": "Product", "sub_product": "Sub-product",
    "issue": "Issue", "sub_issue": "Sub-issue", "company_public_response": "Company public response",
    "company": "Company", "state": "State", "zip_code": "ZIP code", "tags": "Tags",
    "submitted_via": "Submitted via", "date_sent_to_company": "Date sent to company",
    "company_response_to_consumer": "Company response to consumer",
    "company_response": "Company response to consumer",
    "timely_response": "Timely response?", "timely": "Timely response?",
    "complaint_id": "Complaint ID",
}

MACRO = """
CREATE OR REPLACE TEMP MACRO to_date(x) AS
    coalesce(try_cast(x AS DATE),
             CAST(try_strptime(x, '%m/%d/%Y') AS DATE),
             CAST(try_strptime(x, '%m/%d/%y') AS DATE),
             try_cast(left(x, 10) AS DATE));
"""


# ---------------- 1. EXTRACT ----------------

def http_session() -> requests.Session:
    """HTTP session that retries temporary failures (429 / 5xx) with exponential backoff."""
    retry = Retry(total=5, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504],
                  allowed_methods=["GET"])
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.mount("http://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = "bank-complaint-intelligence portfolio pipeline (educational use)"
    return session


def download_day(session: requests.Session, day: dt.date, out_file: Path) -> None:
    """Download one received-date of complaints as CSV into the bronze folder."""
    params = {"date_received_min": day.isoformat(),
             "date_received_max": day.isoformat(),   # the API's max is INCLUSIVE: same day = one day only  
              "format": "csv", "no_aggs": "true"}
    response = session.get(API_URL, params=params, timeout=300)
    response.raise_for_status()
    out_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_file.with_suffix(".part")
    tmp.write_bytes(response.content)          # write to .part, then rename: no half files
    tmp.replace(out_file)
    log.info("  %s: %s bytes", day, f"{len(response.content):,}")


def extract(run_date: dt.date, lookback: int) -> Path:
    run_dir = BRONZE / f"run_date={run_date.isoformat()}"
    session = http_session()
    for offset in range(lookback, -1, -1):
        day = run_date - dt.timedelta(days=offset)
        download_day(session, day, run_dir / f"received_date={day.isoformat()}.csv")
        time.sleep(1)                              # be polite to a public government API
    return run_dir


# ---------------- 2. CLEAN ----------------

def normalise(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


def clean(run_dir: Path, run_date: dt.date) -> tuple[duckdb.DuckDBPyConnection, int, int]:
    con = duckdb.connect()
    con.execute(MACRO)
    files = sorted(run_dir.glob("*.csv"))
    if not files:
        raise RuntimeError(f"No bronze files in {run_dir}")
    con.execute(f"""CREATE TABLE bronze AS SELECT * FROM read_csv({[f.as_posix() for f in files]},
                    header=true, all_varchar=true, union_by_name=true,
                    delim=',', quote='"', escape='"', max_line_size=10000000)""")
    columns = [r[0] for r in con.execute("DESCRIBE bronze").fetchall()]
    renames = {c: CANONICAL[normalise(c)] for c in columns if normalise(c) in CANONICAL}
    missing = set(CANONICAL.values()) - set(renames.values())
    if missing:
        raise RuntimeError(f"API response is missing expected columns: {sorted(missing)}")
    select = ", ".join(f'"{src}" AS "{dst}"' for src, dst in renames.items())
    con.execute(f"CREATE VIEW complaints AS SELECT {select} FROM bronze")

    con.register("product_groups", pd.read_csv(REPO / "ref" / "product_groups.csv"))
    con.register("company_groups", pd.read_csv(REPO / "ref" / "company_groups.csv"))
    con.execute(f"SET VARIABLE window_start = DATE '{WINDOW_START}'")
    con.execute(f"SET VARIABLE window_end = DATE '{run_date.isoformat()}'")
    con.execute(CLEAN_SQL.read_text(encoding="utf-8"))
    # The API can return the same complaint twice across day files: keep one row per ID.
    con.execute("""CREATE TABLE delta AS
                   SELECT * FROM complaints_clean
                   QUALIFY row_number() OVER (PARTITION BY complaint_id ORDER BY received_date DESC) = 1""")
    bronze_rows = con.execute("SELECT count(*) FROM bronze").fetchone()[0]
    delta_rows = con.execute("SELECT count(*) FROM delta").fetchone()[0]
    return con, bronze_rows, delta_rows


# ---------------- 3. UPSERT ----------------

def connect() -> psycopg.Connection:
    return psycopg.connect(host=os.getenv("WAREHOUSE_HOST", "localhost"),
                           port=os.getenv("WAREHOUSE_PORT", "5434"),
                           dbname=os.environ["WAREHOUSE_DB"], user=os.environ["WAREHOUSE_USER"],
                           password=os.environ["WAREHOUSE_PASSWORD"])


def upsert(duck, run_id: int) -> tuple[int, int]:
    columns = [r[0] for r in duck.execute("DESCRIBE delta").fetchall()]
    col_list = ", ".join(columns)
    non_key = [c for c in columns if c != "complaint_id"]
    with connect() as conn:                        # one transaction
        conn.execute("DROP TABLE IF EXISTS silver.complaints_stage")
        conn.execute("CREATE UNLOGGED TABLE silver.complaints_stage (LIKE silver.complaints INCLUDING DEFAULTS)")
        with conn.cursor().copy(f"COPY silver.complaints_stage ({col_list}) FROM STDIN WITH (FORMAT csv)") as copy:
            for batch in duck.sql("SELECT * FROM delta").to_arrow_reader(100_000):
                buffer = io.BytesIO()
                pacsv.write_csv(batch, buffer, pacsv.WriteOptions(include_header=False))
                copy.write(buffer.getvalue())
        # Insert new complaints; update a complaint only if something actually changed.
        result = conn.execute(f"""
            INSERT INTO silver.complaints AS s ({col_list}, load_run_id, loaded_at)
            SELECT {col_list}, {run_id}, now() FROM silver.complaints_stage
            ON CONFLICT (complaint_id) DO UPDATE
               SET {", ".join(f"{c} = EXCLUDED.{c}" for c in non_key)},
                   load_run_id = EXCLUDED.load_run_id,
                   loaded_at   = EXCLUDED.loaded_at
               WHERE ({", ".join(f"s.{c}" for c in non_key)})
                     IS DISTINCT FROM ({", ".join(f"EXCLUDED.{c}" for c in non_key)})
            RETURNING (xmax = 0) AS inserted""").fetchall()   # xmax = 0 -> row was inserted
        conn.execute("DROP TABLE silver.complaints_stage")
    inserted = sum(1 for (was_insert,) in result if was_insert)
    return inserted, len(result) - inserted


# ---------------- 4. AUDIT + main ----------------

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-date", required=True, type=dt.date.fromisoformat)
    parser.add_argument("--lookback-days", type=int, default=int(os.getenv("LOOKBACK_DAYS", "30")))
    parser.add_argument("--skip-download", action="store_true", help="re-process existing bronze files")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    audit = connect()
    audit.autocommit = True
    audit.execute("ALTER TABLE audit.load_runs ADD COLUMN IF NOT EXISTS details TEXT")
    run_id = audit.execute(
        """INSERT INTO audit.load_runs (pipeline_step, target_table, source, started_at, status)
           VALUES ('daily_ingest', 'silver.complaints', %s, now(), 'running') RETURNING run_id""",
        (f"CFPB API run_date={args.run_date} lookback={args.lookback_days}d",)).fetchone()[0]
    try:
        run_dir = BRONZE / f"run_date={args.run_date.isoformat()}"
        if not args.skip_download:
            log.info("Run %s: extracting %s days ending %s", run_id, args.lookback_days + 1, args.run_date)
            extract(args.run_date, args.lookback_days)
        duck, bronze_rows, delta_rows = clean(run_dir, args.run_date)
        log.info("Bronze rows: %s, clean delta rows: %s", f"{bronze_rows:,}", f"{delta_rows:,}")
        inserted, updated = upsert(duck, run_id)
        unchanged = delta_rows - inserted - updated
        log.info("Upsert: %s inserted, %s updated, %s unchanged", f"{inserted:,}", f"{updated:,}", f"{unchanged:,}")
        audit.execute(
            """UPDATE audit.load_runs SET finished_at = now(), status = 'success',
                      rows_source = %s, rows_loaded = %s, details = %s,
                      duration_seconds = round(extract(epoch FROM now() - started_at)::numeric, 1)
               WHERE run_id = %s""",
            (delta_rows, inserted + updated,
             f"bronze={bronze_rows} inserted={inserted} updated={updated} unchanged={unchanged}", run_id))
    except Exception as err:
        audit.execute(
            """UPDATE audit.load_runs SET finished_at = now(), status = 'failed', error_message = %s,
                      duration_seconds = round(extract(epoch FROM now() - started_at)::numeric, 1)
               WHERE run_id = %s""", (str(err)[:500], run_id))
        log.exception("Run %s failed", run_id)
        raise SystemExit(1)
    finally:
        audit.close()


if __name__ == "__main__":
    main()