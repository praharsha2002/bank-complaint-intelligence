# Resume bullets – Bank Complaint Intelligence

Pick 3–4 bullets for one resume. Lead with the version that matches the job title.

## Version A – Data Engineer / Analytics Engineer
**Bank Complaint Intelligence** | Python, SQL, PostgreSQL, dbt, Airflow, Docker, AWS (S3, Glue/PySpark, Athena), GitHub Actions
- Built an end-to-end pipeline for **19.9M CFPB complaints**: daily API ingestion with idempotent upserts and change detection
  (e.g. 392K inserted, 4.7K updated, 244K unchanged in one run), orchestrated in **Airflow 3** with retries and backfills.
- Modeled a **dbt star schema** (incremental fact, 5 dimensions, gold marts) with an **SCD Type 2** snapshot and **40+ tests**;
  incremental runs cut fact refresh from 142 s to under 40 s, and test failures are logged to an audit schema.
- Designed **cross-layer reconciliation** (silver = fact = gold = 18.1M rows) and found an inclusive date-range bug in the
  source API by comparing raw vs. clean counts; locked the fix in with a regression test in **GitHub Actions CI**.
- Built an **AWS S3 medallion lake** with a **Glue 5.1 PySpark** job and Athena; a CI parity test proves Spark and SQL produce
  identical output (17.7M rows, 42/42 groups), with cost guardrails keeping all queries under $0.01.

## Version B – Data Analyst / BI Analyst
**Bank Complaint Intelligence** | SQL, Python (pandas, SciPy), Power BI (DAX), Excel, PostgreSQL, dbt
- Analysed **17.7M consumer complaints** to benchmark Capital One against 4 peer banks for a VP stakeholder; found relief
  rates **4th of 5** (16.6% vs. up to 43.8%), concentrated in credit cards (22.4% vs. 42.7%).
- Separated a one-off event from the trend: a January 2025 spike (**7,601 vs. 2,201 expected, robust z = 52.8**) hid that
  underlying growth was **+30.2%**, not +8.1%; validated findings with z-tests, Fisher exact tests and Bonferroni correction.
- Built a **3-page Power BI executive dashboard** on a star schema with **26 DAX measures** (YTD, YoY excluding outage month,
  peer benchmarks, issue drill-down) showing complete months only.
- Wrote a one-page VP memo with 4 prioritised recommendations (card dispute review, incident-adjusted KPIs, outage playbook).

## One-line version (for LinkedIn headline area or a short resume)
Built an end-to-end complaint analytics platform (19.9M CFPB records): Airflow + dbt warehouse, AWS Glue/PySpark lake,
CI-tested pipeline and a Power BI dashboard benchmarking Capital One against 4 peer banks.
