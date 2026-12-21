"""CF-10: the PySpark Glue job and the DuckDB pipeline must clean complaints IDENTICALLY.

Both engines get the same raw rows; every column of every clean row must match. Needs PySpark
and Java, so it runs in GitHub Actions and is skipped on a laptop without them.
"""
import datetime as dt
import math
from pathlib import Path

import duckdb
import pytest

pyspark = pytest.importorskip("pyspark")

from conftest import load_raw, raw_row  # noqa: E402

import cfpb_lake_job as job  # noqa: E402
from cfpb_pipeline.config import REF_DIR  # noqa: E402
from cfpb_pipeline.transform import clean  # noqa: E402
from export_bronze import export_bronze  # noqa: E402

SAMPLE = Path(__file__).parent / "fixtures" / "raw_sample.csv"
WINDOW = ("2021-01-01", "2026-11-30")


@pytest.fixture(scope="module")
def spark():
    session = job.spark_session("cfpb-lake-tests", master="local[2]", **{
        "spark.sql.shuffle.partitions": "4", "spark.ui.enabled": "false"})
    yield session
    session.stop()


def normalise_value(value):
    """Compare values, not engine-specific types (DuckDB BIGINT vs Spark INT, Timestamp vs date)."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    if hasattr(value, "date") and callable(value.date):          # pandas Timestamp / datetime
        return value.date().isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if hasattr(value, "item"):                                      # numpy scalars
        return normalise_value(value.item())
    return value


def rows_by_id(records):
    return {r["complaint_id"]: {k: normalise_value(v) for k, v in r.items()} for r in records}


def duckdb_clean(con, table):
    clean(con, table, *WINDOW)
    return rows_by_id(con.execute("SELECT * FROM delta").df().to_dict("records"))


def spark_clean(spark, raw_df):
    ref = dict(header=True, escape='"')
    out = job.clean_complaints(raw_df, spark.read.csv(str(REF_DIR / "product_groups.csv"), **ref),
                               spark.read.csv(str(REF_DIR / "company_groups.csv"), **ref), *WINDOW)
    return rows_by_id(r.asDict() for r in out.collect())


def assert_same(duck_rows, spark_rows):
    assert duck_rows.keys() == spark_rows.keys()
    for complaint_id, duck_row in duck_rows.items():
        assert spark_rows[complaint_id] == duck_row, f"complaint {complaint_id} differs"


def test_real_sample_is_cleaned_identically(spark):
    """2,000 real complaints (all peer banks, bureaus and others, real header and date styles)."""
    con = duckdb.connect()
    con.execute(f"CREATE TABLE raw AS SELECT * FROM read_csv('{SAMPLE.as_posix()}', header=true, all_varchar=true)")
    raw_df = spark.read.csv(str(SAMPLE), header=True, escape='"', multiLine=True)
    duck_rows = duckdb_clean(con, "raw")
    assert len(duck_rows) > 1_500
    assert_same(duck_rows, spark_clean(spark, raw_df))


def test_edge_cases_are_cleaned_identically(spark):
    """Hand-made rows for every tricky rule: dates, Tampa, negative gaps, blanks, duplicates, window."""
    rows = [
        raw_row(complaint_id="1", date_received="03/10/2026", date_sent_to_company="2026-03-12"),
        raw_row(complaint_id="2", date_received="2026-03-10", date_sent_to_company="2026-03-08"),
        raw_row(complaint_id="3", state="FL", zip_code="336XX"),
        raw_row(complaint_id="4", state="GA", zip_code="33612"),
        raw_row(complaint_id="5", state=" fl ", zip_code=" 33612 "),
        raw_row(complaint_id="6", company_response_to_consumer="", timely_response="No"),
        raw_row(complaint_id="7", tags="Older American, Servicemember", sub_product="  "),
        raw_row(complaint_id="8", date_received="2020-12-31"),
        raw_row(complaint_id="9", date_received="2026-11-30"),
        raw_row(complaint_id="10", date_received="2026-12-01"),
        raw_row(complaint_id="11", company="EQUIFAX, INC.", product="Credit reporting or other personal consumer reports"),
        raw_row(complaint_id="12", company="SOME OTHER LENDER LLC", product="Mortgage", state="", zip_code=""),
        raw_row(complaint_id="13", date_received="03/10/26"),
        raw_row(complaint_id="14"), raw_row(complaint_id="14"),
    ]
    con = duckdb.connect()
    load_raw(con, rows)
    raw_df = spark.createDataFrame([[r[c] for c in rows[0]] for r in rows], schema=list(rows[0]))
    duck_rows = duckdb_clean(con, "raw")
    assert sorted(duck_rows) == [1, 2, 3, 4, 5, 6, 7, 9, 11, 12, 14]   # 8, 10 outside window; 13 = year 0026
    assert_same(duck_rows, spark_clean(spark, raw_df))


def test_full_job_run_on_a_local_lake(spark, tmp_path):
    """export_bronze (DuckDB) -> Glue job run() (Spark) -> silver, gold and audit, with checks passing."""
    con = duckdb.connect()
    con.execute(f"CREATE TABLE raw AS SELECT * FROM read_csv('{SAMPLE.as_posix()}', header=true, all_varchar=true)")
    bronze_rows = export_bronze(con, "raw", tmp_path / "bronze" / "complaints")
    (tmp_path / "ref").mkdir()
    for name in ("product_groups.csv", "company_groups.csv"):
        (tmp_path / "ref" / name).write_bytes((REF_DIR / name).read_bytes())

    metrics = job.run(spark, str(tmp_path), *WINDOW, run_id="test-run")

    assert metrics["status"] == "success" and metrics["failed_checks"] == ""
    assert metrics["bronze_rows"] == bronze_rows == 2_000
    assert metrics["silver_rows"] == metrics["gold_complaints"] == duckdb_clean_count(con)
    years = sorted(p.name for p in (tmp_path / "silver" / "complaints").glob("received_year=*"))
    assert years == [f"received_year={y}" for y in range(2021, 2027)]
    assert list((tmp_path / "audit" / "glue_runs").glob("*.json"))


def duckdb_clean_count(con):
    return clean(con, "raw", *WINDOW)
