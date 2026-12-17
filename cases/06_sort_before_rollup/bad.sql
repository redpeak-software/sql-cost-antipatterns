WITH recent AS (
    SELECT campaign_id, shown_on, placement_id
    FROM raw.impressions
    WHERE shown_on >= DATEADD(day, -30, CURRENT_DATE())
    ORDER BY shown_on DESC, placement_id
)
SELECT campaign_id, COUNT(*) AS impressions
FROM recent
GROUP BY campaign_id
ORDER BY impressions DESC, campaign_id
LIMIT 50
