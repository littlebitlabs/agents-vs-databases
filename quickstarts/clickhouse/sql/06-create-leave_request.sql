CREATE TABLE acme.leave_request (
    id UInt32, employee_id UInt32, kind String, status String,
    start_on Date, end_on Date, days UInt16, note Nullable(String)
) ENGINE = MergeTree ORDER BY id
