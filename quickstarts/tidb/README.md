# TiDB + Minimal quickstart

Load a small HR dataset into TiDB, run an HTAP query on it, then serve the same tables as governed REST and MCP APIs with [Minimal](https://littlebitlabs.com). Every command's real output is in `transcripts/`.

Tested on TiDB Cloud Starter (v8.5.3, TLS) and on the `pingcap/tidb:v8.5.3` container.

## What you need

- A TiDB endpoint: a free TiDB Cloud Starter instance, or `docker run -d -p 4000:4000 pingcap/tidb:v8.5.3`.
- A `mysql` client, or Docker (the scripts fall back to the `mysql:8.4` image).
- A running Minimal Core with Studio (for part 2).

## Part 1: TiDB

1. Put the connection in your environment (never on a command line):

   ```bash
   export TIDB_HOST=gateway01.<region>.prod.aws.tidbcloud.com TIDB_PORT=4000
   export TIDB_USER='<prefix>.root' TIDB_PASSWORD='...'
   # local container instead: TIDB_HOST=127.0.0.1 TIDB_USER=root TIDB_PASSWORD= TIDB_TLS=off
   ```

2. Load the data. 8 tables, 22,444 rows. Safe to re-run.

   ```bash
   ./load-acme.sh
   ```

3. Add a columnar replica and aggregate from it (TiDB Cloud, or any cluster with TiFlash):

   ```bash
   ./tidb.sh < queries/tiflash.sql
   ./tidb.sh < queries/tiflash-status.sql    # wait for AVAILABLE = 1
   ./tidb.sh < queries/hero.sql
   ./tidb.sh < queries/hero-explain.sql      # tasks read mpp[tiflash]
   ```

   The storage hint needs a current database (`USE acme;`) to match table aliases; without it TiDB warns and reads the row store.

`sql/` is generated from the Postgres original by `convert-acme.py`.

## Part 2: Minimal

1. In Studio, add the database to a project: **Type** TiDB (it connects as MySQL), port `4000`, **SSL mode** `require`, database `acme`. Wait for "The Core can open this connection."
2. **Table Indexing** → **Index all tables**. Each of the 8 tables starts locked, serving reads only.
3. **Permission Templates** → create `acme_hr_read` (read for your role on Auto API and MCP). **Table Governance** → select all tables → assign it.
4. **Access Tokens** → mint a read-only token. Save it as one line in `headers.txt`: `LB-Access-Token: <token>` (`chmod 600`).
5. Call the API:

   ```bash
   ./smoke.sh open      # department 200, salary 200
   ```

6. In **Table Governance**, lock read on `acme.salary`, then:

   ```bash
   ./smoke.sh locked    # department 200, salary 403
   ```

7. MCP: open MCP read on `acme.department`, mint an **MCP agent** token while signed in as an `mcp:` user, save it in `headers-mcp.txt`, then:

   ```bash
   ./mcp.sh             # department rows; salary 403
   ```

   The Core's operator must switch MCP on for the space first, or the door answers 403.

The REST path is `/minimal/api/rest/auto/v1/<org>/<project>/ms/<database>/<table>`; `ms` is the code for MySQL-protocol databases, TiDB included.

## Files

| File | Purpose |
| --- | --- |
| `convert-acme.py` | Postgres dataset → TiDB SQL in `sql/` |
| `tidb.sh`, `load-acme.sh` | mysql client wrapper (TLS, password via `MYSQL_PWD`) and loader |
| `queries/` | row counts, TiFlash replica, hero query and its plan |
| `smoke.sh`, `mcp.sh` | replay the REST and MCP calls |
| `transcripts/00`–`07` | captured output: connect, load, hero, 200, 403, MCP, unlock, audit log |
