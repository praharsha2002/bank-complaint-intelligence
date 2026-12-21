-- Capital One checking "Managing an account" complaints by month, Jul 2024 to Jun 2025 (the Jan 2025 spike)
SELECT received_month,
       count(*) AS complaints
FROM silver_complaints
WHERE received_year IN (2024, 2025)
  AND company_group = 'Capital One'
  AND product = 'Checking or savings account'
  AND issue = 'Managing an account'
  AND received_month BETWEEN DATE '2024-07-01' AND DATE '2025-06-01'
GROUP BY 1
ORDER BY 1;
