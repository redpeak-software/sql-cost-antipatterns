{{ config(materialized='incremental', unique_key='order_id') }}

SELECT order_id, status, updated_at
FROM {{ source('raw', 'order_updates') }}
{% if is_incremental() %}
WHERE updated_at >= DATEADD(day, -3, CURRENT_DATE())
{% endif %}
QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY updated_at DESC) = 1
