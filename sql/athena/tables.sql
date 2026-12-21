-- CF-10: Athena tables over the S3 data lake (metadata lives in the Glue Data Catalog).
-- ${bucket} is filled in by src/lake.py from LAKE_BUCKET in .env, so no bucket name is committed.

-- Bronze: raw complaints exactly as received (all text), one folder per received year.
CREATE EXTERNAL TABLE IF NOT EXISTS bronze_complaints (
    date_received                 string,
    product                       string,
    sub_product                   string,
    issue                         string,
    sub_issue                     string,
    company_public_response       string,
    company                       string,
    state                         string,
    zip_code                      string,
    tags                          string,
    submitted_via                 string,
    date_sent_to_company          string,
    company_response_to_consumer  string,
    timely_response               string,
    complaint_id                  string
)
PARTITIONED BY (received_year string)
STORED AS PARQUET
LOCATION 's3://${bucket}/bronze/complaints/';

-- Silver: clean, typed, one row per complaint (written by the Glue PySpark job).
CREATE EXTERNAL TABLE IF NOT EXISTS silver_complaints (
    complaint_id         bigint,
    received_date        date,
    received_month       date,
    sent_date            date,
    days_to_company      int,
    product              string,
    product_group        string,
    sub_product          string,
    issue                string,
    sub_issue            string,
    company              string,
    company_group        string,
    is_peer_bank         boolean,
    is_credit_bureau     boolean,
    state                string,
    is_us_state          boolean,
    zip3                 string,
    is_tampa_bay         boolean,
    submitted_via        string,
    company_response     string,
    is_closed            boolean,
    got_relief           boolean,
    got_monetary_relief  boolean,
    is_timely            boolean,
    is_older_american    boolean,
    is_servicemember     boolean
)
PARTITIONED BY (received_year int)
STORED AS PARQUET
LOCATION 's3://${bucket}/silver/complaints/';

-- Gold: month x company group x product group (same grain and metrics as the dbt mart).
CREATE EXTERNAL TABLE IF NOT EXISTS gold_bank_monthly (
    month            date,
    company_group    string,
    product_group    string,
    complaints       bigint,
    closed           bigint,
    relief           bigint,
    monetary_relief  bigint,
    timely           bigint,
    older_american   bigint,
    servicemember    bigint,
    florida          bigint,
    tampa_bay        bigint
)
STORED AS PARQUET
LOCATION 's3://${bucket}/gold/bank_monthly/';

-- Audit: one JSON line per Glue run (row counts + data quality results).
CREATE EXTERNAL TABLE IF NOT EXISTS audit_glue_runs (
    run_id           string,
    status           string,
    started_at       string,
    finished_at      string,
    window_start     string,
    window_end       string,
    bronze_rows      bigint,
    silver_rows      bigint,
    distinct_ids     bigint,
    duplicate_ids    bigint,
    null_ids         bigint,
    out_of_window    bigint,
    negative_days    bigint,
    gold_rows        bigint,
    gold_complaints  bigint,
    failed_checks    string
)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
LOCATION 's3://${bucket}/audit/glue_runs/';

-- Register the year folders as partitions.
MSCK REPAIR TABLE bronze_complaints;
MSCK REPAIR TABLE silver_complaints;
