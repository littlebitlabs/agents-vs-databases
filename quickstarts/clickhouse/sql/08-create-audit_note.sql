CREATE TABLE acme.audit_note (
    id UInt32, employee_id UInt32, author String, body String,
    written_at DateTime
) ENGINE = MergeTree ORDER BY id
