-- Q1c Our bank (Capital One) by month: volume, 3-month moving average and change vs same month last year
WITH monthly AS (
    SELECT received_month AS month, count(*) AS complaints
    FROM complaints
    WHERE company_group = 'Capital One'
    GROUP BY 1
)
SELECT
    month,
    complaints,
    round(avg(complaints) OVER (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 0) AS moving_avg_3m,
    lag(complaints, 12) OVER (ORDER BY month)                                              AS same_month_last_year,
    round(100.0 * (complaints / lag(complaints, 12) OVER (ORDER BY month) - 1), 1)         AS yoy_pct
FROM monthly
ORDER BY month DESC
LIMIT 24;