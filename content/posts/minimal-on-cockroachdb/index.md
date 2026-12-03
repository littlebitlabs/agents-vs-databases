---
title: "Instant governed REST + MCP APIs on CockroachDB"
description: "Load an HR dataset into CockroachDB with plain psql, kill a node while an ordinary query keeps answering, then serve the tables as REST and MCP APIs with per-table governance. Real commands, real output."
date: 2026-12-03
draft: false
tags: ["cockroachdb", "postgres", "api", "mcp"]
series: ["Databases"]
author: "Littlebit Labs"
---

*Disclosure: Littlebit Labs makes Minimal. The quickstart in this post is Apache-2.0. Minimal itself is a commercial, closed-source product.*

CockroachDB is a distributed SQL database that speaks the Postgres protocol. It spreads every table across replicated ranges, so a query keeps answering while a node dies under it. This post tries exactly that on a small dataset — on a CockroachDB Cloud cluster and on a three-node container cluster on one laptop. Then it puts a governed API over the same tables: REST and MCP, with a token, a permission template, and a table lock you can flip to watch a `403` appear.

Everything below was run for this post. The output is pasted from the transcripts in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/cockroachdb).

{{< video id="SslErrXX08M" title="Minimal on CockroachDB: full walkthrough" >}}

## The dataset

The dataset is "Acme", a made-up company's HR data: 8 tables, 22,444 rows.

| table | rows |
|---|---|
| attendance | 19,511 |
| leave_request | 1,515 |
| salary | 431 |
| audit_note | 400 |
| hike | 311 |
| holiday | 144 |
| employee | 120 |
| department | 12 |

It is small on purpose. It has one table that keeps growing (`attendance`) and one table you would not hand to everybody (`salary`). That is enough to show both halves of this post.

## Part 1: CockroachDB

### Start it and connect with plain psql

On a laptop it is three containers with a pinned version, so there is something real to kill later:

```bash
docker compose up -d
docker compose exec roach1 ./cockroach init --insecure --host=roach1:26357
psql "host=127.0.0.1 port=26257 user=root dbname=defaultdb sslmode=disable" -c "SELECT version()"
```

```text
                                          version
-------------------------------------------------------------------------------------------
 CockroachDB CCL v26.4.1 (aarch64-unknown-linux-gnu, built 2026/11/12 19:17:38, go1.26.10)
```

The cloud transcript in the repo is from a CockroachDB Cloud cluster, reached the same way over TLS with the password in `PGPASSWORD` (it ran `CockroachDB CCL v26.2.11`, three replicas across three Mumbai availability zones). No special driver — the same `psql` you use for Postgres, on port `26257`. Two things to know about CockroachDB Cloud today: a new organisation gets a 30-day trial with $400 of credit (no permanent free tier since September 2026), and the server certificate is signed by Let's Encrypt, so `sslmode=verify-full sslrootcert=system` works without downloading anything.

### Load the data: what a Postgres dump needs (almost nothing)

The Acme SQL is a Postgres dump, and it loads **unchanged** — `VARCHAR(60)`, `NUMERIC(12,2)`, the 8 indexes, two views and a materialized view all create without an error. The quickstart still ships a tiny converter, for two reasons that will bite real migrations:

| Postgres | CockroachDB v26.4 | What the converter does |
|---|---|---|
| `SERIAL` draws 1, 2, 3… | `SERIAL` is `INT8 DEFAULT unique_rowid()` — ids like 1232009425290690561 | writes ids 1..n explicitly, so the dataset's hand-written foreign keys still match |
| 22,444 single-row INSERTs are fine | every statement is its own distributed transaction | batches 1,000 rows per INSERT |

With the batching, the whole load is about six seconds:

```bash
export CRDB_HOST=127.0.0.1 CRDB_USER=root CRDB_PASSWORD= CRDB_TLS=off
./load-acme.sh
```

```text
00-schema.sql                   OK
01-insert-department.sql        OK
...
08-insert-audit_note.sql        OK
     table     | rows
---------------+-------
 attendance    | 19511
 ...
```

Nine files, all `OK`, then the row counts above. The loader is safe to re-run.

### Kill a node while the query runs

Average presence hours per department, over all 19,511 attendance rows — ordinary SQL, nothing CockroachDB-specific:

```sql
SELECT d.name, ROUND(AVG(a.hours), 2) AS avg_hours, COUNT(*) AS punches
FROM attendance a
JOIN employee e ON e.id = a.employee_id
JOIN department d ON d.id = e.department_id
GROUP BY d.name ORDER BY avg_hours DESC, d.name;
```

