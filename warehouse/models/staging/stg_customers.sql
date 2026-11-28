select
    customer_id,
    full_name,
    region,
    cast(signup_date as date) as signed_up_on
from {{ ref('raw_customers') }}
