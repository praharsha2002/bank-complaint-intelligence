-- 10 Days from CFPB receipt to the company: typical, slow and impossible (negative) cases
WITH lag AS (
    SELECT date_diff('day', to_date("Date received"), to_date("Date sent to company")) AS days
    FROM complaints
)
SELECT
    median(days)                            AS median_days,
    quantile_cont(days, 0.95)               AS p95_days,
    max(days)                               AS max_days,
    count(*) FILTER (WHERE days < 0)        AS negative_days,
    count(*) FILTER (WHERE days IS NULL)    AS missing
FROM lag;