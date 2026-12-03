-- The hypertable's chunks. INTERVAL '1 month' gives 30-day chunks, not calendar months.
SELECT chunk_name, range_start::date AS range_start, range_end::date AS range_end
FROM timescaledb_information.chunks
WHERE hypertable_name = 'attendance'
ORDER BY range_start;
