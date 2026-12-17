{{ config(materialized='table', snowflake_warehouse='lookup_xs') }}

SELECT category_id, parent_category_id, display_order
FROM catalog.categories
WHERE is_active
