-- One row per product / sub-product, with the CF-3 product group (2023 renames merged).
select distinct
    {{ surrogate_key(['product', 'sub_product']) }} as product_key,
    product,
    sub_product,
    product_group
from {{ ref('stg_complaints') }}