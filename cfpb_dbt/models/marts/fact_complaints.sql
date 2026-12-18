-- Grain: one row per complaint. Built INCREMENTALLY: after the first full build,
-- each run only processes complaints loaded since the last run (loaded_at), and
-- replaces any complaint that changed (delete+insert on complaint_id).
{{ config(
    materialized = 'incremental',
    unique_key = 'complaint_id',
    incremental_strategy = 'delete+insert',
    on_schema_change = 'append_new_columns',
    indexes = [
        {'columns': ['complaint_id'], 'unique': True},
        {'columns': ['date_key']},
        {'columns': ['company_key']}
    ]
) }}

select
    complaint_id,
    received_date                                   as date_key,
    {{ surrogate_key(['company']) }}                as company_key,
    {{ surrogate_key(['product', 'sub_product']) }} as product_key,
    {{ surrogate_key(['issue', 'sub_issue']) }}     as issue_key,
    {{ surrogate_key(['state', 'zip3']) }}          as geography_key,
    sent_date,
    days_to_company,
    submitted_via,
    company_response,
    is_closed,
    got_relief,
    got_monetary_relief,
    is_timely,
    is_older_american,
    is_servicemember,
    loaded_at
from {{ ref('stg_complaints') }}

{% if is_incremental() %}
where loaded_at > (select max(loaded_at) from {{ this }})
{% endif %}