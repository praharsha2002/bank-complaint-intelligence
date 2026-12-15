-- Q4b Tampa Bay: our top 5 issues there (Jan-Nov 2026) vs the same issues' share for us nationally
WITH ours AS (
    SELECT product_group, issue, is_tampa_bay
    FROM complaints
    WHERE company_group = 'Capital One' AND received_year = 2026
),
tampa AS (
    SELECT product_group, issue, count(*) AS tampa_complaints
    FROM ours WHERE is_tampa_bay
    GROUP BY 1, 2
),
national AS (
    -- share of ALL our national complaints, computed before the join
    SELECT product_group, issue,
           round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct_of_national
    FROM ours
    GROUP BY 1, 2
)
SELECT
    t.product_group,
    t.issue,
    t.tampa_complaints,
    round(100.0 * t.tampa_complaints / sum(t.tampa_complaints) OVER (), 1) AS pct_of_tampa,
    n.pct_of_national
FROM tampa AS t
JOIN national AS n USING (product_group, issue)
ORDER BY t.tampa_complaints DESC
LIMIT 5;