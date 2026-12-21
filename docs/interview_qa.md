# Interview Q&A – Bank Complaint Intelligence

Answer in this order: **situation → what I did → result (number) → what I learned.** Keep each under 2 minutes.

### 1. Walk me through the project.
A VP wanted to know whether Capital One's complaints were under control versus four peer banks. I profiled 19.9M public
CFPB complaints, cleaned them with one SQL rule set, loaded a Postgres warehouse, modeled a dbt star schema with tests and
an SCD2 snapshot, automated daily API loads in Airflow, added CI, rebuilt the transformation in PySpark on AWS, and
delivered a Power BI dashboard and a memo. The headline: growth is +30% once you remove a one-off January outage month,
and the relief gap versus peers sits in credit cards.

### 2. What was the hardest bug?
My daily loads produced almost twice as many raw rows as clean rows: 1,249,684 vs. 640,999. I traced it to the API's
`date_received_max` being inclusive, so every one-day request also fetched the next day. I fixed the parameters
(min = max = the same day) and wrote a regression test; when I reintroduced the bug on purpose, CI failed immediately.

### 3. How do you make loads idempotent?
Upsert on the complaint ID with `ON CONFLICT DO UPDATE … WHERE (old columns) IS DISTINCT FROM (new columns)`, so unchanged
rows are not touched. Rerunning the same day gives 0 inserted, 0 updated. Every run is logged in an audit table on a
separate connection, so even failed runs are recorded.

### 4. Why a star schema, and why SCD Type 2?
The star schema keeps facts narrow and lets BI tools filter by date, bank, product and geography consistently. Complaints
change status after they're filed (e.g. "In progress" → "Closed with monetary relief"), so the snapshot keeps history
instead of overwriting it; 438 complaints showed tracked changes after one incremental run.

### 5. How do you know the numbers are right?
Three layers: dbt tests (not-null, accepted values, relationships, custom non-negative and business-rule tests), a
reconciliation step that requires silver = fact = gold (18,101,749 each), and a parity test where Spark and SQL must
produce identical rows. A dbt not-null test even caught 3 groups of complaints with no issue in the source; I labelled them
rather than dropping them, so totals still reconcile.

### 6. Why both DuckDB/Postgres and Spark?
DuckDB was fastest for profiling and cleaning on one machine; Postgres serves the warehouse and BI. I rebuilt the
transformation in PySpark on AWS Glue to show it scales horizontally. The parity test guarantees both engines apply the
same rules; it caught a two-digit-year date difference before it reached AWS.

### 7. How did you control cloud cost?
Two Glue workers with a 20-minute timeout and no retries, a 1 GB per-query scan limit on the Athena workgroup, Parquet
with year partitions, lifecycle rules, a zero-spend budget, and a one-command teardown. All six Athena queries together
cost about $0.0003.

### 8. Tell me about an analytical judgment call.
Capital One's complaints were up 8.1% year to date, which looked mild. A robust z-score showed January 2025 was 52.8
deviations above normal, driven by one checking-account issue. Excluding the January 2025 spike gave +30.2%, so the real
trend was much worse than the headline. I report both numbers and say why.

### 9. How did you check that differences between banks were real?
Two-proportion z-tests on relief rates with Wilson confidence intervals, Fisher exact tests for small groups (e.g. Tampa
Bay, n = 31), and Bonferroni correction because I tested many pairs. Example: JPMorgan's 0.7-point gap was statistically
significant but practically a tie, so I didn't make it a recommendation.

### 10. What would you do next?
Normalise complaints by customer or account counts, add the CFPB complaint narratives for text classification of dispute
reasons, alert automatically when a robust z-score crosses a threshold, and move the dashboard to a scheduled refresh from
the warehouse.

---
**Questions to ask them:** How do your analysts and engineers share the definition of a metric? What does data quality
monitoring look like today? What would success look like in my first 90 days?
