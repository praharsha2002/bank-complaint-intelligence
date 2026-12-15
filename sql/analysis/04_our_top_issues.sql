-- Q2a Root causes: our top 3 issues inside each of our 4 biggest products (Jan-Nov 2026)
WITH ours AS (
    SELECT product_group, issue, count(*) AS complaints
    FROM complaints
    WHERE company_group = 'Capital One' AND received_year = 2026
    GROUP BY 1, 2
),
top_products AS (
    SELECT product_group
    FROM ours
    GROUP BY 1
    ORDER BY sum(complaints) DESC
    LIMIT 4
),
ranked AS (
    SELECT
        o.product_group,
        o.issue,
        o.complaints,
        round(100.0 * o.complaints / sum(o.complaints) OVER (PARTITION BY o.product_group), 1) AS pct_of_product,
        row_number() OVER (PARTITION BY o.product_group ORDER BY o.complaints DESC)            AS issue_rank,
        sum(o.complaints) OVER (PARTITION BY o.product_group)                                  AS product_total
    FROM ours AS o
    JOIN top_products USING (product_group)
)
SELECT product_group, issue_rank, issue, complaints, pct_of_product
FROM ranked
WHERE issue_rank <= 3
ORDER BY product_total DESC, product_group, issue_rank;