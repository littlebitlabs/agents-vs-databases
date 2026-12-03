# StarRocks + Minimal quickstart

Load a small HR dataset into StarRocks, roll attendance up with an asynchronous materialized view that the optimizer reads in place of the base tables, then serve the same tables as governed REST and MCP APIs with [Minimal](https://littlebitlabs.com). Every command's real output is in `transcripts/`.

Tested on PhoenixAI Cloud (formerly CelerData Cloud; StarRocks 4.1.8-ee, AWS ap-south-1) and on the `starrocks/allin1-ubuntu:4.1.8` container (StarRocks 4.1.8).

## What you need

- A StarRocks endpoint: the container in `compose.yaml`, or a managed cluster. PhoenixAI Cloud runs the cluster in your own AWS, Azure or GCP account (BYOC): its 30-day trial waives PhoenixAI's fee, and the cloud provider bills the instances until you release the cluster.
- A `mysql` client, or Docker (the scripts fall back to the `mysql:8.4` image).
- A running Minimal Core with Studio (for part 2).

## Part 1: StarRocks

1. Put the connection in your environment (never on a command line):

   ```bash
   # local container:
   docker compose up -d
   export SR_HOST=127.0.0.1 SR_USER=root SR_PASSWORD=
   # managed cluster instead:
   #   export SR_HOST=<cluster endpoint> SR_PORT=9030 SR_USER=admin SR_PASSWORD='...' SR_TLS=require
   #   (SR_TLS=on also verifies the certificate; use it when the endpoint is a host name)
   ```

2. Load the data. 8 tables, 22,444 rows, plus the materialized view. Safe to re-run.

   ```bash
   ./load-acme.sh
   ./sr.sh < queries/mv-status.sql    # attendance_monthly: ASYNC, active, 99 rows
   ```

3. Ask a question of the base tables and see where StarRocks answers it from:

   ```bash
   ./sr.sh < queries/hero.sql           # hours per department per month
   ./sr.sh < queries/hero-explain.sql   # TABLE: attendance_monthly, MaterializedView: true
   ```

   The query names `attendance`, `employee` and `department`; the plan reads the materialized view. When attendance changes, StarRocks refreshes the view in the background.

`sql/` is generated from the Postgres original by `convert-acme.py`. What changes for StarRocks: Primary Key tables with `PRIMARY KEY (id)` after the columns, a required `DISTRIBUTED BY HASH(id)`, no secondary indexes, and `VARCHAR` lengths in bytes (4x the Postgres length). The cluster's default `replication_num` applies (1 on the single-node container).

## Part 2: Minimal

1. In Studio, add the database to a project: **Type** StarRocks (it connects as MySQL), port `9030`, database `acme_sr`, **SSL mode** `require` for a managed endpoint. Wait for "The Core can open this connection." Adding it indexes the 8 tables.
2. **Table Indexing** → type `attendance_monthly` (and, to refresh them, the 8 table names) in step 2 → **Index tables**. The materialized view is not picked up by Add database; it indexes as a `VIEW`. Each object starts locked, serving reads only. No StarRocks system schema is indexed.
3. **Permission Templates** → create `acme_hr_read` (read for your role on Auto API and MCP). **Table Governance** → select all tables → assign it.
4. **Access Tokens** → mint a read-only token. Save it as one line in `headers.txt`: `LB-Access-Token: <token>` (`chmod 600`).
5. Call the API:

   ```bash
   ./smoke.sh open      # department 200, attendance_monthly 200, salary 200
   ```

6. In **Table Governance**, lock read on `acme_sr.salary`, then:

   ```bash
   ./smoke.sh locked    # department 200, attendance_monthly 200, salary 403
   ```

7. MCP: open MCP read on `acme_sr.department`, mint an **MCP agent** token while signed in as an `mcp:` user, save it in `headers-mcp.txt`, then:

   ```bash
   ./mcp.sh             # department rows; salary 403
   ```

   The Core's operator must switch MCP on for the space first, or the door answers 403.

The REST path is `/minimal/api/rest/auto/v1/<org>/<project>/ms/<database>/<table>`; `ms` is the code for MySQL-protocol databases.

## Files

| File | Purpose |
| --- | --- |
| `compose.yaml` | single-container StarRocks (FE + BE), pinned to 4.1.8 |
| `convert-acme.py` | Postgres dataset → StarRocks SQL in `sql/` |
| `sr.sh`, `load-acme.sh` | mysql client wrapper (password via `MYSQL_PWD`) and loader |
| `sql/09-attendance-monthly.sql` | the asynchronous materialized view |
| `queries/` | version, row counts, view status, hero query and its plan |
| `smoke.sh`, `mcp.sh` | replay the REST and MCP calls |
| `transcripts/` | captured output: 00 connect, 01 load (cloud), 01b load (container), 02 hero, 03 200, 03b view endpoint, 04 403, 05 MCP, 06 unlock, 07 audit log, 08 schema change |

Licence: Apache-2.0.
