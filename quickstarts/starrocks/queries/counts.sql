USE acme_sr;
SELECT 'attendance' AS `table`, COUNT(*) AS `rows` FROM attendance UNION ALL
SELECT 'audit_note', COUNT(*) FROM audit_note UNION ALL
SELECT 'department', COUNT(*) FROM department UNION ALL
SELECT 'employee', COUNT(*) FROM employee UNION ALL
SELECT 'hike', COUNT(*) FROM hike UNION ALL
SELECT 'holiday', COUNT(*) FROM holiday UNION ALL
SELECT 'leave_request', COUNT(*) FROM leave_request UNION ALL
SELECT 'salary', COUNT(*) FROM salary
ORDER BY `table`;
