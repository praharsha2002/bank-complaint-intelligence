-- 06 Category values: every value of the small "choice" columns, with counts
-- COLUMNS('regex') picks only the columns that EXIST in this download (the CFPB has
-- removed some, e.g. "Consumer disputed?"), and UNPIVOT stacks them into field/value rows.
WITH choices AS (
    SELECT COLUMNS('^(Company response to consumer|Timely response\?|Submitted via|Tags|Consumer consent provided\?|Consumer disputed\?)$')
    FROM complaints
)
SELECT field, coalesce(nullif(trim(value), ''), '(blank)') AS value, count(*) AS rows
FROM choices
UNPIVOT INCLUDE NULLS (value FOR field IN (COLUMNS(*)))
GROUP BY ALL
ORDER BY field, rows DESC;