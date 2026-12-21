"""CF-10: AWS data lake: deploy, run the Glue job, create Athena tables, query, check parity, tear down.

  python src/lake.py deploy      S3 bucket (private, encrypted, lifecycle) + uploads + Glue database,
                                 Glue job and Athena workgroup (1 GB scan limit per query)
  python src/lake.py run-job     start the Glue job, wait, print duration and estimated cost
  python src/lake.py tables      create the Athena tables (bronze, silver, gold, audit)
  python src/lake.py queries     run sql/athena/queries/*.sql, save docs/athena_results.md
  python src/lake.py parity      Athena (Spark-built silver) vs local DuckDB on the same raw data
  python src/lake.py teardown --yes   delete everything this script created in AWS

Settings come from .env (never committed): LAKE_BUCKET, AWS_REGION, GLUE_ROLE_NAME, LAKE_WINDOW_END.
AWS credentials come from `aws configure` (stored in your user folder, outside the repo).
"""
import argparse
import os
import sys
import time
from pathlib import Path

import boto3

from cfpb_pipeline import config  # loads .env

REPO = config.REPO
BRONZE_LOCAL = REPO / "data" / "lake" / "bronze" / "complaints"
JOB_SCRIPT = REPO / "glue" / "cfpb_lake_job.py"
ATHENA_DIR = REPO / "sql" / "athena"
RESULTS_MD = REPO / "docs" / "athena_results.md"

JOB_NAME = "cfpb-lake-bronze-to-gold"
DATABASE = "cfpb_lake"
WORKGROUP = "cfpb-lake"
GLUE_DPU_HOUR_USD = 0.44          # Glue Spark job price per DPU-hour (G.1X worker = 1 DPU)
ATHENA_TB_USD = 5.00              # Athena price per TB scanned, 10 MB minimum per query
SCAN_LIMIT_BYTES = 1_000_000_000  # workgroup guardrail: cancel any query that scans more than 1 GB
TABLES = ["bronze_complaints", "silver_complaints", "gold_bank_monthly", "audit_glue_runs"]


def settings() -> dict:
    bucket = os.getenv("LAKE_BUCKET")
    if not bucket:
        sys.exit("Set LAKE_BUCKET in .env first (see the CF-10 instructions).")
    return {"bucket": bucket, "region": os.getenv("AWS_REGION", "us-east-2"),
            "role": os.getenv("GLUE_ROLE_NAME", "AWSGlueServiceRole-cfpb"),
            "window_start": "2021-01-01", "window_end": os.getenv("LAKE_WINDOW_END", "2026-11-30")}


def clients(region: str):
    session = boto3.Session(region_name=region)
    return session.client("s3"), session.client("glue"), session.client("athena")


def job_definition(s: dict) -> dict:
    """The Glue job, kept small on purpose: 2 workers (the minimum), 20-minute timeout, no retries."""
    return {
        "Role": s["role"],
        "Command": {"Name": "glueetl", "ScriptLocation": f"s3://{s['bucket']}/scripts/cfpb_lake_job.py",
                    "PythonVersion": "3"},
        "GlueVersion": "5.1",
        "WorkerType": "G.1X",
        "NumberOfWorkers": 2,
        "Timeout": 20,
        "MaxRetries": 0,
        "ExecutionProperty": {"MaxConcurrentRuns": 1},
        "DefaultArguments": {
            "--BASE_PATH": f"s3://{s['bucket']}",
            "--WINDOW_START": s["window_start"],
            "--WINDOW_END": s["window_end"],
            "--job-language": "python",
            "--enable-continuous-cloudwatch-log": "true",
        },
        "Description": "CF-10: CFPB complaints bronze -> silver -> gold (PySpark)",
    }


def render_sql(text: str, bucket: str) -> list[str]:
    """Fill in the bucket name and split a .sql file into statements (Athena runs one at a time)."""
    text = text.replace("${bucket}", bucket)
    lines = [line for line in text.splitlines() if not line.strip().startswith("--")]
    return [stmt.strip() for stmt in "\n".join(lines).split(";") if stmt.strip()]


