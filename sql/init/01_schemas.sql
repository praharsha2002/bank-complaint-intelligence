-- CF-6: runs automatically the first time the warehouse container starts.
-- Medallion naming, matching the S3 lake in CF-10:
--   silver    = clean, typed complaints loaded from the CF-3 Parquet file
--   staging   = dbt staging views (CF-7)
--   marts     = dbt star schema: facts and dimensions (CF-7)
--   snapshots = dbt SCD Type 2 history (CF-7)
--   audit     = load runs, test failures, reconciliation results (CF-6 to CF-8)
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS marts;
CREATE SCHEMA IF NOT EXISTS snapshots;
CREATE SCHEMA IF NOT EXISTS audit;

CREATE TABLE IF NOT EXISTS audit.load_runs (
    run_id            BIGSERIAL PRIMARY KEY,
    pipeline_step     TEXT        NOT NULL,
    target_table      TEXT        NOT NULL,
    source            TEXT        NOT NULL,
    started_at        TIMESTAMPTZ NOT NULL,
    finished_at       TIMESTAMPTZ,
    rows_source       BIGINT,
    rows_loaded       BIGINT,
    status            TEXT        NOT NULL,       -- running / success / failed
    error_message     TEXT,
    details           TEXT,
    duration_seconds  NUMERIC(10, 1)
);