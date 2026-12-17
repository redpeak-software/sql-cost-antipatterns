-- Preview the newest 100 records from an unclustered audit log.
WITH recent AS (
    SELECT *
    FROM `raw.audit_log`
    ORDER BY logged_at DESC, record_id
)
SELECT * FROM recent
LIMIT 100
