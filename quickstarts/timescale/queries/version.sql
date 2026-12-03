SELECT split_part(version(), ' on ', 1) AS postgres,
       (SELECT extversion FROM pg_extension WHERE extname = 'timescaledb') AS timescaledb;
