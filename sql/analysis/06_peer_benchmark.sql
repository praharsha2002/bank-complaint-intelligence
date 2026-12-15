-- Q3a Peer benchmark (Jan-Nov 2026): growth and outcome rates per bank, ranked on relief rate
WITH banks AS (
    SELECT
        company_group AS bank,
        count(*) FILTER (WHERE received_year = 2026)                                  AS ytd_2026,
        count(*) FILTER (WHERE received_year = 2025)                                  AS ytd_2025,
        count(*) FILTER (WHERE received_year = 2026 AND is_closed)                    AS closed_2026,
        count(*) FILTER (WHERE received_year = 2026 AND got_relief)                   AS relief_2026,
        count(*) FILTER (WHERE received_year = 2026 AND got_monetary_relief)          AS money_2026,
        count(*) FILTER (WHERE received_year = 2026 AND is_timely)                    AS timely_2026
    FROM complaints
    WHERE is_peer_bank
      AND month(received_date) <= 11
      AND received_year IN (2025, 2026)
    GROUP BY 1
)
SELECT
    bank,
    ytd_2026                                                   AS complaints_2026,
    round(100.0 * (ytd_2026 / ytd_2025 - 1), 1)                AS growth_pct,
    round(100.0 * relief_2026 / closed_2026, 1)                AS relief_rate_pct,
    round(100.0 * money_2026 / closed_2026, 1)                 AS monetary_relief_pct,
    round(100.0 * timely_2026 / ytd_2026, 1)                   AS timely_pct,
    dense_rank() OVER (ORDER BY relief_2026 / closed_2026 DESC) AS relief_rank
FROM banks
ORDER BY relief_rank;