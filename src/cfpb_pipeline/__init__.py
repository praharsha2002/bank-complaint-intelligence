"""cfpb_pipeline: the reusable parts of the daily CFPB complaints pipeline.

Modules
  config     settings from environment variables (.env locally), paths, DB connection
  logs       one logging format for every script
  transform  header mapping + the CF-3 cleaning SQL + de-duplication (DuckDB)
  warehouse  PostgreSQL helpers: bulk COPY, upsert with change detection, audit runs
  ingest     CFPB API extraction (lookback window, retries, bronze files)
  reconcile  cross-layer checks written to audit.reconciliation
The scripts in src/ (daily_ingest.py, reconcile.py, ci_seed.py) are thin command-line
wrappers around these modules; the unit tests in tests/ import the modules directly.
"""