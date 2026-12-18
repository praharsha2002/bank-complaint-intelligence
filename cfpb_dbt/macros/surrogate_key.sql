-- Stable surrogate key: the MD5 hash of the natural key columns, stored as a 16-byte UUID.
-- The same values always give the same key, so dimensions can be rebuilt and the
-- incremental fact table never needs a join to find its keys.
{% macro surrogate_key(columns) -%}
    md5(
        {%- for col in columns -%}
            coalesce(cast({{ col }} as text), '~null~'){% if not loop.last %} || '|' || {% endif %}
        {%- endfor -%}
    )::uuid
{%- endmacro %}