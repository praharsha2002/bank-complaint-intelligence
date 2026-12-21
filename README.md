# Bank Complaint Intelligence

**End-to-end data platform on 19.9M CFPB consumer complaints that benchmarks Capital One against four peer banks, from API ingestion to an executive Power BI dashboard.**

[![CI](https://github.com/praharsha2002/bank-complaint-intelligence/actions/workflows/ci.yml/badge.svg)](https://github.com/praharsha2002/bank-complaint-intelligence/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-PostgreSQL%2017-4169E1?logo=postgresql&logoColor=white)
![dbt](https://img.shields.io/badge/dbt-1.11-FF694B?logo=dbt&logoColor=white)
![Airflow](https://img.shields.io/badge/Airflow-3-017CEE?logo=apacheairflow&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-S3%20%7C%20Glue%20%7C%20Athena-FF9900?logo=amazonwebservices&logoColor=white)
![Spark](https://img.shields.io/badge/PySpark-3.5-E25A1C?logo=apachespark&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-DAX-F2C811?logo=powerbi&logoColor=black)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

## Business problem
A VP of Customer Experience needs to know whether the bank's complaints are under control and how it compares with
JPMorgan Chase, Bank of America, Wells Fargo and Citibank. Public CFPB data is large (19.9M rows), messy and updated
daily, so the answer needs a reliable pipeline, not a one-off spreadsheet. *(The stakeholder is a role-play; the data is real.)*

## Architecture
```mermaid
flowchart LR
    API["CFPB API<br/>daily, 30-day lookback"] --> BR["Bronze files<br/>one CSV per day"]
    BULK[("CFPB bulk CSV<br/>19.9M rows")] --> DUCK["DuckDB<br/>profiling + cleaning"]
    BR --> UP["Python upsert<br/>change detection"]
    DUCK --> PG
    UP --> PG[("PostgreSQL 17<br/>silver")]
    PG --> DBT["dbt star schema<br/>SCD2 snapshot + tests"]
    DBT --> GOLD[("Gold marts")]
    GOLD --> PBI["Power BI<br/>3-page dashboard"]
    DBT --> AUD[("Audit schema<br/>runs, test failures,<br/>reconciliation")]
    AF["Airflow 3<br/>retries + backfill"] -.-> UP & DBT
    DUCK --> S3["S3 bronze"] --> GLUE["Glue 5.1<br/>PySpark"] --> S3G["S3 silver + gold"] --> ATH["Athena"]
    CI["GitHub Actions<br/>pytest + dbt build"] -.-> DBT
```

## Key results
| Area | Result |
|---|---|
| Scale | **19,870,247** complaints profiled (0 duplicate IDs); **17,703,430** clean rows in the Jan 2021 – Nov 2026 window |
| Bug caught | Source API's `date_received_max` is inclusive: bronze **1,249,684** vs clean **640,999** rows exposed double-counting; fixed and locked with a regression test |
| Incremental loads | One daily run: **392,051** inserted · **4,675** updated · **244,273** unchanged; rerunning a day changes **0** rows |
| Data quality | **40+ dbt tests**; failures stored in an audit schema; silver = fact = gold = **18,101,749** rows on every run |
| Performance | Incremental dbt fact refresh under **40 s** vs **142 s** full; Parquet **126.8 MB** vs **6.5 GB** in Postgres |
| Cloud parity | PySpark on AWS Glue and DuckDB SQL produce identical output: **17,703,430** rows, **42/42** groups match |
| Cloud cost | All Athena queries together ≈ **$0.0003**; full teardown with one command |
| Business insight | Underlying growth **+30%** once a one-off Jan 2025 outage spike is removed (spike: 7,601 vs 2,201 expected, robust z = 52.8); Capital One's relief rate ranks **4th of 5**, driven by credit cards |

📄 One-page findings for the VP: [docs/vp_memo.md](docs/vp_memo.md)

## Screenshots
| Power BI: executive summary | Power BI: issue drill-down |
|---|---|
| ![](docs/powerbi_exec_summary.png) | ![](docs/powerbi_issue_drilldown.png) |
| **Airflow DAG** | **dbt lineage** |
| ![](docs/airflow_dag_success.png) | ![](docs/dbt_lineage.png) |
| **Spark vs. DuckDB parity on AWS** | **CI: unit + integration jobs** |
| ![](docs/lake_parity_pass.png) | ![](docs/ci_success.png) |

## Data model
```mermaid
erDiagram
    fact_complaints }o--|| dim_date : date_key
    fact_complaints }o--|| dim_company : company_key
    fact_complaints }o--|| dim_product : product_key
    fact_complaints }o--|| dim_issue : issue_key
    fact_complaints }o--|| dim_geography : geography_key
    fact_complaints {
        bigint complaint_id PK
        date date_key FK
        uuid company_key FK
        uuid product_key FK
        uuid issue_key FK
        uuid geography_key FK
        int days_to_company
        text company_response
        bool got_relief
        bool is_timely
    }
```
Grain: one row per complaint (incremental, delete+insert on `complaint_id`). Gold marts: `mart_bank_monthly`, `mart_peer_issue_monthly`.
SCD Type 2 snapshot `snap_complaint_response` tracks status changes for the five peer banks.

## Tech stack
| Layer | Tools |
|---|---|
| Ingestion | Python (requests, retries), CFPB REST API, DuckDB |
| Storage | PostgreSQL 17 (Docker), Amazon S3 (Parquet, medallion layout) |
| Transformation | dbt 1.11 (staging, star schema, incremental, SCD2), PySpark on AWS Glue 5.1 |
| Orchestration | Apache Airflow 3 (retries, backfill, source freshness) |
| Quality and testing | dbt tests, reconciliation checks, pytest, GitHub Actions |
| Query and BI | SQL, Amazon Athena, Power BI (DAX), SciPy statistics |

Built using AWS services covered in my [AWS Certified Data Engineer – Associate](https://www.credly.com/users/praharsha-pinenty) certification (S3, Glue, Athena).

## Project structure
```
├── src/                 ingestion + reconciliation (cfpb_pipeline package), lake CLI
├── sql/                 profiling, cleaning, analysis, warehouse init, Athena DDL + queries
├── cfpb_dbt/            dbt project: staging, marts, snapshot, tests
├── dags/                Airflow DAG
├── glue/                PySpark job for AWS Glue
├── tests/               pytest: unit, Spark parity, cost guardrails
├── powerbi/             dashboard (.pbix), theme, DAX measures
├── docs/                VP memo, data dictionary, screenshots
└── docker-compose.yml   PostgreSQL warehouse + Airflow
```

## How to run
```bash
git clone https://github.com/praharsha2002/bank-complaint-intelligence.git
cd bank-complaint-intelligence
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                     # set your own passwords
docker compose up -d                                     # PostgreSQL + Airflow UI at http://localhost:8081
pytest                                                   # unit tests
```
Trigger the `cfpb_daily_pipeline` DAG in Airflow. Optional AWS lake: `python src/lake.py deploy | run-job | tables | queries | parity | teardown --yes`
([guide](docs/cf10_aws_lake.md)).

## What I learned
- **Compare layers, don't trust loads.** A raw-vs-clean row-count gap exposed an inclusive date filter in a government API; reconciliation now runs after every load.
- **Idempotency is a design choice.** Upserts that only touch changed rows (`IS DISTINCT FROM`) make reruns and backfills safe.
- **Two engines need one test.** A CI parity test between Spark and SQL caught a two-digit-year parsing difference before it reached AWS.
- **Separate the event from the trend.** A robust z-score showed a single outage month was hiding growth 4× larger than the headline.

## Future improvements
- Normalise complaint counts by customer numbers to compare risk, not just volume
- Classify complaint narratives with NLP to find dispute reasons
- Alert automatically when a bank's robust z-score crosses a threshold
- Scheduled Power BI refresh from the warehouse; infrastructure as code (Terraform) for the AWS lake

---
**Praharsha Pinenty** · [LinkedIn](https://www.linkedin.com/in/praharsha-pinenty/) · [GitHub](https://github.com/praharsha2002) · Data: [CFPB Consumer Complaint Database](https://www.consumerfinance.gov/data-research/consumer-complaints/) (public) · MIT License
