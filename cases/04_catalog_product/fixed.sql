-- A basket can have multiple lines for one SKU. Products has one row per SKU.
WITH basket_skus AS (
    SELECT b.basket_id, item.value:sku::VARCHAR AS sku
    FROM raw.baskets AS b,
    LATERAL FLATTEN(input => b.items) AS item
    GROUP BY b.basket_id, item.value:sku::VARCHAR
)
SELECT b.basket_id, b.sku, p.category_id
FROM basket_skus AS b
JOIN catalog.products AS p ON p.sku = b.sku
