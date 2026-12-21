-- CF-11: peer banks x month x product group x issue. Feeds the Power BI "Issue drill-down" page
-- (e.g. the Jan 2025 checking-account spike, the fastest-growing card issues).
select
    received_month                                   as month,
    company_group,
    product_group,
    coalesce(issue, '(unknown)')                     as issue,
    count(*)                                         as complaints,
    count(*) filter (where is_closed)                as closed,
    count(*) filter (where got_relief)               as relief,
    count(*) filter (where is_timely)                as timely
from {{ ref('stg_complaints') }}
where is_peer_bank
group by 1, 2, 3, 4
