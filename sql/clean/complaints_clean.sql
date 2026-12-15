-- CF-3: one clean, typed row per complaint, inside the analysis window.
-- Uses: complaints (raw, all text), product_groups and company_groups (mapping tables
-- loaded from ref/*.csv by src/clean_complaints.py), and the window_start / window_end
-- variables set by that script.
CREATE OR REPLACE TEMP VIEW complaints_clean AS
WITH typed AS (
    SELECT
        CAST("Complaint ID" AS BIGINT)                              AS complaint_id,
        to_date("Date received")                                    AS received_date,
        to_date("Date sent to company")                             AS sent_date,
        trim("Product")                                             AS product,
        nullif(trim("Sub-product"), '')                             AS sub_product,
        trim("Issue")                                               AS issue,
        nullif(trim("Sub-issue"), '')                               AS sub_issue,
        trim("Company")                                             AS company,
        upper(nullif(trim("State"), ''))                            AS state,
        nullif(trim("ZIP code"), '')                                AS zip_code,
        coalesce("Tags", '')                                        AS tags,
        "Submitted via"                                             AS submitted_via,
        coalesce(nullif(trim("Company response to consumer"), ''), 'Unknown') AS company_response,
        "Timely response?"                                          AS timely_response
    FROM complaints
)
SELECT
    t.complaint_id,
    t.received_date,
    date_trunc('month', t.received_date)::DATE                      AS received_month,
    year(t.received_date)                                           AS received_year,
    t.sent_date,
    -- negative gaps are data errors: keep the row, but blank the timing value
    CASE WHEN date_diff('day', t.received_date, t.sent_date) >= 0
         THEN date_diff('day', t.received_date, t.sent_date) END    AS days_to_company,

    t.product,
    coalesce(p.product_group, t.product)                            AS product_group,
    t.sub_product,
    t.issue,
    t.sub_issue,

    t.company,
    coalesce(c.company_group, 'Other')                              AS company_group,
    c.company_group IS NOT NULL AND c.company_group <> 'Credit bureau' AS is_peer_bank,
    coalesce(c.company_group = 'Credit bureau', false)              AS is_credit_bureau,

    t.state,
    t.state IN ('AL','AK','AZ','AR','CA','CO','CT','DE','DC','FL','GA','HI','ID','IL','IN','IA','KS','KY',
                'LA','ME','MD','MA','MI','MN','MS','MO','MT','NE','NV','NH','NJ','NM','NY','NC','ND','OH',
                'OK','OR','PA','RI','SC','SD','TN','TX','UT','VT','VA','WA','WV','WI','WY')
                                                                    AS is_us_state,
    CASE WHEN regexp_matches(t.zip_code, '^[0-9]{3}') THEN left(t.zip_code, 3) END AS zip3,
    coalesce(t.state = 'FL' AND left(t.zip_code, 3) IN ('335', '336', '337', '346'), false)
                                                                    AS is_tampa_bay,

    t.submitted_via,
    t.company_response,
    t.company_response NOT IN ('In progress', 'Untimely response', 'Unknown') AS is_closed,
    t.company_response IN ('Closed with monetary relief', 'Closed with non-monetary relief',
                           'Closed with relief')                    AS got_relief,
    t.company_response = 'Closed with monetary relief'              AS got_monetary_relief,
    t.timely_response = 'Yes'                                       AS is_timely,
    t.tags LIKE '%Older American%'                                  AS is_older_american,
    t.tags LIKE '%Servicemember%'                                   AS is_servicemember
FROM typed AS t
LEFT JOIN product_groups AS p ON t.product = p.product
LEFT JOIN company_groups AS c ON t.company = c.company
WHERE t.received_date BETWEEN getvariable('window_start') AND getvariable('window_end');