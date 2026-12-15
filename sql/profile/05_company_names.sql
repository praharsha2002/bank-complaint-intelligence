-- 05 Company names: exact spellings for our 5 banks and the 3 credit bureaus
SELECT "Company" AS company, count(*) AS complaints
FROM complaints
WHERE upper("Company") SIMILAR TO '.*(CAPITAL ONE|JPMORGAN|BANK OF AMERICA|WELLS FARGO|CITIBANK|CITIGROUP|EQUIFAX|EXPERIAN|TRANSUNION).*'
GROUP BY 1
ORDER BY 2 DESC;