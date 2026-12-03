SELECT setval(pg_get_serial_sequence('department', 'id'), (SELECT MAX(id) FROM department)) AS department_last_id;
SELECT setval(pg_get_serial_sequence('employee', 'id'), (SELECT MAX(id) FROM employee)) AS employee_last_id;
SELECT setval(pg_get_serial_sequence('salary', 'id'), (SELECT MAX(id) FROM salary)) AS salary_last_id;
SELECT setval(pg_get_serial_sequence('hike', 'id'), (SELECT MAX(id) FROM hike)) AS hike_last_id;
SELECT setval(pg_get_serial_sequence('holiday', 'id'), (SELECT MAX(id) FROM holiday)) AS holiday_last_id;
SELECT setval(pg_get_serial_sequence('leave_request', 'id'), (SELECT MAX(id) FROM leave_request)) AS leave_request_last_id;
SELECT setval(pg_get_serial_sequence('attendance', 'id'), (SELECT MAX(id) FROM attendance)) AS attendance_last_id;
SELECT setval(pg_get_serial_sequence('audit_note', 'id'), (SELECT MAX(id) FROM audit_note)) AS audit_note_last_id;
