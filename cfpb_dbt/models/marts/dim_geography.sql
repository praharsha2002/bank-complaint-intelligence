-- One row per state + 3-digit ZIP prefix, with the US-state and Tampa Bay flags.
select distinct
    {{ surrogate_key(['state', 'zip3']) }}          as geography_key,
    state,
    zip3,
    is_us_state,
    is_tampa_bay
from {{ ref('stg_complaints') }}