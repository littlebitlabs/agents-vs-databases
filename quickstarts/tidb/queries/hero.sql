-- Average presence hours per department: one aggregation over 19,511 attendance rows,
-- read from the columnar replica (the hint asks for TiFlash; drop it to let the optimizer choose).
USE acme;
SELECT /*+ READ_FROM_STORAGE(TIFLASH[a, e, d]) */ d.name, ROUND(AVG(a.hours), 2) AS avg_hours, COUNT(*) AS punches
FROM acme.attendance a
JOIN acme.employee e ON e.id = a.employee_id
JOIN acme.department d ON d.id = e.department_id
GROUP BY d.name ORDER BY avg_hours DESC, d.name;
