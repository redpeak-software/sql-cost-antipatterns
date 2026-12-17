SELECT campaign_id, COUNT(*) AS impressions
FROM raw.impressions
WHERE shown_on >= DATEADD(day, -30, CURRENT_DATE())
GROUP BY campaign_id
ORDER BY impressions DESC, campaign_id
LIMIT 50
