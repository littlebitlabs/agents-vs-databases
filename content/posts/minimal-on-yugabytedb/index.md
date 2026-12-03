---
title: "Instant governed REST + MCP APIs on YugabyteDB"
description: "Load a Postgres HR dataset into a three-node YugabyteDB cluster, look at the tablets behind an ordinary SQL query, stop a node and ask again. Then serve the same tables as REST and MCP APIs with per-table governance. Real commands, real output."
date: 2026-12-03
draft: false
tags: ["yugabytedb", "postgres", "api", "mcp"]
series: ["Databases"]
author: "Littlebit Labs"
---

*Disclosure: Littlebit Labs makes Minimal. The quickstart in this post is Apache-2.0. Minimal itself is a commercial, closed-source product.*

YugabyteDB speaks Postgres on the outside and is a distributed database underneath. You write ordinary SQL; the rows live in tablets that are replicated across nodes. This post makes that visible on a small dataset: one query, the tablets behind it, and what happens when a node goes away. Then it puts a governed API over the same tables: REST and MCP, with a token, a permission template, and a table lock you can flip to watch a `403` appear.

Everything below was run for this post. The output is pasted from the transcripts in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/yugabytedb).

{{< video id="c7Pe9qqSixs" title="Minimal on YugabyteDB: full walkthrough" >}}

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

It is small on purpose. It has one table worth spreading out (`attendance`) and one table you would not hand to everybody (`salary`). That is enough to show both halves of this post.

## Part 1: YugabyteDB

### Three nodes on a laptop

The quickstart's `compose.yaml` starts three nodes of YugabyteDB 2026.1.3.1 with `yugabyted`, each in its own zone. When the third node joins, the cluster keeps three copies of every tablet.

```bash
docker compose up -d --wait
```

```text
              version
-----------------------------------
 PostgreSQL 15.12-YB-2026.1.3.1-b0

 host | cloud | region | zone | node_type
------+-------+--------+------+-----------
 yb1  | local | dc1    | az1  | primary
 yb2  | local | dc1    | az2  | primary
 yb3  | local | dc1    | az3  | primary
```

The client is plain `psql` (or `ysqlsh`) on port `5433`. The version string says what you are talking to: Postgres 15 on top, YugabyteDB underneath.

### Load a Postgres file

The Acme SQL is a Postgres file: `SERIAL` keys, `NUMERIC`, `TIMESTAMP`, views, a materialized view. I fed it to YugabyteDB unchanged and it loaded. It took 52 seconds, because 22,444 single-row `INSERT`s are 22,444 round trips.

So the quickstart ships a small converter that batches the rows, and a loader:

```bash
export YB_HOST=127.0.0.1 YB_USER=yugabyte YB_PASSWORD= YB_TLS=off
./load-acme.sh
```

```text
00-schema.sql                   OK
01-insert-department.sql        OK
02-insert-employee.sql          OK
03-insert-salary.sql            OK
04-insert-hike.sql              OK
05-insert-holiday.sql           OK
06-insert-leave_request.sql     OK
07-insert-attendance.sql        OK
08-insert-audit_note.sql        OK
09-sequences.sql                OK
```

Ten files, all `OK`, then the row count per table shown above. Batched, the load took 12 seconds. The loader is safe to re-run.

### Two defaults worth changing on day one

The converter does two more things, and both are the kind of choice a Postgres user does not expect to have to make.

**Small tables share a tablet.** By default every YugabyteDB table gets its own tablets, each replicated three times. Seven of these tables have under 1,600 rows; giving each its own tablets is waste. The loader creates the database `WITH COLOCATION = true`, so they share one tablet.

**The big table is hash-sharded, and says so.** `attendance` opts out of colocation and is split on purpose:

```sql
CREATE TABLE attendance (
    id          SERIAL,
    ...
    PRIMARY KEY (id HASH)
) WITH (COLOCATION = false) SPLIT INTO 3 TABLETS;
```

In YugabyteDB a primary key is hash-sharded on its first column by default. That spreads writes evenly, and it means `ORDER BY id` is not a cheap range scan. Where order matters, use a range index, as the schema does for `(employee_id ASC, on_date ASC)`.

