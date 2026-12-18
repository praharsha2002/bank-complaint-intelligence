-- Reconciliation: for every company group, the fact table must hold exactly as many
-- complaints as silver. Any row returned is a mismatch (and is stored in the audit schema).
with silver as (
    select company_group, count(*) as silver_rows
    from {{ source('silver', 'complaints') }}
    group by 1
),
fact as (
    select c.company_group, count(*) as fact_rows
    from {{ ref('fact_complaints') }} as f
    join {{ ref('dim_company') }} as c using (company_key)
    group by 1
)
select coalesce(s.company_group, f.company_group) as company_group, s.silver_rows, f.fact_rows
from silver as s
full outer join fact as f using (company_group)
where s.silver_rows is distinct from f.fact_rows