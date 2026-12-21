-- Capital One by month in 2026, filtering on the partition column: Athena reads ONLY the 2026 folder
SELECT received_month,
       count(*)                                                                AS complaints,
       count_if(got_relief)                                                    AS relief,
       round(100.0 * count_if(got_relief) / nullif(count_if(is_closed), 0), 1) AS relief_pct_of_closed
FROM silver_complaints
WHERE received_year = 2026
  AND company_group = 'Capital One'
GROUP BY 1
ORDER BY 1;
