-- How each table is stored: seven small tables are colocated (one shared tablet),
-- attendance is hash-sharded on id into 3 tablets.
SELECT c.relname AS "table", p.num_tablets AS tablets, p.num_hash_key_columns AS hash_keys, p.is_colocated AS colocated
FROM pg_class c, yb_table_properties(c.oid) p
WHERE c.relnamespace = 'public'::regnamespace AND c.relkind = 'r'
ORDER BY 1;
