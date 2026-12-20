"""PostgreSQL helpers: bulk COPY from DuckDB, upsert with change detection, audit runs."""
import io

import duckdb
import psycopg
import pyarrow.csv as pacsv

PG_TYPES = {"BIGINT": "BIGINT", "INTEGER": "INTEGER", "DATE": "DATE",
            "BOOLEAN": "BOOLEAN", "VARCHAR": "TEXT", "DOUBLE": "DOUBLE PRECISION"}


def copy_from_duckdb(duck: duckdb.DuckDBPyConnection, query: str, conn: psycopg.Connection,
                     table: str, batch_rows: int = 100_000) -> list[str]:
    """Stream a DuckDB query into a Postgres table with COPY (Arrow batches -> CSV). Returns the columns."""
    columns = [r[0] for r in duck.execute(f"DESCRIBE {query}").fetchall()]
    with conn.cursor().copy(f"COPY {table} ({', '.join(columns)}) FROM STDIN WITH (FORMAT csv)") as copy:
        for batch in duck.sql(query).to_arrow_reader(batch_rows):
            buffer = io.BytesIO()
            pacsv.write_csv(batch, buffer, pacsv.WriteOptions(include_header=False))
            copy.write(buffer.getvalue())
    return columns


def create_silver(duck: duckdb.DuckDBPyConnection, conn: psycopg.Connection, run_id: int) -> None:
    """Create silver.complaints with the same columns as DuckDB's `delta` table (used by CI)."""
    schema = duck.execute("DESCRIBE delta").fetchall()
    ddl = ",\n    ".join(f"{name} {PG_TYPES[dtype]}" for name, dtype, *_ in schema)
    conn.execute(f"""CREATE TABLE IF NOT EXISTS silver.complaints (
                         {ddl},
                         load_run_id BIGINT NOT NULL DEFAULT {run_id},
                         loaded_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
                         PRIMARY KEY (complaint_id))""")


def upsert_delta(duck: duckdb.DuckDBPyConnection, conn: psycopg.Connection, run_id: int) -> tuple[int, int]:
    """Insert new complaints, update changed ones, skip unchanged ones. Returns (inserted, updated)."""
    conn.execute("DROP TABLE IF EXISTS silver.complaints_stage")
    conn.execute("CREATE UNLOGGED TABLE silver.complaints_stage (LIKE silver.complaints INCLUDING DEFAULTS)")
    columns = copy_from_duckdb(duck, "SELECT * FROM delta", conn, "silver.complaints_stage")
    col_list = ", ".join(columns)
    non_key = [c for c in columns if c != "complaint_id"]
    result = conn.execute(f"""
        INSERT INTO silver.complaints AS s ({col_list}, load_run_id, loaded_at)
        SELECT {col_list}, {run_id}, now() FROM silver.complaints_stage
        ON CONFLICT (complaint_id) DO UPDATE
           SET {", ".join(f"{c} = EXCLUDED.{c}" for c in non_key)},
               load_run_id = EXCLUDED.load_run_id,
               loaded_at   = EXCLUDED.loaded_at
           WHERE ({", ".join(f"s.{c}" for c in non_key)})
                 IS DISTINCT FROM ({", ".join(f"EXCLUDED.{c}" for c in non_key)})
        RETURNING (xmax = 0) AS inserted""").fetchall()       # xmax = 0 -> the row was inserted
    conn.execute("DROP TABLE silver.complaints_stage")
    inserted = sum(1 for (was_insert,) in result if was_insert)
    return inserted, len(result) - inserted


def start_run(audit: psycopg.Connection, step: str, source: str) -> int:
    audit.execute("ALTER TABLE audit.load_runs ADD COLUMN IF NOT EXISTS details TEXT")
    return audit.execute(
        """INSERT INTO audit.load_runs (pipeline_step, target_table, source, started_at, status)
           VALUES (%s, 'silver.complaints', %s, now(), 'running') RETURNING run_id""",
        (step, source)).fetchone()[0]


def finish_run(audit: psycopg.Connection, run_id: int, status: str, rows_source: int | None = None,
               rows_loaded: int | None = None, details: str | None = None, error: str | None = None) -> None:
    audit.execute(
        """UPDATE audit.load_runs
           SET finished_at = now(), status = %s, rows_source = %s, rows_loaded = %s,
               details = %s, error_message = %s,
               duration_seconds = round(extract(epoch FROM now() - started_at)::numeric, 1)
           WHERE run_id = %s""",
        (status, rows_source, rows_loaded, details, error, run_id))