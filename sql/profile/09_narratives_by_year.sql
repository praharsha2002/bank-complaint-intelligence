-- 09 Narratives by year: share of complaints with published consumer text
SELECT
    year(to_date("Date received")) AS yr,
    count(*) AS complaints,
    round(100.0 * count(nullif(trim("Consumer complaint narrative"), '')) / count(*), 1) AS pct_with_narrative
FROM complaints
GROUP BY 1
ORDER BY 1;