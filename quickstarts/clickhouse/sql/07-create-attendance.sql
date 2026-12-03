CREATE TABLE acme.attendance (
    id UInt32, employee_id UInt32, on_date Date,
    hours Decimal(12,2), source String
) ENGINE = MergeTree ORDER BY id
