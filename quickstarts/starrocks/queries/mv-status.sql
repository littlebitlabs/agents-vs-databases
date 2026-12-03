USE acme_sr;
SELECT TABLE_NAME, REFRESH_TYPE, IS_ACTIVE FROM information_schema.materialized_views
WHERE TABLE_SCHEMA = 'acme_sr';
SELECT COUNT(*) AS mv_rows, COUNT(DISTINCT department_id) AS departments, COUNT(DISTINCT month) AS months
FROM attendance_monthly;
