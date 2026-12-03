---
title: "Instant governed REST + MCP APIs on TiDB"
description: "Load a small HR dataset into TiDB Cloud Starter with a stock mysql client, run one HTAP query on TiFlash, then serve the same tables as REST and MCP APIs with per-table governance. Real commands, real output."
date: 2026-12-03
draft: false
tags: ["tidb", "mysql", "api", "mcp"]
series: ["Databases"]
author: "Littlebit Labs"
---

*Disclosure: Littlebit Labs makes Minimal. The quickstart in this post is Apache-2.0. Minimal itself is a commercial, closed-source product.*

TiDB speaks the MySQL protocol, and it can keep a columnar copy of a table next to the row store. So one database can take the writes and answer the reports. This post tries both on a small dataset, on a free TiDB Cloud Starter instance. Then it puts a governed API over the same tables: REST and MCP, with a token, a permission template, and a table lock you can flip to watch a `403` appear.

Everything below was run for this post. The output is pasted from the transcripts in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/tidb).

{{< video id="zAEYiSH-J1U" title="Minimal on TiDB: full walkthrough" >}}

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

It is small on purpose. It has one table worth aggregating (`attendance`) and one table you would not hand to everybody (`salary`). That is enough to show both halves of this post.

## Part 1: TiDB

### Connect with a stock mysql client

No special driver. This is the plain `mysql` client over TLS, with the password in the `MYSQL_PWD` environment variable so it never sits on a command line:

```bash
mysql --host gateway01.<region>.prod.aws.tidbcloud.com --port 4000 \
  --user "<prefix>.root" --ssl-mode=VERIFY_IDENTITY --ssl-ca=/etc/ssl/cert.pem \
  -e "SELECT VERSION()"
```

```text
+-------------------------------+
| VERSION()                     |
+-------------------------------+
| 8.0.11-TiDB-v8.5.3-serverless |
+-------------------------------+
```

Three things to know about Starter: the port is `4000`, TLS is required, and the user name carries your cluster's prefix (`<prefix>.root`).

### Load the data

The Acme SQL started life as a Postgres dump. The quickstart ships a converter (`convert-acme.py`) and a loader that feeds the converted files to the same `mysql` client:

