-- Rows per layer: raw bronze (all years) vs clean silver (2021 onwards, one row per complaint)
SELECT (SELECT count(*) FROM bronze_complaints)                          AS bronze_rows,
       (SELECT count(*) FROM bronze_complaints WHERE received_year BETWEEN '2021' AND '2099') AS bronze_rows_2021_on,
       (SELECT count(*) FROM silver_complaints)                          AS silver_rows,
       (SELECT sum(complaints) FROM gold_bank_monthly)                   AS gold_complaints;
