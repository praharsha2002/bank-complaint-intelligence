-- One row per calendar day of the analysis window, with the attributes reports group by.
select
    d::date                                   as date_key,
    extract(year from d)::int                 as year,
    extract(quarter from d)::int              as quarter,
    extract(month from d)::int                as month,
    to_char(d, 'Mon')                         as month_name,
    to_char(d, 'YYYY-MM')                     as year_month,
    date_trunc('month', d)::date              as month_start,
    extract(isodow from d)::int               as day_of_week,     -- 1 = Monday
    extract(isodow from d) in (6, 7)          as is_weekend
from generate_series(date '2021-01-01', (current_date + interval '1 year')::date, interval '1 day') as d