CREATE TABLE acme.salary (
    id UInt32, employee_id UInt32, amount Decimal(12,2),
    currency FixedString(3), effective_on Date
) ENGINE = MergeTree ORDER BY id
