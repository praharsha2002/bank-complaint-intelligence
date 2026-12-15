-- Q4a Florida (Jan-Nov 2026): each bank's Florida and Tampa Bay complaints, and Florida's share of its total
SELECT
    company_group                                                      AS bank,
    count(*)                                                           AS all_complaints,
    count(*) FILTER (WHERE state = 'FL')                               AS florida,
    count(*) FILTER (WHERE is_tampa_bay)                               AS tampa_bay,
    round(100.0 * count(*) FILTER (WHERE state = 'FL') / count(*), 1)  AS pct_florida,
    round(100.0 * count(*) FILTER (WHERE is_tampa_bay)
          / nullif(count(*) FILTER (WHERE state = 'FL'), 0), 1)        AS pct_of_florida_in_tampa_bay
FROM complaints
WHERE is_peer_bank AND received_year = 2026
GROUP BY 1
ORDER BY florida DESC;