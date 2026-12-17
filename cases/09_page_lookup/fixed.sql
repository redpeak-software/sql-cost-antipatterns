-- Sessions are partitioned on started_at. Each click belongs to one page.
SELECT s.session_id, c.click_id, p.section
FROM `raw.sessions` AS s
CROSS JOIN UNNEST(s.clicks) AS c
JOIN `catalog.pages` AS p ON p.page_id = c.page_id
WHERE DATE(s.started_at) = DATE '2026-10-01'
