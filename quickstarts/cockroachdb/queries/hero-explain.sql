-- The same query with EXPLAIN ANALYZE: one plan, distributed over the nodes that hold the leases.
EXPLAIN ANALYZE
SELECT d.name, ROUND(AVG(a.hours), 2) AS avg_hours, COUNT(*) AS punches
FROM attendance a
JOIN employee e ON e.id = a.employee_id
JOIN department d ON d.id = e.department_id
GROUP BY d.name ORDER BY avg_hours DESC, d.name;
