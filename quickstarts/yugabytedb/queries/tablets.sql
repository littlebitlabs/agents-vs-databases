-- Behind that query: attendance's 3 tablets, the node leading each, its replicas, and the rows whose hashed id falls in it.
SELECT m.start_hash_code AS hash_from, m.end_hash_code AS hash_to, m.leader,
       array_length(m.replicas, 1) AS replicas,
       (SELECT COUNT(*) FROM attendance a
         WHERE yb_hash_code(a.id) >= m.start_hash_code AND yb_hash_code(a.id) < m.end_hash_code) AS "rows"
FROM yb_tablet_metadata m
WHERE m.db_name = current_database() AND m.relname = 'attendance'
ORDER BY 1;
