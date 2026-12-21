-- Peer banks: relief rate over the whole window, from the small gold table (cheapest way to answer)
SELECT company_group,
       sum(complaints)                                                    AS complaints,
       sum(closed)                                                        AS closed,
       sum(relief)                                                        AS relief,
       round(100.0 * sum(relief) / nullif(sum(closed), 0), 1)             AS relief_pct_of_closed,
       round(100.0 * sum(timely) / nullif(sum(complaints), 0), 1)         AS timely_pct
FROM gold_bank_monthly
WHERE company_group IN ('Capital One', 'JPMorgan Chase', 'Bank of America', 'Wells Fargo', 'Citibank')
GROUP BY 1
ORDER BY relief_pct_of_closed DESC;
