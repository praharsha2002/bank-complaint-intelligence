-- Q1a Market trend: complaints per year by segment (Jan-Nov of each year, so 2026 compares fairly)
WITH yearly AS (
    SELECT
        received_year AS yr,
        count(*) FILTER (WHERE is_credit_bureau)                   AS credit_bureaus,
        count(*) FILTER (WHERE is_peer_bank)                       AS peer_banks,
        count(*) FILTER (WHERE NOT is_credit_bureau AND NOT is_peer_bank) AS other_companies,
        count(*)                                                   AS total
    FROM complaints
    WHERE month(received_date) <= 11
    GROUP BY 1
)
SELECT
    yr,
    credit_bureaus,
    peer_banks,
    other_companies,
    total,
    round(100.0 * credit_bureaus / total, 1)                           AS pct_credit_bureaus,
    round(100.0 * (peer_banks / lag(peer_banks) OVER (ORDER BY yr) - 1), 1) AS peer_banks_yoy_pct
FROM yearly
ORDER BY yr;