```bash
export TIDB_HOST=gateway01.<region>.prod.aws.tidbcloud.com TIDB_PORT=4000
export TIDB_USER='<prefix>.root' TIDB_PASSWORD='...'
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

If you would rather stay on your laptop, the same scripts work against the container: `docker run -d -p 4000:4000 pingcap/tidb:v8.5.3`, with `TIDB_HOST=127.0.0.1 TIDB_USER=root TIDB_PASSWORD= TIDB_TLS=off`. The TiFlash step below needs TiDB Cloud, or any cluster with TiFlash.

### HTAP: add a columnar replica, keep the SQL

This is the part I like most. You do not move the data anywhere. You ask TiDB to keep a columnar (TiFlash) replica of the tables:

```sql
ALTER TABLE acme.attendance SET TIFLASH REPLICA 1;
ALTER TABLE acme.employee   SET TIFLASH REPLICA 1;
ALTER TABLE acme.department SET TIFLASH REPLICA 1;
```

Then check that the replica is ready:

```sql
SELECT TABLE_NAME, REPLICA_COUNT, AVAILABLE, PROGRESS
FROM information_schema.tiflash_replica WHERE TABLE_SCHEMA = 'acme' ORDER BY TABLE_NAME;
```

```text
+------------+---------------+-----------+----------+
| TABLE_NAME | REPLICA_COUNT | AVAILABLE | PROGRESS |
+------------+---------------+-----------+----------+
| attendance |             2 |         1 |        1 |
| department |             2 |         1 |        1 |
| employee   |             2 |         1 |        1 |
+------------+---------------+-----------+----------+
```

Note the `2`. I asked for 1 replica. TiDB Cloud Starter always keeps 2 and adjusts the number by itself. Nothing is wrong; just quote what the cluster reports.

Now the query. Average presence hours per department, over all 19,511 attendance rows:

```sql
USE acme;
SELECT /*+ READ_FROM_STORAGE(TIFLASH[a, e, d]) */ d.name, ROUND(AVG(a.hours), 2) AS avg_hours, COUNT(*) AS punches
FROM acme.attendance a
JOIN acme.employee e ON e.id = a.employee_id
JOIN acme.department d ON d.id = e.department_id
GROUP BY d.name ORDER BY avg_hours DESC, d.name;
```

```text
+-------------+-----------+---------+
| name        | avg_hours | punches |
+-------------+-----------+---------+
| Finance     |      8.01 |    1253 |
| Legal       |      8.00 |    2506 |
| Support     |      8.00 |    2506 |
| Field Sales |      7.99 |    1611 |
| Data        |      7.98 |    1969 |
| Design      |      7.98 |    1969 |
| Engineering |      7.98 |     895 |
| People      |      7.98 |    2506 |
| Platform    |      7.98 |     716 |
| Product     |      7.97 |    1253 |
| Security    |      7.97 |    2327 |
+-------------+-----------+---------+
```

It is ordinary SQL. The only new thing is the hint, and you can drop it and let the optimizer choose. To see where the query ran, put `EXPLAIN` in front of it. Here are the operator, the task and the table from that plan:

```text
 Sort_13                                       root
 └─TableReader_82                          root
   └─ExchangeSender_81                     mpp[tiflash]
     └─Projection_16                       mpp[tiflash]
       └─Projection_77                     mpp[tiflash]
         └─HashAgg_78                      mpp[tiflash]
           └─ExchangeReceiver_80           mpp[tiflash]
             └─ExchangeSender_79           mpp[tiflash]
               └─HashAgg_75                mpp[tiflash]
                 └─Projection_64           mpp[tiflash]
                   └─HashJoin_63           mpp[tiflash]
                     ├─ExchangeReceiver_35(Build) mpp[tiflash]
                     │ └─ExchangeSender_34 mpp[tiflash]
                     │   └─TableFullScan_33 mpp[tiflash]  table:d
                     └─Projection_32(Probe) mpp[tiflash]
                       └─HashJoin_27       mpp[tiflash]
                         ├─ExchangeReceiver_30(Build) mpp[tiflash]
                         │ └─ExchangeSender_29 mpp[tiflash]
                         │   └─TableFullScan_28 mpp[tiflash]  table:a
                         └─TableFullScan_31(Probe) mpp[tiflash]  table:e
