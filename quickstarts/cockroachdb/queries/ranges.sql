-- Behind that query: attendance's ranges, the node holding each lease, and the nodes holding a replica.
SELECT start_key, end_key, lease_holder, lease_holder_locality, replicas
FROM [SHOW RANGES FROM TABLE attendance WITH DETAILS]
ORDER BY range_id;

-- Rows in each of the three ranges (the split points are ids 6504 and 13008).
SELECT CASE WHEN id < 6504 THEN '1: id < 6504' WHEN id < 13008 THEN '2: 6504 to 13007' ELSE '3: id >= 13008' END AS "range",
       COUNT(*) AS "rows"
FROM attendance GROUP BY 1 ORDER BY 1;
