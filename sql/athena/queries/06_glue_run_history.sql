-- Glue run history with the data quality results written by the job
SELECT run_id, status, started_at, finished_at, bronze_rows, silver_rows, duplicate_ids, null_ids,
       out_of_window, negative_days, gold_complaints, failed_checks
FROM audit_glue_runs
ORDER BY started_at DESC
LIMIT 10;
