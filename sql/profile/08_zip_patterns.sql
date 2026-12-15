-- 08 ZIP code patterns: 9 = any digit (shows masked ZIPs like 336XX and bad values)
SELECT
    coalesce(regexp_replace(nullif(trim("ZIP code"), ''), '[0-9]', '9', 'g'), '(blank)') AS pattern,
    count(*) AS complaints
FROM complaints
GROUP BY 1
ORDER BY 2 DESC
LIMIT 10;