```text
    name     | avg_hours | punches
-------------+-----------+---------
 Finance     |      8.01 |    1253
 Legal       |      8.00 |    2506
 Support     |      8.00 |    2506
 Field Sales |      7.99 |    1611
 Data        |      7.98 |    1969
 Design      |      7.98 |    1969
 Engineering |      7.98 |     895
 People      |      7.98 |    2506
 Platform    |      7.98 |     716
 Product     |      7.97 |    1253
 Security    |      7.97 |    2327
```

What is under that query: CockroachDB stores `attendance` in ranges, each replicated to all three nodes, each range led from one node (the leaseholder). A 2 MB table fits in one range, so the quickstart splits it to make the layout visible:

```sql
ALTER TABLE attendance SPLIT AT VALUES (6504), (13008);
```

```text
$ ./crdb.sh < queries/ranges.sql
 start_key | end_key      | lease_holder | lease_holder_locality | replicas
-----------+--------------+--------------+-----------------------+----------
 …         | …/1/6504     |            2 | region=local,zone=az2 | {1,2,3}
 …/1/6504  | …/1/13008    |            3 | region=local,zone=az3 | {1,2,3}
 …/1/13008 | <after:/Max> |            1 | region=local,zone=az1 | {1,2,3}
```

Three ranges, three leaseholders, three replicas each. Now kill the node that leads the middle range — not a clean shutdown, a `docker compose kill`:

```text
$ docker compose kill roach3                 # no warning, no clean shutdown

$ time ./crdb.sh < queries/hero.sql
    name     | avg_hours | punches
-------------+-----------+---------
 Finance     |      8.01 |    1253
 ...                                          (the same 11 rows)

real	0m4.375s

$ ./crdb.sh < queries/leases.sql
  id   | lease_holder | lease_holder_locality | replicas
-------+--------------+-----------------------+----------
     1 |            2 | region=local,zone=az2 | {1,2,3}
  6504 |            1 | region=local,zone=az1 | {1,2,3}
 13008 |            1 | region=local,zone=az1 | {1,2,3}
```

The same answer, about four seconds instead of milliseconds — the time it took the range that lost its leader to elect a new one. The lease that lived on node 3 is now on node 1. `cockroach node status` shows node 3 `is_live false`, and nothing was restored or restarted. Bring the container back and the cluster absorbs it again.

On CockroachDB Cloud you can't split ranges or kill nodes yourself, but the layout underneath is the same: the range holding `attendance` has its lease in one availability zone and a replica in each of the three:

```text
 lease_holder |   lease_zone    |   replicas   |                   replica_zones
--------------+-----------------+--------------+---------------------------------------------------
          117 | aws-ap-south-1a | {68,117,124} | {aws-ap-south-1b,aws-ap-south-1a,aws-ap-south-1c}
```

That is the property the rest of this post leans on: the database under your API can lose a machine without the API noticing for more than a few seconds.

## The cloud flow: CockroachDB Cloud

We ran this on a Standard cluster (v26.2.11) in AWS Mumbai, three replicas in three zones. New organisations got a 30-day trial with $400 of credit in November 2026.

1. **Create** a Standard cluster in the Cloud Console.
2. **Create a SQL user** on the SQL Users page.
3. **Allow your address** in the cluster's network settings.
4. **Connect** with `psql` on port `26257` using `sslmode=verify-full sslrootcert=system` (libpq 16 or newer).
5. **Load** the data with `./load-acme.sh`. It took 58 seconds from India to Mumbai.
6. **Add** the same host to Minimal: type CockroachDB, SSL mode `verify-full`, database `acme_crdb`.
7. **Delete** the cluster when you are done: turn off deletion protection first. This cannot be undone.

You cannot split ranges or stop a node on Cloud, so use the local three-node cluster for that.

## Part 2: the same tables as governed APIs

The people who need this data are one step away from it. This is where Minimal comes in. Minimal is a governed data-access runtime: it connects to a database and serves REST and MCP APIs over its tables at runtime, with permission templates, table governance, scoped access tokens and an audit log. It supports 14 databases today, CockroachDB among them.

### Add the database

In Minimal Studio, add a database to a project. **Type** is CockroachDB (Studio notes "connects as postgres"), port `26257`, database `acme_crdb`. For CockroachDB Cloud the connection is TLS with a publicly signed CA, so there is no certificate to upload. Wait for the line "The Core can open this connection."

![Minimal Studio, Add a database dialog: type CockroachDB, "connects as postgres", port 26257, database acme_crdb, SSL mode verify-full, with the message "The Core can open this connection."](05-studio-add-database-cockroachdb-core-can-open.jpg)
*The connection form: type CockroachDB, port 26257, `verify-full`. The green line means the Core reached the cluster and checked its certificate.*

### Index, govern, mint a token

Adding the database indexes it straight away: each of the 8 tables starts locked, serving reads only. **Permission Templates** → `acme_hr_read` gives read to the `admin` role on Auto API (REST) and on MCP, nothing else. **Table Governance** → select the 8 tables → assign it. **Access Tokens** → mint a read-only token into `headers.txt`.