```

All three table scans, both joins and the aggregation read `mpp[tiflash]`. Only the final sort runs on the TiDB node.

### The gotcha that cost me time

The `READ_FROM_STORAGE` hint names table aliases (`a`, `e`, `d`). To match them, TiDB needs a current database. If you run the query with fully qualified table names but without `USE acme;` first, TiDB warns and reads the row store instead. You still get the right answer, so it is easy to miss. Keep the `USE acme;` line, and check the plan for `mpp[tiflash]`.

## The cloud flow: TiDB Cloud Starter

We ran this on a Starter instance (TiDB v8.5.3) in AWS Singapore. Offer details are as we read them in November 2026; check them before you start.

1. **Create** a Starter instance in the TiDB Cloud console. It is free up to 5 GiB of row storage, 5 GiB of columnar storage and 50 million request units a month.
2. **Collect** the connection details: host `gateway01.<region>.prod.aws.tidbcloud.com`, port `4000`, user `<prefix>.root` and your password. TLS is mandatory.
3. **Check** the connection with the stock `mysql` client, then load the data with `./load-acme.sh`.
4. **Add** the same host to Minimal: type TiDB, SSL mode `require`, database `acme`.
5. **Delete** the instance when you are done.

Worth knowing: on AWS public endpoints an idle connection is closed after 340 seconds.

## Part 2: the same tables as governed APIs

The data is in TiDB and the people who need it are one step away. This is where Minimal comes in. Minimal is a governed data-access runtime: it connects to a database and serves REST and MCP APIs over its tables at runtime, with permission templates, table governance, scoped access tokens and an audit log. It supports 14 databases today, TiDB among them.

### Add the database

In Minimal Studio, add the database to a project. **Type** is TiDB (Studio notes "connects as mysql"), port `4000`, **SSL mode** `require`, database `acme`. Wait for the line "The Core can open this connection."

![Minimal Studio, New project dialog: a database connection of type TiDB, port 4000, database acme, with the message "The Core can open this connection."](05-studio-new-project-tidb-core-can-open.jpg)
*The connection form: type TiDB, "connects as mysql", port 4000. The green line means the Core reached TiDB Cloud.*

### Index the tables

**Table Indexing**, then **Index all tables**. Each of the 8 tables starts locked, serving reads only.

![Minimal Studio, Table Governance: the eight acme tables, each marked "fresh from indexing, serving reads only".](07-studio-table-governance-fresh.jpg)
*Fresh from indexing: every table serves reads only. Create, update and delete are locked, and so are MCP and machine-to-machine access.*

### Say who may read

A permission template names which roles may act, per channel. Create `acme_hr_read`: read for your role on Auto API (REST) and on MCP, everything else closed. Then, in **Table Governance**, select all tables and assign it.

![Minimal Studio, Permission Templates: a new template named acme_hr_read with read open for role admin on Auto API and MCP, and everything else closed.](08-studio-permission-template.jpg)
*The `acme_hr_read` template: Auto API read and MCP read for `admin`, machine-to-machine closed.*

### Call it: 200

In **Access Tokens**, mint a read-only token. Save it as one line in a file only you can read (`headers.txt`, `chmod 600`): `LB-Access-Token: <token>`. Then call the table:

```bash
curl -H @headers.txt \
  "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ms/acme/department?pg=0&ps=3&oy=id.as"
```

```text
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-1007","created_at":"2021-01-04T00:00:00Z","head_email":"head.platform@acme.example","id":2,"name":"Platform"},{"cost_centre":"CC-1014","created_at":"2021-01-04T00:00:00Z","head_email":"head.data@acme.example","id":3,"name":"Data"}]

