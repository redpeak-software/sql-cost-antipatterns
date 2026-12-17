SELECT record_id, logged_at, operation
FROM `raw.audit_log`
ORDER BY logged_at DESC, record_id
LIMIT 100
