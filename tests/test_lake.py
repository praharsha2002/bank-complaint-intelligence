"""CF-10: cost guardrails and SQL rendering for the AWS lake (no AWS calls)."""
from pathlib import Path

import lake

SETTINGS = {"bucket": "example-bucket", "region": "us-east-2", "role": "AWSGlueServiceRole-cfpb",
            "window_start": "2021-01-01", "window_end": "2026-11-30"}


def test_glue_job_stays_small_and_cannot_run_away():
    job = lake.job_definition(SETTINGS)
    assert job["WorkerType"] == "G.1X" and job["NumberOfWorkers"] == 2      # 2 DPU, the minimum
    assert job["Timeout"] <= 20                                              # minutes
    assert job["MaxRetries"] == 0
    assert job["ExecutionProperty"]["MaxConcurrentRuns"] == 1
    assert job["GlueVersion"] == "5.1"


def test_glue_job_points_at_the_bucket():
    args = lake.job_definition(SETTINGS)["DefaultArguments"]
    assert args["--BASE_PATH"] == "s3://example-bucket"
    assert (args["--WINDOW_START"], args["--WINDOW_END"]) == ("2021-01-01", "2026-11-30")


def test_athena_scan_limit_is_1_gb():
    assert lake.SCAN_LIMIT_BYTES == 1_000_000_000


def test_sql_files_render_without_placeholders():
    tables = lake.render_sql((lake.ATHENA_DIR / "tables.sql").read_text(encoding="utf-8"), "example-bucket")
    assert len(tables) == 6
    assert all("${" not in stmt for stmt in tables)
    assert any("s3://example-bucket/silver/complaints/" in stmt for stmt in tables)
    for path in sorted((lake.ATHENA_DIR / "queries").glob("*.sql")):
        statements = lake.render_sql(path.read_text(encoding="utf-8"), "example-bucket")
        assert len(statements) == 1, f"{path.name} must hold exactly one statement"


def test_athena_minimum_charge_is_10_mb():
    assert lake.scan_cost(1_000) == lake.scan_cost(10_000_000) == 10_000_000 / 1e12 * 5
