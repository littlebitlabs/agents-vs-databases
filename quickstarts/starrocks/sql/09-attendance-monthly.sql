-- StarRocks hero: an asynchronous materialized view that rolls 19,511 attendance rows
-- up to department x month. StarRocks refreshes it in the background when the base
-- tables change, and the optimizer rewrites matching queries to read it.
USE acme_sr;
DROP MATERIALIZED VIEW IF EXISTS attendance_monthly;
CREATE MATERIALIZED VIEW attendance_monthly
DISTRIBUTED BY HASH(department_id)
REFRESH ASYNC
AS
SELECT e.department_id,
       d.name AS department,
       date_trunc('month', a.on_date) AS month,
       COUNT(*) AS punches,
       SUM(a.hours) AS hours
FROM attendance a
JOIN employee e ON e.id = a.employee_id
JOIN department d ON d.id = e.department_id
GROUP BY e.department_id, d.name, date_trunc('month', a.on_date);
REFRESH MATERIALIZED VIEW attendance_monthly WITH SYNC MODE;