The result:

```text
     table     | tablets | hash_keys | colocated
---------------+---------+-----------+-----------
 attendance    |       3 |         1 | f
 audit_note    |       1 |         0 | t
 department    |       1 |         0 | t
 employee      |       1 |         0 | t
 hike          |       1 |         0 | t
 holiday       |       1 |         0 | t
 leave_request |       1 |         0 | t
 salary        |       1 |         0 | t
```

### An ordinary query

Average presence hours per department, over all 19,511 attendance rows:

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

Nothing in that SQL knows about nodes. Add `EXPLAIN (ANALYZE, DIST)` and YugabyteDB tells you what the storage layer did. Here is the scan of the big table:

```text
->  Seq Scan on attendance a (actual rows=19511 loops=1)
      Storage Table Read Requests: 14
      Storage Table Read Ops: 21
      Storage Table Rows Scanned: 19511
```

14 read requests went out to the tablets and brought back 19,511 rows. The two small tables took 1 request each.

### The tablets behind it

Which tablets, on which nodes? `yb_tablet_metadata` lists them, and `yb_hash_code(id)` tells you which tablet a row falls in:

```text
 hash_from | hash_to |  leader  | replicas | rows
-----------+---------+----------+----------+------
         0 |   21845 | yb3:5433 |        3 | 6636
     21845 |   43690 | yb2:5433 |        3 | 6466
     43690 |   65536 | yb1:5433 |        3 | 6409
```

Three tablets, each led by a different node, each with 3 replicas. 6,636 + 6,466 + 6,409 = 19,511 rows.

### Stop a node, ask again

This is the part I like most.

```bash
docker compose stop yb3
```

Run the same query. The answer is the same 11 rows, Finance still at 8.01. Now look at the tablets again:

```text
 hash_from | hash_to |  leader  | replicas | rows
-----------+---------+----------+----------+------
         0 |   21845 | yb2:5433 |        3 | 6636
     21845 |   43690 | yb2:5433 |        3 | 6466
     43690 |   65536 | yb1:5433 |        3 | 6409
```

The first tablet was led by `yb3`. It is now led by `yb2`. No failover script, no connection string change. I waited ten seconds between stopping the node and asking; I did not measure how short that wait could be.

### The same thing on YugabyteDB Aeon

I ran the load once more against a free YugabyteDB Aeon Sandbox: one node in AWS us-east-1, the same version (`PostgreSQL 15.12-YB-2026.1.3.1-b0`), TLS required, port `5433`, user `admin`. Assign an IP allow list to the cluster first, or nothing connects. The loader ran unchanged: the same ten files, all `OK`, in 47 seconds from my laptop.

The query returns the same 11 rows, and the plan shows the same 14 read requests for the 19,511 attendance rows. The table is still split into three tablets (6,636, 6,466 and 6,409 rows), but a Sandbox has one node, so each tablet has 1 replica and there is nothing to fail over to. For the stop-a-node part you need three nodes: the compose file above, or a paid or trial cluster.

### The gotcha that cost me time

Run the loader the instant `docker compose up` returns and `CREATE DATABASE` may fail with `Keyspace 'acme' already exists`, with no such database in sight. The cluster was still settling after the third node joined. Running the loader again worked. It happened to me once; `--wait` plus a second try is the whole fix.

## The cloud flow: YugabyteDB Aeon Sandbox

We ran this on a free Sandbox (one node, AWS us-east-1, `2026.1.3.1`). The console offered it with no card, one per organisation, in November 2026.

1. **Create** a Sandbox cluster in the Aeon console and keep the `admin` password it gives you.
2. **Allow your address.** Assign an IP allow list to the cluster; nothing connects without one.
3. **Connect** with `psql` to `us-east-1.<cluster-id>.aws.yugabyte.cloud`, port `5433`, `sslmode=require`.
4. **Load** the data with `./load-acme.sh`. It took 51 seconds from our laptop.
5. **Add** the same host to Minimal: type YugabyteDB, SSL mode `require`.
6. **Delete** the cluster when you are done.

