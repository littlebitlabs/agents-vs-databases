---
title: "Instant governed REST + MCP APIs on RisingWave"
description: "Load a small HR dataset into RisingWave with plain psql, keep a materialized view fresh over it with no refresh job, then serve the tables and the view as REST and MCP APIs with per-table governance. Real commands, real output."
date: 2026-12-03
draft: false
tags: ["risingwave", "postgres", "api", "mcp"]
series: ["Databases"]
author: "Littlebit Labs"
---

*Disclosure: I'm the CTO at Littlebit Labs, which makes Minimal. The quickstart in this post is Apache-2.0. Minimal itself is a commercial, closed-source product.*

RisingWave is a streaming database that speaks the Postgres protocol. You write a materialized view once, and RisingWave keeps its result up to date as rows arrive. There is no refresh job to schedule. This post tries that on a small dataset, on a RisingWave Cloud trial cluster and on the single-node container. Then it puts a governed API over the same tables and the view: REST and MCP, with a token, a permission template, and a table lock you can flip to watch a `403` appear.

Everything below was run for this post. The output is pasted from the transcripts in the quickstart repo (link coming).

{{< video id="iKBwisyY8XM" title="Minimal on RisingWave: full walkthrough" >}}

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

## Part 1: RisingWave

### Start it and connect with plain psql

On your laptop it is one container with a pinned version:

```bash
docker run -d -p 127.0.0.1:4566:4566 risingwavelabs/risingwave:v3.1.2 single_node
psql -h 127.0.0.1 -p 4566 -U root -d dev -c "SELECT version()"
```

The output in this post is from a RisingWave Cloud cluster, reached the same way over TLS, with the password in `PGPASSWORD`:

```bash
psql "host=<tenant>-<cluster>.<region>.risingwave.cloud port=4566 user=<user> dbname=dev sslmode=require" -c "SELECT version()"
```

```text
                                    version                                     
--------------------------------------------------------------------------------
 PostgreSQL 13.14.0-RisingWave-3.1.1 (04db7efd159bfe2941cd0aeaf1a42288d49a70ff)
```

No special driver. It is the same `psql` you use for Postgres, on port `4566`. Two things to know about RisingWave Cloud today: it is a 7-day free trial and then paid, and the default user signs in with a token that lasts 2 hours, so create a database user with a password for anything that stays connected.

### Load the data: four things that differ from Postgres

The Acme SQL started life as a Postgres dump, and it does not load as it is. These are the four changes it needed (checked on v3.1.1 and v3.1.2):

| Postgres | RisingWave | What the converter does |
|---|---|---|
| `SERIAL` | "Column type SERIAL is not supported" | writes ids 1..n explicitly |
| `VARCHAR(60)`, `NUMERIC(12,2)` | length and precision are not accepted | plain `VARCHAR`, `NUMERIC` |
| `CREATE INDEX` | works, but an index is a materialized view of its own | leaves the 8 indexes out |
| a write is visible at once | a write is visible after the next flush | ends every insert file with `FLUSH;` |

The last one is the one that will surprise you. Insert a row, select it back in the same session, and you may get nothing. RisingWave commits writes in checkpoints. `FLUSH;` waits for the checkpoint, and `SET RW_IMPLICIT_FLUSH TO true;` does that after every write.

The quickstart ships the converter (`convert-acme.py`) and a loader that feeds the converted files to `psql`, with the password in `PGPASSWORD` so it never sits on a command line:

```bash
export RW_HOST=<tenant>-<cluster>.<region>.risingwave.cloud RW_USER=<user> RW_PASSWORD='...'
# the local container instead: RW_HOST=127.0.0.1 RW_USER=root RW_PASSWORD= RW_SSLMODE=disable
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
```

Nine files, all `OK`, then the row count per table shown above. The loader is safe to re-run: the schema file drops and recreates the 8 tables.

### A materialized view that stays fresh

This is the part I like most. Average presence hours per department, over all 19,511 attendance rows, as a materialized view:

```sql
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_hours_by_department AS
SELECT d.name, ROUND(AVG(a.hours), 2) AS avg_hours, COUNT(*) AS punches
FROM attendance a
JOIN employee e ON e.id = a.employee_id
JOIN department d ON d.id = e.department_id
GROUP BY d.name;
```

```sql
SELECT * FROM mv_hours_by_department ORDER BY avg_hours DESC, name;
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

Now add one punch for an employee in Platform and read the view again. There is no `REFRESH MATERIALIZED VIEW` between the two reads. RisingWave has no such command.

```sql
INSERT INTO attendance (id, employee_id, on_date, hours, source)
SELECT 19512, MIN(e.id), DATE '2026-11-30', 12.00, 'badge'
FROM employee e JOIN department d ON d.id = e.department_id WHERE d.name = 'Platform';
FLUSH;
```

```text
-- before
   name   | avg_hours | punches 
