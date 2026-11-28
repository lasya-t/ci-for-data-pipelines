select
    order_id,
    customer_id,
    plan_code,
    cast(order_ts as timestamp) as ordered_at,
    lower(status) as status,
    amount_usd
from {{ ref('raw_orders') }}
