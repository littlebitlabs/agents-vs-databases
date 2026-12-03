-- Which node holds the lease of each attendance range (one row from each range).
SELECT 1 AS id, lease_holder, lease_holder_locality, replicas FROM [SHOW RANGE FROM TABLE attendance FOR ROW (1)]
UNION ALL SELECT 6504, lease_holder, lease_holder_locality, replicas FROM [SHOW RANGE FROM TABLE attendance FOR ROW (6504)]
UNION ALL SELECT 13008, lease_holder, lease_holder_locality, replicas FROM [SHOW RANGE FROM TABLE attendance FOR ROW (13008)]
ORDER BY 1;
