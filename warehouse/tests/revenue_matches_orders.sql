-- total revenue in the mart must equal completed order amounts in the fact table
select 1
from (select sum(revenue_usd) as r from {{ ref('customer_revenue') }}) as a
cross join (select sum(amount_usd) as o from {{ ref('fct_orders') }} where status = 'completed') as b
where abs(a.r - b.o) > 0.01
