{{ config(materialized='incremental', unique_key='event_id', full_refresh=false) }}

SELECT event_id, received_at, event_type
FROM {{ source('raw', 'events') }}
{% if is_incremental() %}
WHERE received_at >= DATEADD(day, -1, CURRENT_DATE())
{% endif %}
