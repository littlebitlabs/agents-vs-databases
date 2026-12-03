-- HTAP: add a columnar (TiFlash) replica next to the row store. Same tables, same SQL.
-- TiDB Cloud Starter always keeps 2 replicas and adjusts this 1 to 2 by itself.
ALTER TABLE acme.attendance SET TIFLASH REPLICA 1;
ALTER TABLE acme.employee   SET TIFLASH REPLICA 1;
ALTER TABLE acme.department SET TIFLASH REPLICA 1;
