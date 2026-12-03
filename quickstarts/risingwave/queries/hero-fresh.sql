-- One new punch for an employee in Platform, then read the view again. No refresh in between.
\echo -- before
SELECT * FROM mv_hours_by_department WHERE name = 'Platform';
INSERT INTO attendance (id, employee_id, on_date, hours, source)
SELECT 19512, MIN(e.id), DATE '2026-11-30', 12.00, 'badge'
FROM employee e JOIN department d ON d.id = e.department_id WHERE d.name = 'Platform';
FLUSH;
\echo -- after one INSERT
SELECT * FROM mv_hours_by_department WHERE name = 'Platform';
DELETE FROM attendance WHERE id = 19512;
FLUSH;
\echo -- after the DELETE that puts the table back
SELECT * FROM mv_hours_by_department WHERE name = 'Platform';