### Call it: 200

```bash
curl -H @headers.txt \
  "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme_crdb/department?pg=0&ps=3&oy=id.as"
```

```text
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-1007","created_at":"2021-01-04T00:00:00Z","head_email":"head.platform@acme.example","id":2,"name":"Platform"},{"cost_centre":"CC-1014","created_at":"2021-01-04T00:00:00Z","head_email":"head.data@acme.example","id":3,"name":"Data"}]

HTTP 200
```

The path is `/minimal/api/rest/auto/v1/<org>/<project>/pg/<database>/<table>`. `pg` is the code for Postgres-protocol databases, CockroachDB included.

### Lock a table: 403

In **Table Governance**, lock read on `salary`. Same token, same role, no restart:

```text
{"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}

HTTP 403
```

A lock always overrides what a template grants. Unlock `salary` and it answers `200` again.

![Minimal Studio, Auto API page: a GET on salary returns 403 Forbidden.](15-studio-auto-api-salary-403.jpg)
*The same call from Studio: `403`, decided in the Core in microseconds.*

### MCP: the same rules for an AI client

A note first. CockroachDB has MCP servers of its own — the managed one in CockroachDB Cloud and the open-source `cockroachdb-mcp-server` — and this is not a replacement for them or a comparison with them. Minimal's angle is governance for application reads: the roles, locks and audit log above apply to MCP calls as well as REST calls, table by table.

```text
$ tools/list
115 tools

$ tools/call auto_read_rows
  {"type":"pg","schema":"acme_crdb","table":"department","query":{"oy":"id.as"},"page_size":3,"page_number":0}
[{"cost_centre":"CC-1000", ... "id":1,"name":"Engineering"}, ... {"id":2,"name":"Platform"}, ... {"id":3,"name":"Data"}]

$ tools/call auto_read_rows
  {"type":"pg","schema":"acme_crdb","table":"salary","query":{"oy":"id.as"},"page_size":3,"page_number":0}
the API answered 403 Forbidden: {"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}
```

MCP access is closed until you open it: for this run, MCP read was opened on `department` only, and `salary` stayed read-locked. The caller is a token of type "MCP agent" owned by an `mcp:` user. The door lists 115 tools; `auto_read_rows` returns the same department rows as REST and the same `403` on `salary`. (Rows shortened here; the full output is in transcript 05.)

### The audit log

Every call is in the activity log with its caller:

```text
METHOD  STATUS  PATH                                                          USER      LATENCY  TYPE
GET     403     /minimal/api/rest/auto/v1/acme/hrd/pg/acme_crdb/salary        admin     290us    auto
GET     403     /minimal/api/rest/auto/v1/acme/hrd/pg/acme_crdb/salary        mcp:demo  78us     auto
GET     200     /minimal/api/rest/auto/v1/acme/hrd/pg/acme_crdb/department    admin     69.2ms   auto
GET     200     /minimal/api/rest/auto/v1/acme/hrd/pg/acme_crdb/department    mcp:demo  29.3ms   auto
```

`admin` is the REST token's owner, `mcp:demo` the MCP agent. The refusals took microseconds because the Core decides them without touching the database; the reads include the trip from my laptop to the cluster in Mumbai. One run, not a benchmark.

![Minimal Studio, Activity Log filtered to Auto API calls: 200 on department and 403 on salary for admin and mcp:demo.](16-studio-activity-log-both-users.jpg)

## Four things to build with it

1. **An API that survives your maintenance window.** The quickstart kills a node mid-query; your deployment does the same thing on purpose every time you roll the cluster.
2. **A read-only HR data service.** Internal tools read `department`, `employee` and `attendance` over REST, and `salary` stays locked until someone with a reason asks.
3. **A governed MCP source for an assistant.** Open MCP read table by table. A refused call is a normal, logged outcome.
4. **One token per consumer.** Mint a separate token per tool or team, so the audit log tells you who asked for what.

## Try it

More films: [short cut](https://youtu.be/0f_8xpTgn7g) · [Studio walkthrough](https://youtu.be/knmTuqoMkb4) · [under a minute](https://youtube.com/shorts/Np4MDgs9qv0).

The quickstart (converter, loader, queries, failover script and every transcript quoted above) is in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/cockroachdb). To run Minimal on your own machine, start at https://github.com/littlebitlabs/minimal-pitstop?utm_source=cockroachdb&utm_medium=blog&utm_campaign=tier3. More about Minimal: https://littlebitlabs.com/?utm_source=cockroachdb&utm_medium=blog&utm_campaign=tier3.

If you run the quickstart and something does not match this post, tell us: hello@littlebitlabs.com.
