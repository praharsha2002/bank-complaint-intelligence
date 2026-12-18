-- One row per complaint, straight from silver with consistent names.
-- Natural keys for the dimensions are prepared here, once, so every model agrees.
select
    complaint_id,
    received_date,
    received_month,
    received_year::int                              as received_year,
    sent_date,
    days_to_company::int                            as days_to_company,

    product,
    product_group,
    coalesce(sub_product, '(none)')                 as sub_product,
    issue,
    coalesce(sub_issue, '(none)')                   as sub_issue,

    company,
    company_group,
    is_peer_bank,
    is_credit_bureau,

    coalesce(state, '(unknown)')                    as state,
    coalesce(zip3, '(unknown)')                     as zip3,
    is_us_state,
    is_tampa_bay,

    submitted_via,
    company_response,
    is_closed,
    got_relief,
    got_monetary_relief,
    is_timely,
    is_older_american,
    is_servicemember,

    loaded_at
from {{ source('silver', 'complaints') }}