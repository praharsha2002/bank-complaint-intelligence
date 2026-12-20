"""CF-8: daily CFPB complaint pipeline.

ingest_cfpb_api -> dbt_snapshot -> dbt_build -> reconcile_layers
                \-> dbt_source_freshness

* ingest_cfpb_api   pulls the last N days from the CFPB API (bronze), cleans them with the
                    CF-3 SQL and upserts only new/changed complaints into silver.complaints
* dbt_snapshot      SCD Type 2: records response changes for peer-bank complaints
* dbt_build         incremental fact, dimensions, gold mart and all 31 tests
* reconcile_layers  silver = fact = gold = snapshot checks, written to audit.reconciliation
* dbt_source_freshness warns if new data has stopped arriving

Every task retries 3 times with exponential backoff (except reconciliation: a mismatch is a
data problem, not a temporary one, so retrying would only hide it).
"""
from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PROJECT = "/opt/project"
DBT = "/home/airflow/dbt-venv/bin/dbt"       # dbt lives in its own virtualenv (see Dockerfile)
DBT_ARGS = f"--project-dir {PROJECT}/cfpb_dbt --profiles-dir {PROJECT}/cfpb_dbt"
# Airflow 3 cron runs have zero-width data intervals, so the run's day comes from logical_date.
RUN_DATE = "{{ logical_date.strftime('%Y-%m-%d') }}"

default_args = {
    "owner": "praharsha",
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,         # 5, 10, 20 minutes ...
    "max_retry_delay": timedelta(minutes=30),
    "execution_timeout": timedelta(hours=1),
}

with DAG(
    dag_id="cfpb_daily_pipeline",
    description="Daily CFPB complaints: API -> bronze -> silver -> dbt star schema -> reconciliation",
    schedule="0 11 * * *",                      # 11:00 UTC = 6 AM Eastern, every day
    start_date=datetime(2026, 12, 15),
    catchup=False,                              # past days are run on purpose, with a backfill
    max_active_runs=1,                          # never two runs writing to silver at once
    default_args=default_args,
    params={"lookback_days": 30},               # can be changed when triggering by hand
    tags=["cfpb", "portfolio"],
    doc_md=__doc__,
) as dag:
    ingest = BashOperator(
        task_id="ingest_cfpb_api",
        bash_command=f"python {PROJECT}/src/daily_ingest.py --run-date {RUN_DATE} "
                     "--lookback-days {{ params.lookback_days }}",
    )
    snapshot = BashOperator(task_id="dbt_snapshot", bash_command=f"{DBT} snapshot {DBT_ARGS}")
    build = BashOperator(
        task_id="dbt_build",
        bash_command=f"{DBT} build {DBT_ARGS} --exclude resource_type:snapshot",
    )
    freshness = BashOperator(task_id="dbt_source_freshness",
                             bash_command=f"{DBT} source freshness {DBT_ARGS}")
    reconcile = BashOperator(
        task_id="reconcile_layers",
        bash_command=f"python {PROJECT}/src/reconcile.py --run-date {RUN_DATE}",
        retries=0,
    )

    ingest >> snapshot >> build >> reconcile
    ingest >> freshness