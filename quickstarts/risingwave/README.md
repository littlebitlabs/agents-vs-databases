# RisingWave + Minimal quickstart

Load a small HR dataset into RisingWave, keep a materialized view fresh over it, then serve the tables and the view as governed REST and MCP APIs with [Minimal](https://littlebitlabs.com). Every command's real output is in `transcripts/`.

Tested on RisingWave Cloud (v3.1.1, TLS) and on the `risingwavelabs/risingwave:v3.1.2` container.

## What you need

- A RisingWave endpoint: `docker compose up -d` in this folder (one node, pinned version), or a RisingWave Cloud cluster (7-day free trial, then paid; create a database user with a password, because the default user's token lasts 2 hours).
- A `psql` client, or Docker (the scripts fall back to the `postgres:16-alpine` image).
- A running Minimal Core with Studio (for part 2).

## Part 1: RisingWave

1. Put the connection in your environment (never on a command line):

   ```bash
   export RW_HOST=127.0.0.1 RW_USER=root RW_PASSWORD= RW_SSLMODE=disable   # the local container
   # a cloud cluster instead: RW_HOST=<tenant>-<cluster>.<region>.risingwave.cloud RW_USER=<user> RW_PASSWORD='...'   (TLS on by default)
   ```

2. Load the data. 8 tables, 22,444 rows. Safe to re-run.

   ```bash
   ./load-acme.sh
   ```

3. Create the materialized view, read it, then watch it follow one new row:

   ```bash
   ./rw.sh < queries/hero-mv.sql        # CREATE MATERIALIZED VIEW mv_hours_by_department
   ./rw.sh < queries/hero.sql           # 11 departments
   ./rw.sh < queries/hero-fresh.sql     # one INSERT: Platform goes 716 -> 717 punches, with no refresh
   ./rw.sh < queries/hero-explain.sql   # the plan is a streaming job
   ```

`sql/` is generated from the Postgres original by `convert-acme.py`.

### What differs from Postgres

RisingWave speaks the Postgres protocol, so `psql` and Postgres drivers work. The Postgres dataset still needed four changes:

| Postgres | RisingWave v3.1.2 | What the converter does |
| --- | --- | --- |
| `SERIAL` | "Column type SERIAL is not supported" | writes ids 1..n explicitly |
| `VARCHAR(60)`, `NUMERIC(12,2)` | length and precision are not accepted | plain `VARCHAR`, `NUMERIC` |
| `CREATE INDEX` | works, but an index is a materialized view of its own | leaves the 8 indexes out |
| a write is visible at once | a write is visible after the next flush | ends every insert file with `FLUSH;` |

Also good to know: `REFERENCES` and `UNIQUE` are not accepted, `NOT NULL` is enforced, and an `INSERT` that repeats a primary key replaces the row.

## Part 2: Minimal

1. In Studio, add the database to a project: **Type** RisingWave (it connects as postgres), port `4566`, database `acme`. For RisingWave Cloud set **SSL mode** to `require` under **SSL and pool settings**: the cluster is found from the host name over TLS, and a plain connection is answered with "failed to get tenant identifier". Wait for "The Core can open this connection."
2. **Table Indexing** → **Index all tables**. Each of the 8 tables starts locked, serving reads only. To add the materialized view, choose `acme (postgres)` in step 1, type `mv_hours_by_department` in step 2 and index it by name.
3. **Permission Templates** → create `acme_hr_read` (read for your role on Auto API and MCP). **Table Governance** → select the 8 tables and the view → assign it.
4. **Access Tokens** → mint a read-only token. Save it as one line in `headers.txt`: `LB-Access-Token: <token>` (`chmod 600`).
5. Call the API:

   ```bash
   ./smoke.sh open      # department 200, materialized view 200, salary 200
   ```

6. In **Table Governance**, lock read on `acme.salary`, then:

   ```bash
   ./smoke.sh locked    # department 200, materialized view 200, salary 403
   ```

7. MCP: open MCP read on `acme.department` and `acme.mv_hours_by_department`, mint an **MCP agent** token while signed in as an `mcp:` user, save it in `headers-mcp.txt`, then:

   ```bash
   ./mcp.sh             # department rows, view rows; salary 403
   ```

   The Core's operator must switch MCP on for the space first, or the door answers 403.

The REST path is `/minimal/api/rest/auto/v1/<org>/<project>/pg/<database>/<table-or-view>`; `pg` is the code for Postgres-protocol databases, RisingWave included.

### Good to know

- **Ask for an order.** RisingWave returns rows in no fixed order. Send `oy=<column>.as` on REST calls (and `"query":{"oy":"id.as"}` over MCP) when the order matters.
- **The view is the API.** Insert a row in RisingWave, flush, and the view's endpoint returns the new number on the next call (transcript 09). There is nothing to refresh or re-index.

## Files

| File | Purpose |
| --- | --- |
| `docker-compose.yml` | one-node RisingWave, pinned to v3.1.2 |
| `convert-acme.py` | Postgres dataset → RisingWave SQL in `sql/` |
| `rw.sh`, `load-acme.sh` | psql wrapper (TLS, password via `PGPASSWORD`) and loader |
| `queries/` | row counts, the materialized view, its freshness test and its plan |
| `smoke.sh`, `mcp.sh` | replay the REST and MCP calls |
| `transcripts/00`–`07`, `09` | captured output: connect, load, hero, 200, 403, MCP, unlock, audit log, fresh view over REST |
