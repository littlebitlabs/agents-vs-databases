-- Make the load re-runnable: the continuous aggregate depends on attendance,
-- so it goes first. The dataset file drops and recreates the 8 tables.
CREATE EXTENSION IF NOT EXISTS timescaledb;
DROP MATERIALIZED VIEW IF EXISTS attendance_monthly;
