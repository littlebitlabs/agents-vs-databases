-- Attendance per month: time_bucket over all 19,511 rows of the hypertable.
SELECT time_bucket('1 month', on_date) AS month,
       COUNT(*)                         AS punches,
       ROUND(AVG(hours), 2)             AS avg_hours
FROM attendance
GROUP BY 1 ORDER BY 1;
