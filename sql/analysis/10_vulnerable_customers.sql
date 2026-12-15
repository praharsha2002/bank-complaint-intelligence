-- Q5 Vulnerable customers: Older American and Servicemember complaints per year at the 5 banks (Jan-Nov)
SELECT
    received_year                                                         AS yr,
    count(*)                                                              AS peer_bank_complaints,
    count(*) FILTER (WHERE is_older_american)                             AS older_american,
    count(*) FILTER (WHERE is_servicemember)                              AS servicemember,
    round(100.0 * count(*) FILTER (WHERE is_servicemember) / count(*), 2) AS pct_servicemember,
    count(*) FILTER (WHERE is_servicemember AND company_group = 'Capital One') AS servicemember_capital_one,
    round(100.0 * count(*) FILTER (WHERE is_servicemember AND company_group = 'Capital One')
          / count(*) FILTER (WHERE company_group = 'Capital One'), 2)     AS pct_servicemember_capital_one
FROM complaints
WHERE is_peer_bank AND month(received_date) <= 11
GROUP BY 1
ORDER BY 1;