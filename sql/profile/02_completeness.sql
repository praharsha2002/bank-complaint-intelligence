-- 02 Completeness: % of rows that are empty (NULL or blank) in each column
-- COLUMNS(*) repeats the expression for every column (a DuckDB "star expression").
SELECT round(100.0 * (count(*) - count(nullif(trim(COLUMNS(*)), ''))) / count(*), 1)
FROM complaints;