-- Partitioned by event_date, a stored UTC date derived from event_ts.
SELECT event_type, COUNT(*) AS events
FROM `raw.events`
WHERE DATE(event_ts) = DATE '2026-10-01'
GROUP BY event_type
