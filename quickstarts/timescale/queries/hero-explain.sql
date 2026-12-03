-- One month only: the plan reads the chunks that hold March, not the whole table.
EXPLAIN (COSTS OFF)
SELECT COUNT(*) FROM attendance WHERE on_date >= DATE '2026-03-01' AND on_date < DATE '2026-04-01';
