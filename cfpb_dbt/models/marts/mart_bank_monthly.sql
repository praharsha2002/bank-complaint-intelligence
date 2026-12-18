-- Gold layer: one row per month x company group x product group, with additive counts.
-- Small and fast: feeds Power BI (CF-11) and the S3 gold folder (CF-10).
-- Rates are computed in the report from these counts (never average percentages).
select
    d.month_start                                        as month,
    c.company_group,
    p.product_group,
    count(*)                                             as complaints,
    count(*) filter (where f.is_closed)                  as closed,
    count(*) filter (where f.got_relief)                 as relief,
    count(*) filter (where f.got_monetary_relief)        as monetary_relief,
    count(*) filter (where f.is_timely)                  as timely,
    count(*) filter (where f.is_older_american)          as older_american,
    count(*) filter (where f.is_servicemember)           as servicemember,
    count(*) filter (where g.state = 'FL')               as florida,
    count(*) filter (where g.is_tampa_bay)               as tampa_bay
from {{ ref('fact_complaints') }} as f
join {{ ref('dim_date') }}      as d on f.date_key = d.date_key
join {{ ref('dim_company') }}   as c on f.company_key = c.company_key
join {{ ref('dim_product') }}   as p on f.product_key = p.product_key
join {{ ref('dim_geography') }} as g on f.geography_key = g.geography_key
group by 1, 2, 3