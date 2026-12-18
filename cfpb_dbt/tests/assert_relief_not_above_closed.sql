-- Logic check on the gold mart: relief can only be given on closed complaints.
select *
from {{ ref('mart_bank_monthly') }}
where relief > closed or monetary_relief > relief