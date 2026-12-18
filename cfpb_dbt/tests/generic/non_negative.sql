-- Custom generic test: the column must never be negative (NULLs are allowed).
{% test non_negative(model, column_name) %}
select {{ column_name }}
from {{ model }}
where {{ column_name }} < 0
{% endtest %}