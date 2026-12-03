SELECT 'attendance' AS `table`, COUNT(*) AS `rows` FROM acme.attendance
UNION ALL SELECT 'audit_note', COUNT(*) FROM acme.audit_note
UNION ALL SELECT 'department', COUNT(*) FROM acme.department
UNION ALL SELECT 'employee', COUNT(*) FROM acme.employee
UNION ALL SELECT 'hike', COUNT(*) FROM acme.hike
UNION ALL SELECT 'holiday', COUNT(*) FROM acme.holiday
UNION ALL SELECT 'leave_request', COUNT(*) FROM acme.leave_request
UNION ALL SELECT 'salary', COUNT(*) FROM acme.salary
ORDER BY 1;