A Sandbox is a single node, so use the local three-node cluster to see a node stop.

## Part 2: the same tables as governed APIs

The data is in YugabyteDB and the people who need it are one step away. This is where Minimal comes in. Minimal is a governed data-access runtime: it connects to a database and serves REST and MCP APIs over its tables at runtime, with permission templates, table governance, scoped access tokens and an audit log. It supports 14 databases today, YugabyteDB among them.

Everything in this part ran against the Aeon Sandbox, in a database I named `acme_yb`.

### Add the database

In Minimal Studio, add the database to a project. **Type** is YugabyteDB (Studio notes "connects as postgres"), port `5433`, **SSL mode** `require`. Wait for the line "The Core can open this connection."

![Minimal Studio, Add a database dialog: type YugabyteDB, port 5433, database acme_yb, SSL mode require, with the message "The Core can open this connection."](05-studio-add-database-yugabytedb-core-can-open.jpg)
*The connection form: type YugabyteDB, "connects as postgres", port 5433. The green line means the Core reached the Sandbox.*

One setting matters on a Sandbox: it allows 15 connections. I set **Max open connections** to 8 so the Core's pool cannot use them all.

### Index the tables

**Table Indexing**: type the table names and index them. Each of the 8 tables starts locked, serving reads only.

![Minimal Studio, Table Governance: the eight acme_yb tables, each marked "fresh from indexing, serving reads only".](07-studio-table-governance-fresh.jpg)
*Fresh from indexing: every table serves reads only. Create, update and delete are locked, and so are MCP and machine-to-machine access.*

### Say who may read

A permission template names which roles may act, per channel. Create `acme_hr_read`: read for your role on Auto API (REST) and on MCP, everything else closed. Then, in **Table Governance**, select all tables and assign it.

![Minimal Studio, Permission Templates: the acme_hr_read template with Auto API read and MCP read for role admin, and machine-to-machine closed.](08-studio-permission-template.jpg)
*The `acme_hr_read` template: Auto API read and MCP read for `admin`, machine-to-machine closed.*

### Call it: 200

In **Access Tokens**, mint a read-only token. Save it as one line in a file only you can read (`headers.txt`, `chmod 600`): `LB-Access-Token: <token>`. Then call the table:

```bash
curl -H @headers.txt \
  "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme_yb/department?pg=0&ps=3&oy=id.as"
```

```text
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-1007","created_at":"2021-01-04T00:00:00Z","head_email":"head.platform@acme.example","id":2,"name":"Platform"},{"cost_centre":"CC-1014","created_at":"2021-01-04T00:00:00Z","head_email":"head.data@acme.example","id":3,"name":"Data"}]

HTTP 200
```

The path is `/minimal/api/rest/auto/v1/<org>/<project>/pg/<database>/<table>`. `pg` is the code for Postgres-protocol databases, YugabyteDB included. `salary` answers `200` in the same way at this point.

![Minimal Studio, Auto API page: a GET on the department table returns 200 with ten rows.](14-studio-auto-api-department-200.jpg)
*Studio's Auto API page runs the same call on `department`: `200`.*

### Lock a table: 403

In **Table Governance**, lock read on `acme_yb.salary`. Run the same two calls again. `department` still answers `200`. `salary` does not:

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme_yb/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,currency"

HTTP 403
```

Same token, same role, no restart. A lock always overrides what a template grants. Unlock `salary` and it answers `200` again.

![Minimal Studio, Access dialog for acme_yb.salary: read is locked table-wide, so MCP and machine-to-machine are blocked too.](11-studio-access-salary-read-locked.jpg)
*Locking read on `salary`. Studio checks in this order: visibility, locks, template, row scope.*

![Minimal Studio, Auto API page: a GET on the salary table returns 403 Forbidden.](15-studio-auto-api-salary-403.jpg)
*The same call from Studio: `403`, "insufficient permissions for this operation on this table, got [admin]".*

### MCP: the same rules for an AI client

A note first. Yugabyte has its own YugabyteDB MCP Server, which gives an assistant SQL access to a cluster. This is not a replacement for it or a comparison with it. Minimal's angle is governance for application access: the roles, locks and audit log above apply to MCP calls as well as REST calls.

MCP access is closed until you open it. For this run, MCP read was opened on `acme_yb.department` only, and `acme_yb.salary` stayed read-locked. The caller is a token of type "MCP agent" owned by an `mcp:` user. The quickstart's `mcp.sh` makes the calls:

```text
$ tools/list
115 tools

