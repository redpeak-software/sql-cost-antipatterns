-- One staging row per SKU for this snapshot. The target spans years.
MERGE `mart.inventory` AS t
USING (
    SELECT sku, snapshot_date, units
    FROM `staging.daily_inventory`
    WHERE snapshot_date = DATE '2026-10-01'
) AS s
ON t.sku = s.sku AND t.snapshot_date = s.snapshot_date
   AND t.snapshot_date = DATE '2026-10-01'
WHEN MATCHED THEN UPDATE SET units = s.units
WHEN NOT MATCHED THEN INSERT (sku, snapshot_date, units)
VALUES (s.sku, s.snapshot_date, s.units)
