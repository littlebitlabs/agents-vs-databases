-- The same roll-up, read from the continuous aggregate.
SELECT month, punches, avg_hours, total_hours FROM attendance_monthly ORDER BY month;
