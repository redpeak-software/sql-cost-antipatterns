-- One category per basket and SKU. DISTINCT cannot recover the missing key.
SELECT DISTINCT b.basket_id, item.value:sku::VARCHAR AS sku, p.category_id
FROM raw.baskets AS b
CROSS JOIN catalog.products AS p,
LATERAL FLATTEN(input => b.items) AS item
