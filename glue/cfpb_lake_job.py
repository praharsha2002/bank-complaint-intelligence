"""CF-10: AWS Glue (PySpark) job: bronze -> silver -> gold in the S3 data lake.

  bronze/complaints/   raw complaints, all text, Parquet (uploaded from the laptop)
  silver/complaints/   clean, typed, de-duplicated, partitioned by received_year
  gold/bank_monthly/   month x company group x product group metrics (same grain as the dbt mart)
  audit/glue_runs/     one JSON line per run: row counts + data quality results

The cleaning rules are the SAME as the CF-3 DuckDB SQL (sql/clean/complaints_clean.sql);
tests/test_spark_parity.py runs both engines on the same rows and requires identical output.

Runs unchanged on AWS Glue 5.1 (Spark 3.5) and on a laptop / CI with plain PySpark:
  Glue:   --BASE_PATH s3://<bucket> --WINDOW_START 2021-01-01 --WINDOW_END 2026-11-30
  Local:  python glue/cfpb_lake_job.py --BASE_PATH /tmp/lake --WINDOW_START ... --WINDOW_END ...
"""
import argparse
import datetime as dt
import re
import uuid

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

# Raw header -> canonical snake_case name (the API and the bulk file spell some differently).
ALIASES = {"company_response": "company_response_to_consumer", "timely": "timely_response"}
RAW_COLUMNS = ["complaint_id", "date_received", "date_sent_to_company", "product", "sub_product", "issue",
               "sub_issue", "company", "state", "zip_code", "tags", "submitted_via",
               "company_response_to_consumer", "timely_response"]
US_STATES = ["AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA",
             "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM",
             "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA",
             "WV", "WI", "WY"]
TAMPA_ZIP3 = ["335", "336", "337", "346"]
OPEN_RESPONSES = ["In progress", "Untimely response", "Unknown"]
RELIEF_RESPONSES = ["Closed with monetary relief", "Closed with non-monetary relief", "Closed with relief"]


SPARK_CONF = {
    "spark.sql.legacy.timeParserPolicy": "CORRECTED",   # unparseable dates -> NULL (like DuckDB try_cast)
    "spark.sql.ansi.enabled": "false",
    "spark.sql.session.timeZone": "UTC",
}


def spark_session(app_name: str = "cfpb-lake", master: str | None = None, **extra_conf) -> SparkSession:
    builder = SparkSession.builder.appName(app_name)
    if master:
        builder = builder.master(master)
    for key, value in {**SPARK_CONF, **extra_conf}.items():
        builder = builder.config(key, value)
    return builder.getOrCreate()


def snake(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.strip().lower()).strip("_")


def standardise_columns(raw: DataFrame) -> DataFrame:
    """Rename any header style to snake_case and keep only the columns the cleaning needs."""
    renamed = raw.toDF(*[ALIASES.get(snake(c), snake(c)) for c in raw.columns])
    missing = sorted(set(RAW_COLUMNS) - set(renamed.columns))
    if missing:
        raise ValueError(f"Bronze is missing expected columns: {missing}")
    return renamed.select(*RAW_COLUMNS)


def to_date_any(column: str):
    """Same as the DuckDB to_date macro: ISO, then m/d/Y, then m/d/y, then the first 10 characters.
    "M/d/y" (not "M/d/yyyy") because DuckDB's %Y also accepts a short year: '03/10/26' -> year 0026
    in both engines (found by tests/test_spark_parity.py)."""
    c = F.col(column)
    return F.coalesce(F.to_date(c, "yyyy-MM-dd"), F.to_date(c, "M/d/y"), F.to_date(c, "M/d/yy"),
                      F.to_date(F.substring(c, 1, 10), "yyyy-MM-dd"))


def blank_to_null(column: str):
    trimmed = F.trim(F.col(column))
    return F.when(trimmed == "", None).otherwise(trimmed)