----------+-----------+---------
 Platform |      7.98 |     716

-- after one INSERT
   name   | avg_hours | punches 
----------+-----------+---------
 Platform |      7.99 |     717
```

One row in, and the view moved from 716 punches to 717 and from 7.98 to 7.99 hours. Delete the row and it goes back to 716 and 7.98. RisingWave did not run the query again. It applied the change of one row to the stored result.

To see why, put `EXPLAIN` in front of the `CREATE MATERIALIZED VIEW`. The plan is a streaming job:

```text
 StreamMaterialize { columns: [name, avg_hours, punches], stream_key: [name], pk_columns: [name], pk_conflict: NoCheck }
 └─StreamProject { exprs: [department.name, RoundDigit(Case((count(attendance.hours) = 0:Int32), null:Decimal, (sum(attendance.hours) / count(attendance.hours)::Decimal)), 2:Int32) as $expr1, count] }
   └─StreamHashAgg { group_key: [department.name], aggs: [sum(attendance.hours), count(attendance.hours), count] }
     └─StreamExchange { dist: HashShard(department.name) }
       └─StreamHashJoin { type: Inner, predicate: employee.department_id = department.id }
         ├─StreamExchange { dist: HashShard(employee.department_id) }
         │ └─StreamHashJoin { type: Inner, predicate: attendance.employee_id = employee.id }
         │   ├─StreamExchange { dist: HashShard(attendance.employee_id) }
         │   │ └─StreamTableScan { table: attendance, columns: [employee_id, hours, id] }
         │   └─StreamExchange { dist: HashShard(employee.id) }
         │     └─StreamTableScan { table: employee, columns: [id, department_id] }
         └─StreamExchange { dist: HashShard(department.id) }
           └─StreamTableScan { table: department, columns: [id, name] }
```

Every operator is a `Stream…` operator. `StreamHashAgg` keeps a sum and two counts per department, so one new punch changes one group.

## Part 2: the same tables and the view as governed APIs

The view is fresh in RisingWave, and the people who need it are one step away. This is where Minimal comes in. Minimal is a governed data-access runtime: it connects to a database and serves REST and MCP APIs over its tables, views and materialized views at runtime, with permission templates, table governance, scoped access tokens and an audit log. It supports 14 databases today, RisingWave among them.

### Add the database

In Minimal Studio, add a database to a project. **Type** is RisingWave (Studio notes "connects as postgres"), port `4566`, database `acme`. For RisingWave Cloud, open **SSL and pool settings** and set **SSL mode** to `require`. Wait for the line "The Core can open this connection."

![Minimal Studio, Add a database dialog: type RisingWave, port 4566, database acme, SSL mode require, with the message "The Core can open this connection."](05-studio-add-database-risingwave-core-can-open.jpg)
*The connection form: type RisingWave, "connects as postgres", port 4566. The green line means the Core reached the cluster.*

Why `require`: RisingWave Cloud finds your cluster from the host name during the TLS handshake. With the driver's default mode, a failed try also fell back to a plain connection, and the cluster answered that one with "failed to get tenant identifier", which hides the real error. With `require` there is one connection, over TLS, and one clear answer.

### Index the tables and the view

**Table Indexing**, then **Index all tables**. Each of the 8 tables starts locked, serving reads only. The scan did not pick up the materialized view. To add it, choose `acme (postgres)`, type `mv_hours_by_department` and index it by name. Studio lists it as a `MATERIALIZED_VIEW`, and from here on it is governed like a table.

![Minimal Studio, Table Governance: eight acme tables and the materialized view mv_hours_by_department, each marked "fresh from indexing, serving reads only".](07-studio-table-governance-fresh.jpg)
*Fresh from indexing: every table and the view serve reads only. Create, update and delete are locked, and so are MCP and machine-to-machine access.*

### Say who may read

A permission template names which roles may act, per channel. `acme_hr_read` gives read to the `admin` role on Auto API (REST) and on MCP, and nothing else. In **Table Governance**, select the 8 tables and the view and assign it.

![Minimal Studio, Permission Templates: acme_hr_read grants Auto API read and MCP read to role admin; machine-to-machine is closed.](08-studio-permission-template.jpg)
*The `acme_hr_read` template: Auto API read and MCP read for `admin`, machine-to-machine closed.*

### Call it: 200

In **Access Tokens**, mint a read-only token. Save it as one line in a file only you can read (`headers.txt`, `chmod 600`): `LB-Access-Token: <token>`. Then call a table:

```bash
curl -H @headers.txt \
  "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme/department?pg=0&ps=3&oy=id.as"
