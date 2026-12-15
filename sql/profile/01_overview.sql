-- 01 Overview: size, duplicate IDs and date range
SELECT
    count(*)                                         AS total_rows,
    count(DISTINCT "Complaint ID")                   AS distinct_complaint_ids,
    count(*) - count(DISTINCT "Complaint ID")        AS duplicate_id_rows,
    min(to_date("Date received"))                    AS first_received,
    max(to_date("Date received"))                    AS last_received,
    count(*) FILTER (WHERE to_date("Date received") IS NULL) AS unreadable_dates
FROM complaints;