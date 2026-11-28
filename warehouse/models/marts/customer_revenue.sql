select
    customer_id,
    region,
    count(*) as completed_orders,
    sum(amount_usd) as revenue_usd
from {{ ref('fct_orders') }}
where status = 'completed'
group by customer_id, region
