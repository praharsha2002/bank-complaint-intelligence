-- SCD Type 2: keeps the HISTORY of each peer-bank complaint's company response.
-- The CFPB updates complaints after publishing them ("In progress" -> "Closed with relief").
-- Each change closes the old row (dbt_valid_to) and adds a new current row (dbt_valid_to IS NULL).
{% snapshot snap_complaint_response %}
{{ config(
    unique_key = 'complaint_id',
    strategy = 'check',
    check_cols = ['company_response', 'is_timely'],
) }}
select
    complaint_id,
    company_group,
    product_group,
    received_date,
    company_response,
    is_timely,
    got_relief
from {{ source('silver', 'complaints') }}
where is_peer_bank
{% endsnapshot %}