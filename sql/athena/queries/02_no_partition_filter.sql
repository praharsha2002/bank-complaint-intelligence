-- The SAME question filtered on received_date instead of the partition: Athena must read every year (compare MB scanned with 01)
SELECT received_month,
       count(*)                                                                AS complaints,
       count_if(got_relief)                                                    AS relief,
       round(100.0 * count_if(got_relief) / nullif(count_if(is_closed), 0), 1) AS relief_pct_of_closed
FROM silver_complaints
WHERE year(received_date) = 2026
  AND company_group = 'Capital One'
GROUP BY 1
ORDER BY 1;
