CREATE TABLE acme.department (
    id UInt32, name String, cost_centre String,
    head_email Nullable(String), created_at DateTime
) ENGINE = MergeTree ORDER BY id