```

```text
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-1007","created_at":"2021-01-04T00:00:00Z","head_email":"head.platform@acme.example","id":2,"name":"Platform"},{"cost_centre":"CC-1014","created_at":"2021-01-04T00:00:00Z","head_email":"head.data@acme.example","id":3,"name":"Data"}]

HTTP 200
```

The path is `/minimal/api/rest/auto/v1/<org>/<project>/pg/<database>/<table>`. `pg` is the code for Postgres-protocol databases, RisingWave included. Keep the `oy=id.as`: RisingWave returns rows in no fixed order, so ask for one.

### The materialized view is an endpoint too

The view has the same kind of path as a table:

```bash
curl -H @headers.txt \
  "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme/mv_hours_by_department?pg=0&ps=3&oy=name.as"
```

```text
[{"avg_hours":7.98,"name":"Data","punches":1969},{"avg_hours":7.98,"name":"Design","punches":1969},{"avg_hours":7.98,"name":"Engineering","punches":895}]

HTTP 200
```

![Minimal Studio, Auto API page: a GET on mv_hours_by_department returns 200 with ten rows of average hours and punches per department.](14-studio-auto-api-materialized-view-200.jpg)
*Studio's Auto API page runs the same call on the view: `200`.*

Now the two halves of this post meet. Ask the endpoint for Platform, add one punch in RisingWave, and ask again:

```text
$ curl ... "/mv_hours_by_department?pg=0&ps=1&name=eq.Platform"
[{"avg_hours":7.98,"name":"Platform","punches":716}]
HTTP 200

$ ./rw.sh <<< "INSERT INTO attendance (...) SELECT 19512, ...; FLUSH;"

