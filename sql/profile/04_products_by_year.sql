-- 04 Products by year: have product names changed over time? (complaints per product per year, 2017+)
PIVOT (
    SELECT "Product" AS product, year(to_date("Date received")) AS yr
    FROM complaints
    WHERE to_date("Date received") >= DATE '2017-01-01'
)
ON yr
USING count(*)
ORDER BY product;