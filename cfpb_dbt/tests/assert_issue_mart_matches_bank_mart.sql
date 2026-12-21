-- CF-11: the issue mart must contain exactly the same peer-bank complaints as the bank mart.
with issue_mart as (
    select coalesce(sum(complaints), 0) as complaints from {{ ref('mart_peer_issue_monthly') }}
),
bank_mart as (
    select coalesce(sum(complaints), 0) as complaints
    from {{ ref('mart_bank_monthly') }}
    where company_group in ('Capital One', 'JPMorgan Chase', 'Bank of America', 'Wells Fargo', 'Citibank')
)
select issue_mart.complaints as issue_mart_complaints, bank_mart.complaints as bank_mart_complaints
from issue_mart cross join bank_mart
where issue_mart.complaints <> bank_mart.complaints
