-- Turn attendance into a hypertable, partitioned by day of attendance in 30-day chunks.
-- A hypertable's unique indexes must include the partition column, so the key becomes (id, on_date).
ALTER TABLE attendance DROP CONSTRAINT attendance_pkey, ADD PRIMARY KEY (id, on_date);
SELECT create_hypertable('attendance', by_range('on_date', INTERVAL '1 month'), migrate_data => true);
