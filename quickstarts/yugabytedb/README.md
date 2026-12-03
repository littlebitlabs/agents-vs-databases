# YugabyteDB + Minimal quickstart

Load a small HR dataset into a three-node YugabyteDB cluster, look at the tablets behind an ordinary SQL query, stop a node and ask again. Then serve the same tables as governed REST and MCP APIs with [Minimal](https://littlebitlabs.com). Every command's real output is in `transcripts/`.

Tested on YugabyteDB 2026.1.3.1 two ways: three nodes in Docker (`yugabytedb/yugabyte:2026.1.3.1-b6`, replication factor 3) and a free YugabyteDB Aeon Sandbox (one node, TLS).

## What you need

- Docker with about 4 GB of memory free for the three nodes.
- A Postgres client: `ysqlsh` or `psql`. Without one, the scripts run `ysqlsh` from the YugabyteDB image.
- A running Minimal Core with Studio (for part 2).

## Part 1: YugabyteDB

1. Start the cluster and wait until all three nodes are healthy:

   ```bash
   docker compose up -d --wait
   ```

2. Put the connection in your environment (never on a command line):

   ```bash
   export YB_HOST=127.0.0.1 YB_USER=yugabyte YB_PASSWORD= YB_TLS=off
   # a cluster with TLS: leave YB_TLS unset; add YB_CA=/path/to/root.crt for sslmode=verify-full
   ```

3. Load the data. 8 tables, 22,444 rows. Safe to re-run.

   ```bash
   ./load-acme.sh
   ./ysql.sh < queries/layout.sql     # 7 colocated tables, attendance in 3 tablets
   ```

4. Run one query, then look behind it:

   ```bash
   ./ysql.sh < queries/hero.sql           # average hours per department
   ./ysql.sh < queries/hero-explain.sql   # EXPLAIN (ANALYZE, DIST): reads sent to storage
   ./ysql.sh < queries/tablets.sql        # 3 tablets: leader, replicas, rows in each
   ```

5. Stop a node and ask again:

   ```bash
   docker compose stop yb3
   ./ysql.sh < queries/hero.sql           # same answer
   ./ysql.sh < queries/tablets.sql        # the tablet yb3 led has a new leader
   docker compose start yb3
   ```

### On YugabyteDB Aeon instead

A free Sandbox cluster is one node, so skip step 5. Assign an IP allow list to the cluster first, then:

```bash
export YB_HOST=us-east-1.<cluster-id>.aws.yugabyte.cloud YB_USER=admin YB_PASSWORD='...'
# optional: YB_CA=/path/to/root.crt for sslmode=verify-full (default is sslmode=require)
./load-acme.sh
```

The same ten files loaded in 47 s from a laptop to us-east-1. The Sandbox allows 15 connections: keep Minimal's pool below that.

### What differs from Postgres

The original Postgres file loads into YSQL unchanged. `convert-acme.py` exists for three reasons:

- **Speed.** One `INSERT` per row is one round trip per row. Loading the file as it is took 52 s on this cluster; batched, 12 s.
- **Primary keys are hash-sharded by default.** `id SERIAL PRIMARY KEY` becomes `PRIMARY KEY (id HASH)`: good for spreading writes, not for `ORDER BY id` range scans. The schema says `HASH` out loud on `attendance` and uses a range index (`employee_id ASC, on_date ASC`) where order matters.
- **Every table gets its own tablets by default.** Seven of these tables have under 1,600 rows. The database is created `WITH COLOCATION = true`, so they share one tablet; `attendance` opts out and is split into 3.

`SERIAL` works. The converter writes ids explicitly (so they match the Postgres original on any topology) and then moves each sequence past them with `setval`.

If `load-acme.sh` fails with `Keyspace 'acme' already exists` straight after the cluster starts, run it again: the cluster was still settling.

## Part 2: Minimal

1. In Studio, add the database to a project: **Type** YugabyteDB (it connects as postgres), port `5433`, database `acme`. For Aeon set **SSL mode** to `require` and **Max open connections** below the Sandbox's 15, under **SSL and pool settings**. Wait for "The Core can open this connection."
2. **Table Indexing** → type the 8 table names → **Index tables**. Each table starts locked, serving reads only.
3. **Permission Templates** → create `acme_hr_read` (read for your role on Auto API and MCP). **Table Governance** → select all tables → assign it.
4. **Access Tokens** → mint a read-only token. Save it as one line in `headers.txt`: `LB-Access-Token: <token>` (`chmod 600`).
5. Call the API:

   ```bash
   ./smoke.sh open      # department 200, salary 200
   ```

6. In **Table Governance**, lock read on `salary`, then:

   ```bash
   ./smoke.sh locked    # department 200, salary 403
   ```

7. MCP: open MCP read on `department`, mint an **MCP agent** token while signed in as an `mcp:` user, save it in `headers-mcp.txt`, then:

   ```bash
   ./mcp.sh             # department rows; salary 403
   ```

   The Core's operator must switch MCP on for the space first, or the door answers 403.

The REST path is `/minimal/api/rest/auto/v1/<org>/<project>/pg/<database>/<table>`; `pg` is the code for Postgres-protocol databases, YugabyteDB included. The transcripts use a database named `acme_yb` (`DB=acme_yb ./smoke.sh open`), because the project they ran in already had an `acme`.

## Files

| File | Purpose |
| --- | --- |
| `compose.yaml` | three YugabyteDB nodes, pinned image |
| `convert-acme.py` | Postgres dataset → batched YSQL load in `sql/` |
| `ysql.sh`, `load-acme.sh` | Postgres client wrapper (password via `PGPASSWORD`) and loader |
| `queries/` | row counts, table layout, nodes, hero query, its plan, tablets |
| `smoke.sh`, `mcp.sh` | replay the REST and MCP calls |
| `transcripts/00`–`07` | captured on the Aeon Sandbox: connect, load, hero, 200, 403, MCP, unlock, audit log |
| `transcripts/selfhosted/` | the same on three local nodes, plus the stop-a-node beat |
