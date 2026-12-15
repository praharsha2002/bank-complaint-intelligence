-- Q2b Our fastest-rising issues: biggest increase Jan-Nov 2026 vs Jan-Nov 2025 (Capital One)
WITH by_issue AS (
    SELECT
        product_group,
        issue,
        count(*) FILTER (WHERE received_year = 2025) AS ytd_2025,
        count(*) FILTER (WHERE received_year = 2026) AS ytd_2026
    FROM complaints
    WHERE company_group = 'Capital One'
      AND month(received_date) <= 11
      AND received_year IN (2025, 2026)
    GROUP BY 1, 2
)
SELECT
    product_group,
    issue,
    ytd_2025,
    ytd_2026,
    ytd_2026 - ytd_2025                                    AS added,
    round(100.0 * (ytd_2026 / nullif(ytd_2025, 0) - 1), 1) AS growth_pct
FROM by_issue
ORDER BY added DESC
LIMIT 10;