-- every amount in the fact table must match the raw order it came from
select o.order_id
from {{ ref('fct_orders') }} as o
inner join {{ ref('raw_orders') }} as r on o.order_id = r.order_id
where abs(o.amount_usd - r.amount_usd) > 0.001
