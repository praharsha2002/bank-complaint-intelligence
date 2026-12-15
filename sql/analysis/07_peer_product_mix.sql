-- Q3b Product mix per bank (Jan-Nov 2026): % of each bank's complaints by product
PIVOT (
    SELECT
        company_group AS bank,
        product_group,
        round(100.0 * count(*) / sum(count(*)) OVER (PARTITION BY company_group), 1) AS pct
    FROM complaints
    WHERE is_peer_bank AND received_year = 2026
    GROUP BY 1, 2
)
ON bank
USING first(pct)
ORDER BY product_group;