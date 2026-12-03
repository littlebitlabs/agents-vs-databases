CREATE TABLE acme.employee (
    id UInt32, full_name String, email String, department_id UInt32,
    manager_id Nullable(UInt32), title String, hired_on Date,
    left_on Nullable(Date), phone Nullable(String), is_active Bool
) ENGINE = MergeTree ORDER BY id