def clean_complaints(raw: DataFrame, product_groups: DataFrame, company_groups: DataFrame,
                     window_start: str, window_end: str) -> DataFrame:
    """Raw complaints (all text) -> one clean, typed row per complaint inside the window."""
    typed = standardise_columns(raw).select(
        F.col("complaint_id").cast("bigint").alias("complaint_id"),
        to_date_any("date_received").alias("received_date"),
        to_date_any("date_sent_to_company").alias("sent_date"),
        F.trim("product").alias("product"),
        blank_to_null("sub_product").alias("sub_product"),
        F.trim("issue").alias("issue"),
        blank_to_null("sub_issue").alias("sub_issue"),
        F.trim("company").alias("company"),
        F.upper(blank_to_null("state")).alias("state"),
        blank_to_null("zip_code").alias("zip_code"),
        F.coalesce(F.col("tags"), F.lit("")).alias("tags"),
        F.col("submitted_via"),
        F.coalesce(blank_to_null("company_response_to_consumer"), F.lit("Unknown")).alias("company_response"),
        F.col("timely_response"),
    )
    joined = (typed
              .join(F.broadcast(product_groups.select("product", "product_group")), "product", "left")
              .join(F.broadcast(company_groups.select("company", F.col("company_group").alias("mapped_group"))),
                    "company", "left"))
    days = F.datediff("sent_date", "received_date")
    group = F.col("mapped_group")
    zip3 = F.substring("zip_code", 1, 3)
    response = F.col("company_response")
    clean = joined.select(
        "complaint_id", "received_date",
        F.trunc("received_date", "month").alias("received_month"),
        F.year("received_date").alias("received_year"),
        "sent_date",
        F.when(days >= 0, days).alias("days_to_company"),          # negative gaps: keep row, blank value
        "product",
        F.coalesce(F.col("product_group"), F.col("product")).alias("product_group"),
        "sub_product", "issue", "sub_issue", "company",
        F.coalesce(group, F.lit("Other")).alias("company_group"),
        (group.isNotNull() & (group != "Credit bureau")).alias("is_peer_bank"),
        F.coalesce(group == "Credit bureau", F.lit(False)).alias("is_credit_bureau"),
        "state",
        F.col("state").isin(US_STATES).alias("is_us_state"),
        F.when(F.col("zip_code").rlike("^[0-9]{3}"), zip3).alias("zip3"),
        F.coalesce((F.col("state") == "FL") & zip3.isin(TAMPA_ZIP3), F.lit(False)).alias("is_tampa_bay"),
        "submitted_via",
        response.alias("company_response"),
        (~response.isin(OPEN_RESPONSES)).alias("is_closed"),
        response.isin(RELIEF_RESPONSES).alias("got_relief"),
        (response == "Closed with monetary relief").alias("got_monetary_relief"),
        (F.col("timely_response") == "Yes").alias("is_timely"),
        F.col("tags").like("%Older American%").alias("is_older_american"),
        F.col("tags").like("%Servicemember%").alias("is_servicemember"),
    ).where(F.col("received_date").between(F.lit(window_start).cast("date"), F.lit(window_end).cast("date")))
    # A complaint can appear more than once: keep one row per ID (same rule as the DuckDB step).
    latest = Window.partitionBy("complaint_id").orderBy(F.col("received_date").desc())
    return clean.withColumn("_rn", F.row_number().over(latest)).where("_rn = 1").drop("_rn")


def bank_monthly(silver: DataFrame) -> DataFrame:
    """Gold: the same grain and metrics as the dbt mart marts.mart_bank_monthly."""
    def count_if(condition):
        return F.count(F.when(condition, 1))
    return (silver.groupBy(F.col("received_month").alias("month"), "company_group", "product_group")
            .agg(F.count(F.lit(1)).alias("complaints"),
                 count_if(F.col("is_closed")).alias("closed"),
                 count_if(F.col("got_relief")).alias("relief"),
                 count_if(F.col("got_monetary_relief")).alias("monetary_relief"),
                 count_if(F.col("is_timely")).alias("timely"),
                 count_if(F.col("is_older_american")).alias("older_american"),
                 count_if(F.col("is_servicemember")).alias("servicemember"),
                 count_if(F.col("state") == "FL").alias("florida"),
                 count_if(F.col("is_tampa_bay")).alias("tampa_bay")))


