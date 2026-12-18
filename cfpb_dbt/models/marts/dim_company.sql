-- One row per company named in a complaint, with our benchmark grouping.
select distinct
    {{ surrogate_key(['company']) }}           as company_key,
    company,
    company_group,
    is_peer_bank,
    is_credit_bureau
from {{ ref('stg_complaints') }}