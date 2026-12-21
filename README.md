# Bank Complaint Intelligence

![CI](https://github.com/praharsha2002/bank-complaint-intelligence/actions/workflows/ci.yml/badge.svg)

**An end-to-end data platform and analysis of 19.9 million CFPB consumer complaints, built to answer one VP's question:**
*"Are Capital One's complaints under control, and how do we compare with the other big banks?"*

It covers the whole path a real data team owns: ingestion from a public API, a tested warehouse with a dimensional model,
orchestration, data quality and reconciliation, a cloud data lake with Spark, CI, statistics and an executive dashboard.

| | |
|---|---|
| **Data** | CFPB Consumer Complaint Database (public): 19,870,247 complaints, Dec 2011 – Dec 2026 |
| **Focus** | Capital One vs. JPMorgan Chase, Bank of America, Wells Fargo, Citibank (Jan 2021 – Nov 2026) |
| **Stack** | Python · SQL · DuckDB · PostgreSQL 17 · dbt 1.11 · Apache Airflow 3 · Docker · AWS S3 / Glue 5.1 (PySpark) / Athena · pytest · GitHub Actions · Power BI |
| **Stakeholder** | "Maria Alvarez", VP Customer Experience (role-play) – see the [VP memo](docs/vp_memo.md) |

---

## Key findings

| # | Finding | Evidence |
|---|---|---|
| 1 | **Capital One's complaint growth is real, not just one bad month.** YTD complaints +8.1%, but **+30.2% excluding the January 2025 spike**, because January 2025 was inflated by a one-off spike. | CF-4, CF-5 |
| 2 | **The January 2025 spike was a single operational event.** 7,601 complaints vs. 2,201 expected (robust z = 52.8), driven by checking-account "Managing an account" (4,474 vs. 163), coinciding with a widely reported third-party processing outage. | CF-5 |
| 3 | **Capital One gives relief less often than most peers:** 16.6% of closed complaints, **4th of 5** (Citibank 43.8%, Bank of America 30.4%, Wells Fargo 20.4%, JPMorgan Chase 15.9%). | CF-4 |
| 4 | **The gap is concentrated in credit cards:** card relief 22.4% vs. 42.7% (Citibank) and 38.8% (Bank of America). The JPMorgan gap is statistically significant but practically a tie. | CF-5 (two-proportion z-tests, Bonferroni) |
| 5 | **Fastest-growing issue: "Problem with a purchase shown on your statement", +146%** (1,891 → 4,649) – a dispute-handling signal. | CF-4 |
| 6 | **Older Americans are a growing share** of Capital One complaints: 6.64% → 8.11% (significant). | CF-5 |

*Complaint counts are not normalised by customer numbers, and CFPB complaints are not verified by the CFPB; see Limitations.*

---

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        BULK[(CFPB bulk CSV<br/>19.9M rows)]
        API[CFPB API<br/>daily, 30-day lookback]
    end
    subgraph Local["Laptop / Docker"]
        DUCK[(DuckDB<br/>profiling + cleaning)]
        BRONZE[bronze files<br/>one CSV per day]
        PG[(PostgreSQL 17<br/>silver.complaints)]
        DBT[dbt: staging → star schema<br/>SCD2 snapshot · 40+ tests]
        AUDIT[(audit schema<br/>load runs · test failures<br/>reconciliation)]
        AF[Airflow 3<br/>daily DAG + retries]
    end
    subgraph AWS["AWS (built, measured, torn down)"]
        S3B[S3 bronze] --> GLUE[Glue 5.1 PySpark] --> S3S[S3 silver / gold]
        S3S --> ATH[Athena]
    end
    BULK --> DUCK --> PG
    API --> BRONZE --> PG
    PG --> DBT --> PBI[Power BI<br/>executive dashboard]
    DBT --> AUDIT
    AF -. orchestrates .-> API & DBT
    DUCK --> S3B
```

```mermaid
flowchart LR
    ingest[ingest_cfpb_api<br/>extract → clean → upsert] --> snap[dbt_snapshot<br/>SCD Type 2]
    snap --> build[dbt_build<br/>models + tests]
    build --> rec[reconcile_layers<br/>silver = fact = gold]
    ingest --> fresh[dbt_source_freshness]
```

**Star schema (dbt):** `fact_complaints` (incremental) with `dim_date`, `dim_company`, `dim_product`, `dim_issue`,
`dim_geography`; gold marts `mart_bank_monthly` and `mart_peer_issue_monthly`; SCD2 snapshot of company responses for the
five peer banks.

---

## What each part demonstrates

| Ticket | Built | Numbers |
|---|---|---|
| CF-1 – CF-3 | Business questions, profiling (11 SQL checks), cleaning rules in one SQL file reused everywhere | 19,870,247 rows profiled, 0 duplicate IDs; 17,703,430 clean rows; Parquet 126.8 MB vs. 6.5 GB in Postgres |
| CF-4 – CF-5 | 10 analysis queries; statistics: Wilson intervals, two-proportion z-tests, robust z (median/MAD), Fisher exact, Bonferroni | Findings above |
| CF-6 | PostgreSQL warehouse in Docker, streamed `COPY`, atomic table swap, audit log of every load | ~117K rows/s load; idempotent reruns |
| CF-7 | dbt star schema, surrogate keys, incremental fact, SCD2 snapshot, failures stored in `audit` | 40 tests pass; incremental no-op 26–37 s vs. 142 s full |
| CF-8 | Daily API ingestion with upsert + change detection, Airflow DAG (retries, backfill), cross-layer reconciliation | One run: 392,051 inserted · 4,675 updated · 244,273 unchanged; silver = fact = gold = 18,101,749 |
| CF-9 | Pipeline package, pytest, GitHub Actions (unit job → Postgres + dbt + reconciliation job) | Regression test locks in a real API date-range bug |
| CF-10 | S3 medallion lake, Glue 5.1 PySpark job, Athena, cost guardrails, one-command teardown | Spark on AWS = DuckDB locally: 17,703,430 rows, 42/42 groups match; all Athena queries ≈ $0.0003 |
| CF-11 | Power BI: star-schema model, 26 DAX measures, 3 pages (executive summary, peer benchmark, issue drill-down) | Complete months only; YoY excl. the outage month |

### Engineering highlights
- **Found and fixed a real source bug:** the CFPB API's `date_received_max` is *inclusive*, so day-by-day pulls double-counted.
  Caught by comparing bronze (1,249,684) with clean (640,999) rows; locked in with a regression test.
- **Idempotent, incremental loads:** `INSERT … ON CONFLICT DO UPDATE … WHERE (old) IS DISTINCT FROM (new)`; rerunning a day changes 0 rows.
- **History, not just state:** SCD2 snapshot shows complaints moving e.g. from "In progress" to "Closed with monetary relief".
- **Two engines, one set of rules:** a CI parity test runs the PySpark job and the DuckDB SQL on the same rows and requires identical output
  (it caught a two-digit-year parsing difference).
- **Data quality is logged, not printed:** every load run, dbt test failure and reconciliation check lands in the `audit` schema.
- **Cost-aware cloud:** 2 Glue workers, 20-min timeout, no retries, 1 GB Athena scan limit, lifecycle rules, zero-spend budget, `teardown --yes`.

---

## Screenshots

| | |
|---|---|
| Airflow DAG run | ![](docs/airflow_dag_success.png) |
| dbt lineage | ![](docs/dbt_lineage.png) |
| SCD2 history | ![](docs/scd2_history.png) |
| Reconciliation | ![](docs/audit_reconciliation.png) |
| CI (both jobs green) | ![](docs/ci_success.png) |
| Glue job | ![](docs/glue_job_success.png) |
| Spark vs. DuckDB parity | ![](docs/lake_parity_pass.png) |
| Power BI – executive summary | ![](docs/powerbi_exec_summary.png) |

---

## Run it yourself

```bash
git clone https://github.com/praharsha2002/bank-complaint-intelligence && cd bank-complaint-intelligence
python -m venv .venv && .venv\Scripts\activate          # Windows (use source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
copy .env.example .env                                     # fill in your own passwords
docker compose up -d                                       # PostgreSQL warehouse + Airflow (http://localhost:8081)
pytest                                                     # unit tests
```
Then trigger the `cfpb_daily_pipeline` DAG in Airflow. The AWS lake is optional: see [docs/cf10_aws_lake.md](docs/cf10_aws_lake.md)
(`python src/lake.py deploy | run-job | tables | queries | parity | teardown --yes`).

## Repository layout
```
src/            pipeline package (cfpb_pipeline/) + command-line scripts
sql/            profiling, cleaning, analysis, warehouse init, Athena DDL + queries
cfpb_dbt/       dbt project: staging, star schema, marts, snapshot, tests
dags/           Airflow DAG
glue/           PySpark job for AWS Glue
tests/          pytest (unit, Spark parity, cost guardrails)
powerbi/        dashboard (.pbix), theme, DAX measures
docs/           findings, data dictionary, VP memo, screenshots
```

## Limitations
- Complaint volumes are **not normalised** by customer or account numbers, so they show trends and mix, not risk per customer.
- CFPB complaints are consumer-submitted and **not verified**; companies' responses are self-reported.
- "Relief" depends on how each bank closes complaints; differences can partly reflect process, not only outcomes.
- The January 2025 outage link is an inference from timing and issue mix, not a confirmed root cause.

## Author
**Praharsha Pinenty** – M.S. Computer Engineering, University of South Florida (Dec 2026) ·
[GitHub](https://github.com/praharsha2002) · [LinkedIn](https://www.linkedin.com/in/praharsha-pinenty/)