def quality_checks(silver: DataFrame, gold: DataFrame, window_start: str, window_end: str) -> dict:
    """Row-level checks on silver + silver/gold reconciliation. Every value must be 0 except counts."""
    s = silver.agg(
        F.count(F.lit(1)).alias("silver_rows"),
        F.countDistinct("complaint_id").alias("distinct_ids"),
        F.count(F.when(F.col("complaint_id").isNull(), 1)).alias("null_ids"),
        F.count(F.when(~F.col("received_date").between(window_start, window_end), 1)).alias("out_of_window"),
        F.count(F.when(F.col("days_to_company") < 0, 1)).alias("negative_days"),
    ).first().asDict()
    g = gold.agg(F.count(F.lit(1)).alias("gold_rows"),
                 F.coalesce(F.sum("complaints"), F.lit(0)).alias("gold_complaints")).first().asDict()
    metrics = {**s, **g, "duplicate_ids": s["silver_rows"] - s["distinct_ids"]}
    failures = [name for name, bad in [
        ("silver is empty", metrics["silver_rows"] == 0),
        ("null complaint IDs", metrics["null_ids"] > 0),
        ("duplicate complaint IDs", metrics["duplicate_ids"] > 0),
        ("rows outside the window", metrics["out_of_window"] > 0),
        ("negative days_to_company", metrics["negative_days"] > 0),
        ("gold total != silver rows", metrics["gold_complaints"] != metrics["silver_rows"]),
    ] if bad]
    metrics["failed_checks"] = "; ".join(failures)
    return metrics


def run(spark: SparkSession, base: str, window_start: str, window_end: str, run_id: str) -> dict:
    base = base.rstrip("/")
    started = dt.datetime.now(dt.timezone.utc)
    bronze = spark.read.parquet(f"{base}/bronze/complaints/")
    ref = dict(header=True, escape='"')
    products = spark.read.csv(f"{base}/ref/product_groups.csv", **ref)
    companies = spark.read.csv(f"{base}/ref/company_groups.csv", **ref)

    silver_path = f"{base}/silver/complaints/"
    (clean_complaints(bronze, products, companies, window_start, window_end)
        .repartition("received_year")                          # one file per year partition
        .write.mode("overwrite").partitionBy("received_year").parquet(silver_path))
    silver = spark.read.parquet(silver_path)                  # checks + gold use what was WRITTEN
    gold = bank_monthly(silver).cache()
    gold.coalesce(1).write.mode("overwrite").parquet(f"{base}/gold/bank_monthly/")

    metrics = {"run_id": run_id, "window_start": window_start, "window_end": window_end,
               "bronze_rows": bronze.count(), **quality_checks(silver, gold, window_start, window_end)}
    metrics["status"] = "failed" if metrics["failed_checks"] else "success"
    metrics["started_at"] = started.isoformat(timespec="seconds")
    metrics["finished_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    spark.createDataFrame([metrics]).coalesce(1).write.mode("append").json(f"{base}/audit/glue_runs/")
    print("RUN METRICS", metrics)
    if metrics["failed_checks"]:
        raise RuntimeError(f"Data quality checks failed: {metrics['failed_checks']}")
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--BASE_PATH", required=True, help="s3://<bucket> on Glue, a folder locally")
    parser.add_argument("--WINDOW_START", default="2021-01-01")
    parser.add_argument("--WINDOW_END", required=True)
    parser.add_argument("--JOB_RUN_ID", default=None, help="passed automatically by Glue")
    args, _ = parser.parse_known_args()               # ignore the other arguments Glue adds
    spark = spark_session()
    run(spark, args.BASE_PATH, args.WINDOW_START, args.WINDOW_END,
        args.JOB_RUN_ID or f"local-{uuid.uuid4().hex[:8]}")
    spark.stop()


if __name__ == "__main__":
    main()
