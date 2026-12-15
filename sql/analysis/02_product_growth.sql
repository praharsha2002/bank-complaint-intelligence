-- Q1b Product growth outside the credit bureaus: Jan-Nov 2026 vs Jan-Nov 2025, fastest growers first
WITH by_product AS (
    SELECT
        product_group,
        count(*) FILTER (WHERE received_year = 2025) AS ytd_2025,
        count(*) FILTER (WHERE received_year = 2026) AS ytd_2026
    FROM complaints
    WHERE NOT is_credit_bureau
      AND month(received_date) <= 11
      AND received_year IN (2025, 2026)
    GROUP BY 1
)
SELECT
    product_group,
    ytd_2025,
    ytd_2026,
    ytd_2026 - ytd_2025                                   AS change,
    round(100.0 * (ytd_2026 / nullif(ytd_2025, 0) - 1), 1) AS growth_pct,
    rank() OVER (ORDER BY ytd_2026 - ytd_2025 DESC)       AS rank_by_added_complaints
FROM by_product
WHERE ytd_2025 >= 1000              -- ignore tiny products, where % growth is noise
ORDER BY change DESC;