HTTP 200
```

The path is `/minimal/api/rest/auto/v1/<org>/<project>/ms/<database>/<table>`. `ms` is the code for MySQL-protocol databases, TiDB included. `salary` answers `200` in the same way at this point.

![Minimal Studio, Auto API page: a GET on the department table returns 200 with ten rows.](14-studio-auto-api-department-200.jpg)
*Studio's Auto API page runs the same call on `department`: `200`.*

### Lock a table: 403

In **Table Governance**, lock read on `acme.salary`. Run the same two calls again. `department` still answers `200`. `salary` does not:

```text
{"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}

HTTP 403
```

Same token, same role, no restart. A lock always overrides what a template grants. Unlock `salary` and it answers `200` again.

![Minimal Studio, Table Governance: every acme table follows acme_hr_read, and salary is shown as fully locked.](13-studio-table-governance-after.jpg)
*Table Governance after the lock: `salary` is "fully locked" and Studio says the template is overridden by locks.*

![Minimal Studio, Auto API page: a GET on the salary table returns 403 Forbidden.](15-studio-auto-api-salary-403.jpg)
*The same call from Studio: `403`, "insufficient permissions for this operation on this table, got [admin]".*

### MCP: the same rules for an AI client

A note first. PingCAP has its own TiDB MCP Server, and this is not a replacement for it or a comparison with it. Minimal's angle is governance for application access: the roles, locks and audit log above apply to MCP calls as well as REST calls.

MCP access is closed until you open it. For this run, MCP read was opened on `acme.department` only, and `acme.salary` stayed read-locked. The caller is a token of type "MCP agent" owned by an `mcp:` user. The quickstart's `mcp.sh` makes the calls:

```text
$ tools/list
115 tools

$ tools/call auto_read_rows
  {"type":"ms","schema":"acme","table":"department","page_size":3,"page_number":0}
[{"cost_centre":"CC-1000", ... "id":1,"name":"Engineering"}, ... {"id":2,"name":"Platform"}, ... {"id":3,"name":"Data"}]

$ tools/call auto_read_rows
  {"type":"ms","schema":"acme","table":"salary","page_size":3,"page_number":0}
the API answered 403 Forbidden: {"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}
```

The MCP door lists 115 tools. `auto_read_rows` on `department` returns the same three rows as the REST call. On `salary` it gets the same `403`. (The department rows are shortened here; the full output is in transcript 05.)

![Minimal Studio, Access dialog for acme.department: read is open table-wide and on MCP, everything else is locked or blocked.](12-studio-access-department-mcp-read-open.jpg)
*Opening MCP read on one table. Studio checks in this order: visibility, locks, template, row scope.*

One thing to know: the Core's operator must switch MCP on for the space first, or the MCP door answers `403` to everything.

### The audit log

Every call is in the activity log with its caller. Filtered to the TiDB path (`/ms/acme/`), the log for this run shows four calls from two callers:

```text
METHOD  STATUS  PATH                                                       USER      LATENCY   TYPE  TIME
GET     403     /minimal/api/rest/auto/v1/acme/hrd/ms/acme/salary          mcp:demo  178us     auto  18:18:57
GET     200     /minimal/api/rest/auto/v1/acme/hrd/ms/acme/department      mcp:demo  3622.4ms  auto  18:18:57
GET     403     /minimal/api/rest/auto/v1/acme/hrd/ms/acme/salary          admin     212us     auto  18:05:25
GET     200     /minimal/api/rest/auto/v1/acme/hrd/ms/acme/department      admin     54.7ms    auto  18:05:09
```

`admin` is the owner of the REST token. `mcp:demo` is the MCP agent. Both got a `200` on `department` and a `403` on `salary`.

![Minimal Studio, Activity Log filtered to /ms/acme/: four calls, two from admin and two from mcp:demo, each a 200 on department and a 403 on salary.](16-studio-activity-log-both-users.jpg)
*The activity log: both callers, both outcomes.*

Look at the latency column. One read took 3622.4 ms and another took 54.7 ms. The slow one was the first call after the Core's connection to TiDB Cloud had been idle. Starter closes idle connections after 340 s, so the next call pays for a new connection. The warm read took 54.7 ms. This is one measurement from one run, not a benchmark, but it is worth knowing before you put a dashboard on a free instance.

## Four things to build with it

1. **A read-only HR data service.** Keep the template as it is. Internal tools read `department`, `employee` and `attendance` over REST, and `salary` stays locked until someone with a reason asks for it.
2. **A governed MCP source for an assistant.** Open MCP read table by table, as done here for `department`. A refused call is a normal, logged outcome.
3. **A reporting endpoint on TiFlash.** The average-hours query is a good candidate for a Custom API in Studio. I have not run that one for this post.
4. **One token per consumer.** Mint a separate token for each tool or team, so the audit log tells you who asked for what.

## Try it

More films: [short cut](https://youtu.be/Rym-4HMcbKE) · [Studio walkthrough](https://youtu.be/RfVbfOeY_QQ) · [under a minute](https://youtube.com/shorts/8Qr4oxkgE_s).

The quickstart (converter, loader, queries, smoke scripts and every transcript quoted above) is in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/tidb). To run Minimal on your own machine, start at https://github.com/littlebitlabs/minimal-pitstop?utm_source=tidb&utm_medium=blog&utm_campaign=tier3. More about Minimal: https://littlebitlabs.com/?utm_source=tidb&utm_medium=blog&utm_campaign=tier3.

If you run the quickstart and something does not match this post, tell us: hello@littlebitlabs.com.
