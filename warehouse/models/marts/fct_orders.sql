select
    o.order_id,
    o.customer_id,
    o.ordered_at,
    o.status,
    o.amount_usd,
    p.plan_name,
    c.region
from {{ ref('stg_orders') }} as o
inner join {{ ref('plans') }} as p on o.plan_code = p.plan_code
inner join {{ ref('stg_customers') }} as c on o.customer_id = c.customer_id
