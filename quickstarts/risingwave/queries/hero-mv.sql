-- RisingWave as hero: a materialized view over 19,511 attendance rows.
-- RisingWave keeps it up to date as rows arrive. There is no REFRESH command to run.
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_hours_by_department AS
SELECT d.name, ROUND(AVG(a.hours), 2) AS avg_hours, COUNT(*) AS punches
FROM attendance a
JOIN employee e ON e.id = a.employee_id
JOIN department d ON d.id = e.department_id
GROUP BY d.name;
