-- 03 Recent months: is the latest month complete? (complaints are published with a delay)
SELECT
    date_trunc('month', to_date("Date received"))::DATE AS month,
    count(*)                                             AS complaints,
    count(DISTINCT to_date("Date received"))             AS days_with_data
FROM complaints
GROUP BY 1
ORDER BY 1 DESC
LIMIT 8;