$ curl ... "/mv_hours_by_department?pg=0&ps=1&name=eq.Platform"
[{"avg_hours":7.99,"name":"Platform","punches":717}]
HTTP 200
```

716 became 717 on the next call. RisingWave kept the view fresh, and Minimal read it. Nobody refreshed a view, cleared a cache or re-indexed anything. (The commands are shortened here; the full ones are in transcript 09, which also deletes the row and reads 716 again.)

### Lock a table: 403

In **Table Governance**, lock read on `acme.salary`. Run the calls again. `department` and the view still answer `200`. `salary` does not:

```text
{"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}

HTTP 403
```

Same token, same role, no restart. A lock always overrides what a template grants. Unlock `salary` and it answers `200` again.

![Minimal Studio, Table Governance: every acme table and the view follow acme_hr_read, and salary is shown as fully locked.](13-studio-table-governance-after.jpg)
*Table Governance after the lock: `salary` is "fully locked" and Studio says the template is overridden by locks.*

![Minimal Studio, Auto API page: a GET on the salary table returns 403 Forbidden.](15-studio-auto-api-salary-403.jpg)
*The same call from Studio: `403`, "insufficient permissions for this operation on this table, got [admin]".*

### MCP: the same rules for an AI client

A note first. RisingWave has its own MCP server, `risingwave-mcp`, and this is not a replacement for it or a comparison with it. Minimal's angle is governance for application reads: the roles, locks and audit log above apply to MCP calls as well as REST calls.

MCP access is closed until you open it. For this run, MCP read was opened on `acme.department` and on the view, and `acme.salary` stayed read-locked. The caller is a token of type "MCP agent" owned by an `mcp:` user. The quickstart's `mcp.sh` makes the calls:

```text
$ tools/list
115 tools

$ tools/call auto_read_rows
  {"type":"pg","schema":"acme","table":"department","query":{"oy":"id.as"},"page_size":3,"page_number":0}
[{"cost_centre":"CC-1000", ... "id":1,"name":"Engineering"}, ... {"id":2,"name":"Platform"}, ... {"id":3,"name":"Data"}]

$ tools/call auto_read_rows
  {"type":"pg","schema":"acme","table":"mv_hours_by_department","query":{"oy":"name.as"},"page_size":3,"page_number":0}
[{"avg_hours":7.98,"name":"Data","punches":1969},{"avg_hours":7.98,"name":"Design","punches":1969},{"avg_hours":7.98,"name":"Engineering","punches":895}]

$ tools/call auto_read_rows
  {"type":"pg","schema":"acme","table":"salary","query":{"oy":"id.as"},"page_size":3,"page_number":0}
the API answered 403 Forbidden: {"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}
```

The MCP door lists 115 tools. `auto_read_rows` returns the same department rows and the same view rows as the REST calls. On `salary` it gets the same `403`. (The department rows are shortened here; the full output is in transcript 05.)

![Minimal Studio, Access dialog for acme.department: read is open table-wide and on MCP, everything else is locked or blocked.](12-studio-access-department-mcp-read-open.jpg)
*Opening MCP read on one table. Studio checks in this order: visibility, locks, template, row scope.*

One thing to know: the Core's operator must switch MCP on for the space first, or the MCP door answers `403` to everything.

### The audit log

Every call is in the activity log with its caller. Filtered to the RisingWave path (`/pg/acme/`), the newest rows of this run are:

```text
METHOD  STATUS  PATH                                                                 USER      LATENCY  TYPE  TIME
GET     200     /minimal/api/rest/auto/v1/acme/hrd/pg/acme/department                mcp:demo  66.6ms   auto  19:52:19
GET     200     /minimal/api/rest/auto/v1/acme/hrd/pg/acme/mv_hours_by_department    mcp:demo  69.1ms   auto  19:52:19
GET     403     /minimal/api/rest/auto/v1/acme/hrd/pg/acme/salary                    mcp:demo  98us     auto  19:52:19
GET     403     /minimal/api/rest/auto/v1/acme/hrd/pg/acme/salary                    admin     417us    auto  19:52:17
GET     200     /minimal/api/rest/auto/v1/acme/hrd/pg/acme/department                admin     132.3ms  auto  19:52:17
GET     200     /minimal/api/rest/auto/v1/acme/hrd/pg/acme/mv_hours_by_department    admin     70.4ms   auto  19:52:17
```

`admin` is the owner of the REST token. `mcp:demo` is the MCP agent. Both got a `200` on `department` and on the view, and a `403` on `salary`. The refusals took microseconds. The reads took 66 to 132 ms, and that includes the trip from my laptop to a cluster in Singapore. This is one run, not a benchmark.

![Minimal Studio, Activity Log filtered to /pg/acme/: calls from admin and from mcp:demo, 200 on department and the view, 403 on salary.](16-studio-activity-log-both-users.jpg)
*The activity log: both callers, both outcomes.*

### One gotcha: after ALTER TABLE, call twice

I added a column to `holiday` in RisingWave and called its endpoint straight away:

```text
$ ./rw.sh <<< "ALTER TABLE holiday ADD COLUMN is_optional BOOLEAN DEFAULT FALSE;"

$ curl ... "/holiday?pg=0&ps=1&oy=id.as"
{"code":417,"status":"Expectation Failed","message":"unable to perform select","details":"ERROR: Failed to execute the statement\n\nCaused by these errors (recent errors listed first):\n  1: Scheduler error\n  2: Streaming vnode mapping not found for fragment 25\n (SQLSTATE XX000)"}
HTTP 417

$ curl ... "/holiday?pg=0&ps=1&oy=id.as"
[{"id":1,"is_optional":false,"name":"New Year","observed":"2021-01-01T00:00:00Z","region":"UK"}]
HTTP 200
```

The first call after the change failed once with an error from RisingWave. The second returned the new column, with no re-index and no restart. Dropping the column behaved the same way. My reading is that RisingWave rebuilds the table's streaming job on `ALTER TABLE` and an open connection still points at the old one; I have not confirmed that with the RisingWave team. If your client retries once, you will not notice.

## Four things to build with it

1. **A live metrics endpoint.** Put the aggregation in a materialized view, and serve the view. Readers get the current number over REST without a cache or a cron job.
2. **A read-only HR data service.** Internal tools read `department`, `employee` and `attendance` over REST, and `salary` stays locked until someone with a reason asks for it.
3. **A governed MCP source for an assistant.** Open MCP read table by table. A refused call is a normal, logged outcome.
4. **One token per consumer.** Mint a separate token for each tool or team, so the audit log tells you who asked for what.

## Try it

More films: [short cut](https://youtu.be/Hc21YWpSOFU) · [Studio walkthrough](https://youtu.be/sI_RzmogC_E) · [under a minute](https://youtube.com/shorts/A3jWKJinjhw).

The quickstart (converter, loader, queries, smoke scripts and every transcript quoted above) is not public yet (link coming). To run Minimal on your own machine, start at https://github.com/littlebitlabs/minimal-pitstop?utm_source=risingwave&utm_medium=blog&utm_campaign=tier3. More about Minimal: https://littlebitlabs.com/?utm_source=risingwave&utm_medium=blog&utm_campaign=tier3.

If you run the quickstart and something does not match this post, tell us: hello@littlebitlabs.com.
