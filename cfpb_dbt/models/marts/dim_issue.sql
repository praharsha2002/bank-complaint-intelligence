-- One row per issue / sub-issue: what the complaint was about.
select distinct
    {{ surrogate_key(['issue', 'sub_issue']) }}     as issue_key,
    issue,
    sub_issue
from {{ ref('stg_complaints') }}