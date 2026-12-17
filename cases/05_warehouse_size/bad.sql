{{ config(materialized='table', snowflake_warehouse='batch_xl') }}

SELECT category_id, parent_category_id, display_order
FROM catalog.categories
WHERE is_active
