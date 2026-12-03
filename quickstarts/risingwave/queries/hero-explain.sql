-- How RisingWave keeps the view fresh: the plan is a streaming job, not a one-off query.
EXPLAIN CREATE MATERIALIZED VIEW mv_hours_by_department AS
SELECT d.name, ROUND(AVG(a.hours), 2) AS avg_hours, COUNT(*) AS punches
FROM attendance a
JOIN employee e ON e.id = a.employee_id
JOIN department d ON d.id = e.department_id
GROUP BY d.name;
