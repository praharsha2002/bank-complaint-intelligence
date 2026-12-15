-- 11 Credit bureau share by year: why the bank benchmark excludes Equifax, Experian and TransUnion
SELECT
    year(to_date("Date received")) AS yr,
    count(*) AS complaints,
    round(100.0 * count(*) FILTER (
        WHERE upper("Company") SIMILAR TO '.*(EQUIFAX|EXPERIAN|TRANSUNION).*') / count(*), 1) AS pct_credit_bureaus
FROM complaints
GROUP BY 1
ORDER BY 1;