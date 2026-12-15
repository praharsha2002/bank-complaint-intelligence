-- 07 States: values that are not one of the 50 states + DC (territories, military, blanks)
WITH us(code) AS (
    SELECT unnest(['AL','AK','AZ','AR','CA','CO','CT','DE','DC','FL','GA','HI','ID','IL','IN','IA','KS','KY',
                   'LA','ME','MD','MA','MI','MN','MS','MO','MT','NE','NV','NH','NJ','NM','NY','NC','ND','OH',
                   'OK','OR','PA','RI','SC','SD','TN','TX','UT','VT','VA','WA','WV','WI','WY'])
)
SELECT coalesce(nullif(trim("State"), ''), '(blank)') AS state, count(*) AS complaints
FROM complaints
WHERE coalesce(trim("State"), '') NOT IN (SELECT code FROM us)
GROUP BY 1
ORDER BY 2 DESC;