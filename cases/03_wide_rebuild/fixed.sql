{{ config(materialized='incremental', unique_key='view_id') }}

-- The downstream model consumes only these three fields.
SELECT view_id, view_date, page_id
FROM {{ source('raw', 'page_views') }}
{% if is_incremental() %}
WHERE view_date >= DATEADD(day, -2, CURRENT_DATE())
{% endif %}