# ---------------------------------------------------------------- deploy
def deploy(s: dict) -> None:
    s3, glue, athena = clients(s["region"])
    bucket = s["bucket"]
    existing = [b["Name"] for b in s3.list_buckets().get("Buckets", [])]
    if bucket not in existing:
        kwargs = {} if s["region"] == "us-east-1" else {
            "CreateBucketConfiguration": {"LocationConstraint": s["region"]}}
        s3.create_bucket(Bucket=bucket, **kwargs)
        print(f"Created bucket {bucket}")
    s3.put_public_access_block(Bucket=bucket, PublicAccessBlockConfiguration={
        "BlockPublicAcls": True, "IgnorePublicAcls": True, "BlockPublicPolicy": True, "RestrictPublicBuckets": True})
    s3.put_bucket_encryption(Bucket=bucket, ServerSideEncryptionConfiguration={
        "Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]})
    s3.put_bucket_lifecycle_configuration(Bucket=bucket, LifecycleConfiguration={"Rules": [
        {"ID": "expire-athena-results", "Status": "Enabled", "Filter": {"Prefix": "athena-results/"},
         "Expiration": {"Days": 7}},
        {"ID": "abort-incomplete-uploads", "Status": "Enabled", "Filter": {"Prefix": ""},
         "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 1}}]})
    print("Bucket: public access blocked, encryption on, lifecycle rules set")

    files = sorted(BRONZE_LOCAL.rglob("*.parquet"))
    if not files:
        sys.exit("No bronze files: run `python src/export_bronze.py` first.")
    s3.upload_file(str(JOB_SCRIPT), bucket, "scripts/cfpb_lake_job.py")
    for name in ("product_groups.csv", "company_groups.csv"):
        s3.upload_file(str(config.REF_DIR / name), bucket, f"ref/{name}")
    delete_prefix(s3, bucket, "bronze/")                     # replace bronze completely
    total = 0
    for f in files:
        key = "bronze/complaints/" + f.relative_to(BRONZE_LOCAL).as_posix()
        s3.upload_file(str(f), bucket, key)
        total += f.stat().st_size
    print(f"Uploaded job script, 2 reference files and {len(files)} bronze files ({total / 1e6:,.1f} MB)")

    try:
        glue.create_database(DatabaseInput={"Name": DATABASE, "Description": "CFPB complaints data lake"})
        print(f"Created Glue database {DATABASE}")
    except glue.exceptions.AlreadyExistsException:
        pass
    definition = job_definition(s)
    try:
        glue.get_job(JobName=JOB_NAME)
        glue.update_job(JobName=JOB_NAME, JobUpdate=definition)
        print(f"Updated Glue job {JOB_NAME}")
    except glue.exceptions.EntityNotFoundException:
        glue.create_job(Name=JOB_NAME, **definition)
        print(f"Created Glue job {JOB_NAME}")

    if WORKGROUP not in [w["Name"] for w in athena.list_work_groups()["WorkGroups"]]:
        athena.create_work_group(Name=WORKGROUP, Description="CF-10 data lake queries", Configuration={
            "ResultConfiguration": {"OutputLocation": f"s3://{bucket}/athena-results/"},
            "EnforceWorkGroupConfiguration": True,
            "PublishCloudWatchMetricsEnabled": False,
            "BytesScannedCutoffPerQuery": SCAN_LIMIT_BYTES})
        print(f"Created Athena workgroup {WORKGROUP} (1 GB scan limit per query)")
    print("Deploy finished.")


def delete_prefix(s3, bucket: str, prefix: str) -> int:
    deleted = 0
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefix):
        keys = [{"Key": o["Key"]} for o in page.get("Contents", [])]
        if keys:
            s3.delete_objects(Bucket=bucket, Delete={"Objects": keys, "Quiet": True})
            deleted += len(keys)
    return deleted


# ---------------------------------------------------------------- run the Glue job
def run_job(s: dict) -> None:
    _, glue, _ = clients(s["region"])
    run_id = glue.start_job_run(JobName=JOB_NAME)["JobRunId"]
    print(f"Started {JOB_NAME} run {run_id}")
    while True:
        run = glue.get_job_run(JobName=JOB_NAME, RunId=run_id)["JobRun"]
        state = run["JobRunState"]
        print(f"  {time.strftime('%H:%M:%S')}  {state}")
        if state in ("SUCCEEDED", "FAILED", "ERROR", "TIMEOUT", "STOPPED"):
            break
        time.sleep(20)
    seconds = run.get("ExecutionTime", 0)
    dpus = run.get("MaxCapacity") or run.get("NumberOfWorkers", 2)
    billed_hours = max(seconds, 60) / 3600                    # 1-minute minimum
    print(f"Run time {seconds} s on {dpus:g} DPU -> about ${dpus * billed_hours * GLUE_DPU_HOUR_USD:.3f}")
    if state != "SUCCEEDED":
        sys.exit(f"Job {state}: {run.get('ErrorMessage', 'see CloudWatch logs in the Glue console')}")


# ---------------------------------------------------------------- Athena
def athena_query(athena, sql: str) -> tuple[list[list[str]], int]:
    """Run one statement in the workgroup; return (rows incl. header, bytes scanned)."""
    qid = athena.start_query_execution(QueryString=sql, WorkGroup=WORKGROUP,
                                       QueryExecutionContext={"Database": DATABASE})["QueryExecutionId"]
    while True:
        execution = athena.get_query_execution(QueryExecutionId=qid)["QueryExecution"]
        state = execution["Status"]["State"]
        if state in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(1)
    if state != "SUCCEEDED":
        raise RuntimeError(f"Athena query {state}: {execution['Status'].get('StateChangeReason')}\n{sql}")
    rows = []
    for page in athena.get_paginator("get_query_results").paginate(QueryExecutionId=qid):
        rows += [[c.get("VarCharValue", "") for c in r["Data"]] for r in page["ResultSet"]["Rows"]]
    return rows, execution["Statistics"].get("DataScannedInBytes", 0)


def scan_cost(scanned: int) -> float:
    return max(scanned, 10_000_000) / 1e12 * ATHENA_TB_USD


def tables(s: dict) -> None:
    _, _, athena = clients(s["region"])
    for stmt in render_sql((ATHENA_DIR / "tables.sql").read_text(encoding="utf-8"), s["bucket"]):
        athena_query(athena, stmt)
        print("OK  ", stmt.splitlines()[0][:90])
    print("Athena tables ready.")


def markdown_table(rows: list[list[str]]) -> str:
    header, body = rows[0], rows[1:]
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return "\n".join(lines + ["| " + " | ".join(r) + " |" for r in body])


def queries(s: dict) -> None:
    _, _, athena = clients(s["region"])
    out = ["# CF-10: Athena query results", "",
           "Generated by `python src/lake.py queries`. Scanned data is what Athena bills for "
           f"(${ATHENA_TB_USD:.0f} per TB, 10 MB minimum per query).", ""]
    total_cost = 0.0
    for path in sorted((ATHENA_DIR / "queries").glob("*.sql")):
        text = path.read_text(encoding="utf-8")
        title = text.splitlines()[0].lstrip("- ").strip()
        (stmt,) = render_sql(text, s["bucket"])
        started = time.time()
        rows, scanned = athena_query(athena, stmt)
        cost = scan_cost(scanned)
        total_cost += cost
        print(f"{path.name}: {len(rows) - 1} rows, scanned {scanned / 1e6:,.2f} MB, ${cost:.5f}")
        out += [f"## {path.stem}", "", f"*{title}*", "",
                f"Scanned **{scanned / 1e6:,.2f} MB** in {time.time() - started:,.1f} s (about ${cost:.5f})", "",
                markdown_table(rows[:26]), ""]
    out.append(f"**Total estimated Athena cost for all queries: ${total_cost:.4f}**")
    RESULTS_MD.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"Saved {RESULTS_MD.relative_to(REPO)}  (total about ${total_cost:.4f})")


# ---------------------------------------------------------------- parity
def parity(s: dict) -> None:
    """The lake (built by Spark on AWS) must match DuckDB run locally on the same raw data."""
    import duckdb
    from cfpb_pipeline.transform import create_clean_view

    con = duckdb.connect()
    con.execute(f"ATTACH '{(REPO / 'data' / 'cfpb.duckdb').as_posix()}' AS src (READ_ONLY)")
    create_clean_view(con, "src.complaints", s["window_start"], s["window_end"])
    local = {(r[0], str(r[1])): r[2:] for r in con.execute("""
        SELECT company_group, received_year, count(DISTINCT complaint_id), count(*) FILTER (WHERE got_relief)
        FROM complaints_clean GROUP BY 1, 2""").fetchall()}

    _, _, athena = clients(s["region"])
    rows, scanned = athena_query(athena, """
        SELECT company_group, received_year, count(*), count_if(got_relief)
        FROM silver_complaints GROUP BY 1, 2""")
    lake = {(r[0], r[1]): (int(r[2]), int(r[3])) for r in rows[1:]}

    failed = 0
    print(f"{'company group':<18}{'year':<6}{'DuckDB rows':>13}{'Athena rows':>13}{'relief':>9}  result")
    for key in sorted(set(local) | set(lake)):
        a, b = local.get(key, (0, 0)), lake.get(key, (0, 0))
        ok = tuple(a) == tuple(b)
        failed += not ok
        print(f"{key[0]:<18}{key[1]:<6}{a[0]:>13,}{b[0]:>13,}{b[1]:>9,}  {'PASS' if ok else 'FAIL'}")
    print(f"Totals: DuckDB {sum(v[0] for v in local.values()):,} | Athena {sum(v[0] for v in lake.values()):,}"
          f" | Athena scanned {scanned / 1e6:,.1f} MB")
    if failed:
        sys.exit(f"{failed} group(s) differ")
    print("PARITY PASS: Spark on AWS and DuckDB on the laptop produced the same silver layer.")


# ---------------------------------------------------------------- teardown
def teardown(s: dict) -> None:
    s3, glue, athena = clients(s["region"])
    for name in (JOB_NAME,):
        try:
            glue.delete_job(JobName=name)
            print(f"Deleted Glue job {name}")
        except glue.exceptions.EntityNotFoundException:
            pass
    try:
        glue.delete_database(Name=DATABASE)                   # also deletes its tables
        print(f"Deleted Glue database {DATABASE} and its tables")
    except glue.exceptions.EntityNotFoundException:
        pass
    try:
        athena.delete_work_group(WorkGroup=WORKGROUP, RecursiveDeleteOption=True)
        print(f"Deleted Athena workgroup {WORKGROUP}")
    except athena.exceptions.InvalidRequestException:
        pass
    if s["bucket"] in [b["Name"] for b in s3.list_buckets().get("Buckets", [])]:
        n = delete_prefix(s3, s["bucket"], "")
        s3.delete_bucket(Bucket=s["bucket"])
        print(f"Deleted {n:,} objects and bucket {s['bucket']}")
    print("Teardown finished. Remaining manual steps: delete the IAM role and the access key (see CF-10 Step 11).")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["deploy", "run-job", "tables", "queries", "parity", "teardown"])
    parser.add_argument("--yes", action="store_true", help="confirm teardown")
    args = parser.parse_args()
    s = settings()
    if args.command == "teardown" and not args.yes:
        sys.exit("Teardown deletes the bucket and everything in it. Re-run with --yes to confirm.")
    {"deploy": deploy, "run-job": run_job, "tables": tables, "queries": queries,
     "parity": parity, "teardown": teardown}[args.command](s)


if __name__ == "__main__":
    main()
