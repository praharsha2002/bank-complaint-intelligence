# CF-10: AWS S3 data lake (medallion) + Glue PySpark + Athena

```mermaid
flowchart LR
    A[(DuckDB raw<br/>19.9M complaints)] -->|export_bronze.py<br/>Parquet, all text| B[S3 bronze/]
    B -->|Glue 5.1 PySpark job<br/>same rules as CF-3 SQL| C[S3 silver/<br/>partitioned by year]
    C --> D[S3 gold/bank_monthly]
    C --> E[S3 audit/glue_runs<br/>row counts + DQ checks]
    B & C & D & E -.->|Glue Data Catalog| F[Athena SQL<br/>1 GB scan limit]
```

| Layer | Path | Format | Written by |
|---|---|---|---|
| Bronze | `s3://YOUR-BUCKET/bronze/complaints/received_year=YYYY/` | Parquet (zstd), every column text | `src/export_bronze.py` + `src/lake.py deploy` |
| Silver | `s3://YOUR-BUCKET/silver/complaints/received_year=YYYY/` | Parquet (snappy), typed, one row per complaint | Glue job `cfpb-lake-bronze-to-gold` |
| Gold | `s3://YOUR-BUCKET/gold/bank_monthly/` | Parquet | Glue job |
| Audit | `s3://YOUR-BUCKET/audit/glue_runs/` | JSON lines | Glue job |

## Cost controls
| Control | Where |
|---|---|
| Glue job: 2 × G.1X workers (the minimum), 20-minute timeout, 0 retries, 1 concurrent run | `src/lake.py job_definition()`, unit-tested |
| Athena workgroup cancels any query scanning more than 1 GB | `src/lake.py deploy` |
| Parquet + year partitions: queries read only the columns and years they need | `sql/athena/queries/01` vs `02` |
| Athena results expire after 7 days; unfinished uploads after 1 day | S3 lifecycle rules |
| Zero-spend AWS Budget alert | AWS Billing console |
| Everything removed with one command | `python src/lake.py teardown --yes` |

## Teardown checklist
1. `python src/lake.py teardown --yes` (Glue job, Glue database + tables, Athena workgroup, S3 bucket)
2. IAM → Roles → delete `AWSGlueServiceRole-cfpb`
3. IAM → Users → `cfpb-dev` → Security credentials → deactivate and delete the access key
4. CloudWatch → Log groups → delete the `/aws-glue/jobs/...` log groups
5. Billing → Bills: check the month shows $0.00 charged
