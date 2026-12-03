# CockroachDB + Minimal quickstart

Load a small HR dataset into CockroachDB, watch an ordinary SQL query keep answering while a node dies, then serve the tables as governed REST and MCP APIs with [Minimal](https://littlebitlabs.com). Every command's real output is in `transcripts/`.

Tested on CockroachDB Cloud (Standard edition, v26.2.11, AWS ap-south-1, three availability zones) and on a three-node `cockroachdb/cockroach:v26.4.1` container cluster.

## What you need

- A CockroachDB endpoint: `docker compose up -d` in this folder (three nodes, pinned version — see the licence note below), or a CockroachDB Cloud cluster (new organisations get a 30-day trial with $400 credit; there is no permanent free tier).
- A `psql` client, or Docker (the scripts fall back to the `postgres:16-alpine` image).
- A running Minimal Core with Studio (for part 2).

## Part 1: CockroachDB

1. Start the local cluster and initialise it once:

   ```bash
   docker compose up -d
   docker compose exec roach1 ./cockroach init --insecure --host=roach1:26357
   ```

2. Put the connection in your environment (never on a command line):

   ```bash
   export CRDB_HOST=127.0.0.1 CRDB_USER=root CRDB_PASSWORD= CRDB_TLS=off   # the local --insecure cluster
   # a cloud cluster instead: CRDB_HOST=<cluster>-<n>.<id>.cockroachlabs.cloud CRDB_USER=<user> CRDB_PASSWORD='...'   (TLS on by default)
   ```

3. Load the data. 8 tables, 22,444 rows. Safe to re-run.

   ```bash
   ./load-acme.sh
   ```

4. The hero beat: one aggregation over 19,511 attendance rows, the ranges behind it, then a node killed mid-flight:

   ```bash
   ./crdb.sh < queries/hero.sql       # 11 departments
   ./crdb.sh < queries/split.sql      # split attendance into 3 ranges, one lease per node
   ./crdb.sh < queries/ranges.sql     # each range: its lease holder and its 3 replicas
   ./hero-failover.sh                 # kills a lease-holding node, reruns the query, shows the lease move
   ```

   On CockroachDB Cloud you cannot split ranges by hand ("operation is disabled within a virtual cluster") or kill a node. Run `queries/replicas.sql` there instead: the range holding `attendance` has one lease and three replicas, one in each availability zone (transcript 02). The node-kill beat is in `transcripts/selfhosted/02-hero-three-nodes.txt`.

`sql/` is generated from the Postgres original by `convert-acme.py`.

### What differs from Postgres

The Postgres dataset loads **unchanged** — tables, `VARCHAR(n)`, `NUMERIC(12,2)`, indexes, views and the materialized view all work. The converter exists for two smaller reasons:

| Postgres | CockroachDB v26.4 | What the converter does |
| --- | --- | --- |
| `SERIAL` draws 1, 2, 3… from a sequence | `SERIAL` is `INT8 DEFAULT unique_rowid()`: 19-digit ids | writes ids 1..n explicitly, so the dataset's foreign keys still match |
| 22,444 single-row INSERTs are fine | every statement is its own distributed transaction | batches 1,000 rows per INSERT (the load is ~6 s) |

Also good to know:

- The default isolation is `SERIALIZABLE`. A contended transaction can be asked to retry (error 40001); single statements retry on their own, and this quickstart only uses single statements.
- `crdb_internal` tables are restricted in v26.4. Use `SHOW RANGES FROM TABLE …` and `cockroach node status` instead.
- A 2 MB table never splits by itself. `queries/split.sql` splits `attendance` at ids 6504 and 13008 and gives each range's lease to a different node, so the demo's layout is deterministic. The balancer may move a lease back after a while; that is normal.
- **Licence:** since v24.3 a **multi-node** self-hosted cluster runs 7 days without a licence key, then throttles to 5 concurrent SQL transactions. That is more than this quickstart needs; for anything longer-lived, get a (free, for small businesses) licence key from the Cloud Console. A **single node** (`cockroach start-single-node`) needs no key.

## Part 2: Minimal

1. In Studio, add the database to a project: **Type** CockroachDB (it connects as postgres), port `26257`, database `acme_crdb`. For CockroachDB Cloud the connection is TLS (`verify-full`); the server certificate is signed by Let's Encrypt, so the system trust store verifies it and no certificate download is needed (the console's "Download CA Cert" step is optional for clients that use the system store; `crdb.sh` sets `sslrootcert=system`, which needs libpq 16+). Wait for "The Core can open this connection."
2. Adding the database indexes it at once: each of the 8 tables starts locked, serving reads only. If a table is missing, type its name in **Table Indexing** step 2.
3. **Permission Templates** → assign `acme_hr_read` (read for your role on Auto API and MCP). **Table Governance** → select the 8 tables → assign it.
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

The REST path is `/minimal/api/rest/auto/v1/<org>/<project>/pg/<database>/<table>`; `pg` is the code for Postgres-protocol databases, CockroachDB included.

### Good to know

- CockroachDB has its own MCP servers (the managed Cloud one and the open-source `cockroachdb-mcp-server`). Minimal's MCP door is not a replacement for them: its angle is table governance — the same templates, locks and audit log answer REST and MCP alike.
- Rows come back ordered by primary key for these tables, but that is an artifact, not a contract: send `oy=<column>.as` on REST calls when the order matters.

## Files

| File | Purpose |
| --- | --- |
| `docker-compose.yml` | three CockroachDB nodes, pinned to v26.4.1, replication factor 3 |
| `convert-acme.py` | Postgres dataset → batched CockroachDB SQL in `sql/` |
| `crdb.sh`, `load-acme.sh` | psql wrapper (TLS, password via `PGPASSWORD`) and loader |
| `queries/` | row counts, the hero aggregation, its plan, split/ranges/leases (self-hosted), replicas (cloud) |
| `hero-failover.sh` | kills a lease-holding node, reruns the query, shows the lease move |
| `smoke.sh`, `mcp.sh` | replay the REST and MCP calls |
| `transcripts/00`–`07` | captured output on CockroachDB Cloud: connect, load, hero, 200, 403, MCP, unlock, audit log |
| `transcripts/selfhosted/` | the same connect, load and hero beats on the three-node container cluster |
