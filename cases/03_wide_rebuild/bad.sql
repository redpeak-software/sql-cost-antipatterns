{{ config(materialized='table') }}

SELECT *
FROM {{ source('raw', 'page_views') }}