$ tools/call auto_read_rows
  {"type":"pg","schema":"acme_yb","table":"department","page_size":3,"page_number":0}
[{"cost_centre":"CC-1000", ... "id":1,"name":"Engineering"}, ... {"id":2,"name":"Platform"}, ... {"id":3,"name":"Data"}]

$ tools/call auto_read_rows
  {"type":"pg","schema":"acme_yb","table":"salary","page_size":3,"page_number":0}
the API answered 403 Forbidden: {"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}
```

The MCP door lists 115 tools. `auto_read_rows` on `department` returns the same three rows as the REST call. On `salary` it gets the same `403`. (The department rows are shortened here; the full output is in transcript 05.)

One thing to know: the Core's operator must switch MCP on for the space first, or the MCP door answers `403` to everything.

### The audit log

Every call is in the activity log with its caller. Filtered to the YugabyteDB path (`/pg/acme_yb/`), the log shows four calls from two callers:

```text
METHOD  STATUS  PATH                                                          USER      LATENCY  TYPE  TIME
GET     403     /minimal/api/rest/auto/v1/acme/hrd/pg/acme_yb/salary          mcp:demo  2.1ms    auto  20:17:31
GET     200     /minimal/api/rest/auto/v1/acme/hrd/pg/acme_yb/department      mcp:demo  257.3ms  auto  20:17:31
GET     403     /minimal/api/rest/auto/v1/acme/hrd/pg/acme_yb/salary          admin     10.3ms   auto  20:17:31
GET     200     /minimal/api/rest/auto/v1/acme/hrd/pg/acme_yb/department      admin     512.8ms  auto  20:17:31
```

`admin` is the owner of the REST token. `mcp:demo` is the MCP agent. Both got a `200` on `department` and a `403` on `salary`.

![Minimal Studio, Activity Log filtered to /pg/acme_yb/: four calls, two from admin and two from mcp:demo, each a 200 on department and a 403 on salary.](16-studio-activity-log-both-users.jpg)
*The activity log: both callers, both outcomes.*

Look at the latency column. The two reads that reached the database took 257.3 ms and 512.8 ms: my Core runs on a laptop and the Sandbox is in us-east-1. The two refused calls took 2.1 ms and 10.3 ms, because a locked table is refused in the Core and never reaches YugabyteDB. These are single measurements from one run, not a benchmark.

## Four things to build with it

1. **A read-only HR data service.** Keep the template as it is. Internal tools read `department`, `employee` and `attendance` over REST, and `salary` stays locked until someone with a reason asks for it.
2. **A governed MCP source for an assistant.** Open MCP read table by table, as done here for `department`. A refused call is a normal, logged outcome.
3. **An API that outlives a node.** The database half of that is shown above on three nodes. The API half ran against a one-node Sandbox, so I have not run API calls with a node stopped.
4. **One token per consumer.** Mint a separate token for each tool or team, so the audit log tells you who asked for what.

## Try it

More films: [short cut](https://youtu.be/ef0H7MXjM9o) · [Studio walkthrough](https://youtu.be/9qn5j6RxH64) · [under a minute](https://youtube.com/shorts/z2ZEx7UIfSg).

The quickstart (compose file, converter, loader, queries, smoke scripts and every transcript quoted above) is in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/yugabytedb). To run Minimal on your own machine, start at https://github.com/littlebitlabs/minimal-pitstop?utm_source=yugabytedb&utm_medium=blog&utm_campaign=tier3. More about Minimal: https://littlebitlabs.com/?utm_source=yugabytedb&utm_medium=blog&utm_campaign=tier3.

If you run the quickstart and something does not match this post, tell us: hello@littlebitlabs.com.
