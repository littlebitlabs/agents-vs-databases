-- Hours per department per month, written against the base tables.
-- StarRocks answers it from attendance_monthly (see hero-explain.sql).
USE acme_sr;
SELECT d.name AS department, date_trunc('month', a.on_date) AS month,
       COUNT(*) AS punches, SUM(a.hours) AS hours
FROM attendance a
JOIN employee e ON e.id = a.employee_id
JOIN department d ON d.id = e.department_id
WHERE a.on_date >= '2026-01-01'
GROUP BY d.name, date_trunc('month', a.on_date)
ORDER BY month, department
LIMIT 12;
