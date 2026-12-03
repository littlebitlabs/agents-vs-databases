CREATE TABLE acme.holiday (
    id UInt32, name String, region String, observed Date
) ENGINE = MergeTree ORDER BY id
