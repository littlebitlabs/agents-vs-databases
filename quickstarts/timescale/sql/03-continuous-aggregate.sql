-- A continuous aggregate: the monthly roll-up of attendance, kept by TimescaleDB.
CREATE MATERIALIZED VIEW attendance_monthly
WITH (timescaledb.continuous) AS
SELECT time_bucket('1 month', on_date) AS month,
       COUNT(*)                         AS punches,
       ROUND(AVG(hours), 2)             AS avg_hours,
       SUM(hours)                       AS total_hours
FROM attendance
GROUP BY 1;
