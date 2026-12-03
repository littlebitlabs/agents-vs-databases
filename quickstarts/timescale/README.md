# TimescaleDB + Minimal quickstart

Load a small HR dataset into TimescaleDB, turn its attendance table into a hypertable, roll it up by month with `time_bucket` and a continuous aggregate, then serve the same tables as governed REST and MCP APIs with [Minimal](https://littlebitlabs.com). Every command's real output is in `transcripts/`.

Tested on a Tiger Cloud service (PostgreSQL 18.7, TimescaleDB 2.32.1) and on the `timescale/timescaledb:2.32.1-pg17` container (PostgreSQL 17.12, TimescaleDB 2.32.1).

## What you need

- A TimescaleDB endpoint: a Tiger Cloud service, or the container in `compose.yaml`.
- A `psql` client, or Docker (the scripts fall back to the `postgres:17` image).
- A running Minimal Core with Studio (for part 2).

## Part 1: TimescaleDB

1. Put the connection in your environment (never on a command line):

   ```bash
   export TSDB_HOST=<service>.<project>.tsdb.cloud.timescale.com TSDB_PORT=<port>
   export TSDB_USER=tsdbadmin TSDB_DB=tsdb TSDB_PASSWORD='...'
   # local container instead:
   #   export TSDB_HOST=127.0.0.1 TSDB_PORT=5432 TSDB_USER=postgres TSDB_SSLMODE=disable TSDB_PASSWORD='...'
   #   docker compose up -d
   ```

2. Load the data. 8 tables, 22,444 rows. Safe to re-run.

   ```bash
   ./load-acme.sh
   ```

   The dataset is plain Postgres SQL and loads as it is. `sql/02-hypertable.sql` then turns `attendance` into a hypertable on `on_date`, and `sql/03-continuous-aggregate.sql` adds the monthly roll-up `attendance_monthly`.

3. Look at what TimescaleDB did with it:

   ```bash
   ./tsdb.sh < queries/chunks.sql         # the hypertable's 9 chunks
   ./tsdb.sh < queries/hero.sql           # time_bucket over 19,511 rows
   ./tsdb.sh < queries/hero-explain.sql   # one month reads 2 chunks, not 9
   ./tsdb.sh < queries/cagg.sql           # the same roll-up from the continuous aggregate
   ```

Two things worth knowing:

- A hypertable's unique indexes must include the partition column, so the script changes the primary key of `attendance` from `(id)` to `(id, on_date)`.
- `INTERVAL '1 month'` as a chunk interval means 30 days, not a calendar month. A calendar month can span two chunks.

`sql/01-acme.sql` is produced from the Postgres original by `convert-acme.py`, which only joins the single-row inserts into batches.

## Part 2: Minimal

1. In Studio, add the database to a project: **Type** TimescaleDB (it connects as Postgres), your host and port, **SSL mode** `require`, database `tsdb`. Wait for "The Core can open this connection."
2. **Table Indexing** → step 2, type the names and click **Index tables**:
   `department, employee, salary, hike, holiday, leave_request, attendance, audit_note, attendance_monthly`.
   Index by name, as above. Each table starts locked, serving reads only.
3. **Permission Templates** → create `acme_hr_read` (read for your role on Auto API and MCP). **Table Governance** → select all tables → assign it.
4. **Access Tokens** → mint a read-only token. Save it as one line in `headers.txt`: `LB-Access-Token: <token>` (`chmod 600`).
5. Call the API:

   ```bash
   ./smoke.sh open      # department 200, attendance_monthly 200, salary 200
   ```

   `attendance_monthly` is the continuous aggregate: the monthly roll-up is now an endpoint.

6. In **Table Governance**, lock read on `salary`, then:

   ```bash
   ./smoke.sh locked    # department 200, attendance_monthly 200, salary 403
   ```

7. MCP: open MCP read on `department`, mint an **MCP agent** token while signed in as an `mcp:` user, save it in `headers-mcp.txt`, then:

   ```bash
   ./mcp.sh             # department rows; salary 403
   ```

   The Core's operator must switch MCP on for the space first, or the door answers 403.

The REST path is `/minimal/api/rest/auto/v1/<org>/<project>/pg/<database>/<table>`; `pg` is the code for Postgres-protocol databases, TimescaleDB included.

## Files

| File | Purpose |
| --- | --- |
| `compose.yaml` | self-hosted TimescaleDB, pinned image |
| `convert-acme.py` | Postgres dataset → batched inserts in `sql/01-acme.sql` |
| `sql/` | reset, dataset, hypertable, continuous aggregate |
| `tsdb.sh`, `load-acme.sh` | psql wrapper (TLS, password via `PGPASSWORD`) and loader |
| `queries/` | versions, row counts, chunks, hero query and its plan, continuous aggregate |
| `smoke.sh`, `mcp.sh` | replay the REST and MCP calls |
| `transcripts/` | 00-07 on Tiger Cloud, `01b` self-hosted |
