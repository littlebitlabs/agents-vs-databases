-- attendance is 2 MB, far below the size at which CockroachDB splits a range by itself.
-- Split it by hand into 3 ranges, then give each range's lease to a different node.
ALTER TABLE attendance SPLIT AT VALUES (6504), (13008);
ALTER RANGE RELOCATE LEASE TO 2 FOR SELECT range_id FROM [SHOW RANGE FROM TABLE attendance FOR ROW (1)];
ALTER RANGE RELOCATE LEASE TO 3 FOR SELECT range_id FROM [SHOW RANGE FROM TABLE attendance FOR ROW (6504)];
ALTER RANGE RELOCATE LEASE TO 1 FOR SELECT range_id FROM [SHOW RANGE FROM TABLE attendance FOR ROW (13008)];
