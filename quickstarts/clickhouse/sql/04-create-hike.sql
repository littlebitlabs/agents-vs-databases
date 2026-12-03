CREATE TABLE acme.hike (
    id UInt32, employee_id UInt32, pct Decimal(12,2),
    reason String, effective_on Date
) ENGINE = MergeTree ORDER BY id
