---
title: "Instant governed REST + MCP APIs on StarRocks"
description: "Load a small HR dataset into StarRocks, roll attendance up with an asynchronous materialized view that the optimizer reads for you, then serve the tables and the roll-up as REST and MCP APIs with per-table governance. Real commands, real output."
date: 2026-12-03
draft: false
tags: ["starrocks", "olap", "api", "mcp"]
series: ["Databases"]
author: "Littlebit Labs"
---

*Disclosure: Littlebit Labs makes Minimal. The quickstart in this post is Apache-2.0. Minimal itself is a commercial, closed-source product.*

StarRocks is an analytical database that speaks the MySQL protocol. You connect with the `mysql` client you already have, you write SQL you already know, and the engine underneath is columnar and vectorised. This post loads a small dataset into StarRocks on PhoenixAI Cloud (the managed StarRocks service formerly called CelerData Cloud; StarRocks 4.1.8-ee), asks it one analytical question, and shows a feature that is easy to miss: an asynchronous materialized view that the optimizer reads in place of your base tables, without you changing the query. Then it puts a governed API over the same tables: REST and MCP, with a token, a permission template, and a table lock you can flip to watch a `403` appear. The roll-up becomes an endpoint too.

Everything below was run for this post. The output is pasted from the transcripts in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/starrocks).

{{< video id="SHFVgqq9MwE" title="Minimal on StarRocks: full walkthrough" >}}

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

It is small on purpose. It has one table that analysts aggregate (`attendance`: one row per person per working day) and one table you would not hand to everybody (`salary`). That is enough to show both halves of this post.

## Part 1: StarRocks

### Connect with the mysql client

StarRocks' frontend listens on port 9030 for the MySQL protocol. No special driver. The quickstart's `sr.sh` wraps the stock client and keeps the password in `MYSQL_PWD`, never on a command line:

```bash
export SR_HOST=<cluster endpoint> SR_PORT=9030 SR_USER=admin SR_PASSWORD='...' SR_TLS=require
./sr.sh < queries/version.sql
```

```text
+------------------+----------------+
| starrocks        | mysql_protocol |
+------------------+----------------+
| 4.1.8-ee-2438aa5 | 8.0.33         |
+------------------+----------------+
```

### Load the data: what changes from MySQL

The Acme SQL is written for Postgres. `convert-acme.py` turns it into StarRocks SQL, and four things change:

```sql
CREATE TABLE salary (
    id INT NOT NULL,
    employee_id INT NOT NULL,
    amount DECIMAL(12,2) NOT NULL,
    currency VARCHAR(12) NOT NULL,
    effective_on DATE NOT NULL
)
PRIMARY KEY (id)
DISTRIBUTED BY HASH(id);
```

1. **The table model.** Every table is a Primary Key table, so updates and deletes by `id` work the way an application expects. The key goes after the column list, not inline.
2. **Distribution is required.** `DISTRIBUTED BY HASH(id)` says how rows spread across tablets. StarRocks picks the bucket count.
3. **No secondary indexes.** The Postgres file has eight `CREATE INDEX` lines. They are dropped: StarRocks stores columns, sorts by key, and scans fast without them.
4. **`VARCHAR` length is bytes.** `VARCHAR(120)` in Postgres holds 120 characters; in StarRocks it holds 120 bytes. Names such as "Priya Bergström" need more than one byte per character, so the quickstart sizes text columns at four times the Postgres length.

Replication is left to the cluster: one copy on the single-node container, the managed default on a cloud cluster.

```bash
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
09-attendance-monthly.sql       OK
```

Ten files, all `OK`, then the row count per table shown above. The loader is safe to re-run. If you would rather stay on your laptop, the same scripts work against the container in the quickstart's `compose.yaml` (`starrocks/allin1-ubuntu:4.1.8`, one frontend and one backend in one container).

### An asynchronous materialized view

The question: how many hours did each department log, month by month? That is a three-table join and a group-by over every attendance row. A dashboard asks it again and again, so StarRocks can keep the answer:

```sql
CREATE MATERIALIZED VIEW attendance_monthly
DISTRIBUTED BY HASH(department_id)
REFRESH ASYNC
AS
SELECT e.department_id,
       d.name AS department,
       date_trunc('month', a.on_date) AS month,
       COUNT(*) AS punches,
       SUM(a.hours) AS hours
FROM attendance a
JOIN employee e ON e.id = a.employee_id
JOIN department d ON d.id = e.department_id
GROUP BY e.department_id, d.name, date_trunc('month', a.on_date);
```

`REFRESH ASYNC` means StarRocks refreshes it in the background when the base tables change. The view holds 99 rows: 11 departments (one has nobody in it) by 9 months.

### The optimizer reads it for you

Now ask the question against the base tables, as an analyst would, without naming the view:

```sql
SELECT d.name AS department, date_trunc('month', a.on_date) AS month,
       COUNT(*) AS punches, SUM(a.hours) AS hours
FROM attendance a
JOIN employee e ON e.id = a.employee_id
JOIN department d ON d.id = e.department_id
WHERE a.on_date >= '2026-01-01'
GROUP BY d.name, date_trunc('month', a.on_date)
ORDER BY month, department
LIMIT 12;
```

```text
+-------------+------------+---------+---------+
| department  | month      | punches | hours   |
+-------------+------------+---------+---------+
| Data        | 2026-01-01 |     242 | 1933.26 |
| Design      | 2026-01-01 |     242 | 1934.58 |
| Engineering | 2026-01-01 |     110 |  878.57 |
| Field Sales | 2026-01-01 |     198 | 1585.42 |
| Finance     | 2026-01-01 |     154 | 1221.81 |
| Legal       | 2026-01-01 |     308 | 2458.57 |
| People      | 2026-01-01 |     308 | 2461.97 |
| Platform    | 2026-01-01 |      88 |  695.45 |
| Product     | 2026-01-01 |     154 | 1222.54 |
| Security    | 2026-01-01 |     286 | 2260.59 |
| Support     | 2026-01-01 |     308 | 2467.51 |
| Data        | 2026-02-01 |     220 | 1765.06 |
+-------------+------------+---------+---------+
```

And the plan:

```text
|      TABLE: attendance_monthly                                                  |
|      PREDICATES: 26: month >= '2026-01-01'                                      |
|      rollup: attendance_monthly                                                 |
|      MaterializedView: true                                                     |
```

The query names `attendance`, `employee` and `department`. The plan scans `attendance_monthly`. StarRocks saw that the view already holds the join and the monthly group-by, rewrote the query to read it, and even moved the date filter onto the view's `month` column. Nobody had to change the dashboard's SQL. Keep the name in mind: `attendance_monthly` comes back in part 2.

## The cloud flow: PhoenixAI Cloud

PhoenixAI Cloud (formerly CelerData) runs StarRocks inside your own cloud account. We used AWS Mumbai and engine `4.1.8-ee`. The trial was 30 days with no card in November 2026, but AWS still bills you for the machines.

1. **Create** a cluster in the console: AWS, a region, "Try free cluster size", then quick deployment by CloudFormation.
2. **Run the stack** in your AWS account and set the `admin` password when it asks.
3. **Connect** with the `mysql` client on port `9030`. Our endpoint was a public IP, so we used TLS mode `require`.
4. **Load** the data with `./load-acme.sh`.
5. **Add** the same endpoint to Minimal: type StarRocks, SSL mode `require`, database `acme_sr`.
6. **Clean up both sides:** release the cluster, then delete the CloudFormation stack. Until then AWS keeps billing.

## Part 2: the same tables as governed APIs

The data is in StarRocks and the people who need it are one step away. This is where Minimal comes in. Minimal is a governed data-access runtime: it connects to a database and serves REST and MCP APIs over its tables and views at runtime, with permission templates, table governance, scoped access tokens and an audit log. It supports 14 databases today, StarRocks among them.

### Add the database

In Minimal Studio, add the database to a project. **Type** is StarRocks (Studio notes "connects as mysql"), your cluster's endpoint, port `9030`, user `admin`, database `acme_sr`, **SSL mode** `require`. Wait for the line "The Core can open this connection."

![Minimal Studio, Add a database: type StarRocks (connects as mysql), port 9030, user admin, database acme_sr, SSL mode require, with the message "The Core can open this connection."](05-studio-add-database-starrocks-core-can-open.jpg)
*The connection form. The green line means the Core reached the cluster in AWS.*

### Index the tables, and the roll-up

Adding the database already indexed the 8 tables. To add the materialized view, in **Table Indexing**, step 2, type the names (the 8 tables and `attendance_monthly`) and click **Index tables**: the tables are refreshed and `attendance_monthly` is created as a `VIEW`. Each one starts locked, serving reads only. Nothing from StarRocks' own schemas (`information_schema`, `_statistics_`, `sys`) was indexed; a read token asking for them gets `412`, "no table, view, or materialized view named ...".

![Minimal Studio, Table Indexing: eight tables refreshed and attendance_monthly created as a VIEW.](06-studio-table-indexing-result.jpg)
*`attendance_monthly` is indexed as a `VIEW`.*

### Say who may read

A permission template names which roles may act, per channel. Create `acme_hr_read`: read for your role on Auto API (REST) and on MCP, everything else closed. Then, in **Table Governance**, assign it to the 9 objects.

![Minimal Studio, Table Governance: the acme_sr tables and attendance_monthly, each following acme_hr_read.](10-studio-template-assigned.jpg)
*Every table follows `acme_hr_read`. The fresh-index locks still close MCP until you open it table by table.*

### Call it: 200, and the roll-up is an endpoint

In **Access Tokens**, mint a read-only token. Save it as one line in a file only you can read (`headers.txt`, `chmod 600`): `LB-Access-Token: <token>`. The quickstart's `smoke.sh` makes three calls:

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ms/acme_sr/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-1007","created_at":"2021-01-04T00:00:00Z","head_email":"head.platform@acme.example","id":2,"name":"Platform"},{"cost_centre":"CC-1014","created_at":"2021-01-04T00:00:00Z","head_email":"head.data@acme.example","id":3,"name":"Data"}]

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ms/acme_sr/attendance_monthly?pg=0&ps=3&oy=month.as,department_id.as"
[{"department":"Engineering","department_id":1,"hours":"345.50","month":"2025-08-01T00:00:00Z","punches":45},{"department":"Platform","department_id":2,"hours":"280.05","month":"2025-08-01T00:00:00Z","punches":36},{"department":"Data","department_id":3,"hours":"783.55","month":"2025-08-01T00:00:00Z","punches":99}]

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ms/acme_sr/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,currency"
[{"amount":"121762.00","currency":"GBP","employee_id":1,"id":1},{"amount":"129920.05","currency":"GBP","employee_id":1,"id":2},{"amount":"139066.43","currency":"GBP","employee_id":1,"id":3}]

HTTP 200
```

The second one is the point of this post. The materialized view from part 1 is now a REST endpoint: the same department-by-month roll-up (45, 36 and 99 punches for August 2025), sorted and paged by the API. StarRocks keeps the roll-up fresh; Minimal serves it. `salary` answers `200` in the same way at this point.

![Minimal Studio, Auto API page: a GET on attendance_monthly returns 200 with ten rows.](14-studio-auto-api-attendance-monthly-200.jpg)
*Studio's Auto API page runs the same call on `attendance_monthly`: `200` in 73 ms.*

The path is `/minimal/api/rest/auto/v1/<org>/<project>/ms/<database>/<table>`. `ms` is the code for MySQL-protocol databases, StarRocks included.

### Lock a table: 403

In **Table Governance**, lock read on `salary`. Run the same calls again. `department` and `attendance_monthly` still answer `200`. `salary` does not:

```text
{"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}

HTTP 403
```

Same token, same role, no restart. A lock always overrides what a template grants. Unlock `salary` and it answers `200` again.

![Minimal Studio, Auto API page: a GET on salary returns 403 Forbidden.](15-studio-auto-api-salary-403.jpg)
*The same call from Studio: `403`.*

### MCP: the same rules for an AI client

A note first. StarRocks has an official MCP server, `mcp-server-starrocks`, for running SQL and exploring schemas. This is not a replacement for it. Minimal's part is governance for application and agent access: the roles, locks and audit log above apply to MCP calls as well as REST calls.

MCP access is closed until you open it. For this run, MCP read was opened on `department` only, and `salary` stayed read-locked. The caller is a token of type "MCP agent" owned by an `mcp:` user. The quickstart's `mcp.sh` makes the calls:

```text
$ tools/list
115 tools

$ tools/call auto_read_rows
  {"type":"ms","schema":"acme_sr","table":"department","page_size":3,"page_number":0,"query":{"oy":"id.as"}}
[{"cost_centre":"CC-1000", ... "id":1,"name":"Engineering"}, ... {"id":2,"name":"Platform"}, ... {"id":3,"name":"Data"}]

$ tools/call auto_read_rows
  {"type":"ms","schema":"acme_sr","table":"salary","page_size":3,"page_number":0,"query":{"oy":"id.as"}}
the API answered 403 Forbidden: {"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}
```

The same three rows as the REST call, and the same `403`. (The department rows are shortened here; the full output is in transcript 05.) One StarRocks detail: without a sort, StarRocks returns rows in storage order, so the call asks for `oy: id.as`.

The Core's operator must switch MCP on for the space first, or the MCP door answers `403` to everything.

### The audit log

Every call is in the activity log with its caller. Filtered to the StarRocks path (`/ms/acme_sr/`):

```text
METHOD  STATUS  PATH                                                               USER      LATENCY  TIME
GET     200     /minimal/api/rest/auto/v1/acme/hrd/ms/acme_sr/attendance_monthly   admin     42.1ms   22:40:05
GET     403     /minimal/api/rest/auto/v1/acme/hrd/ms/acme_sr/salary               admin     125us    22:40:05
GET     200     /minimal/api/rest/auto/v1/acme/hrd/ms/acme_sr/department           mcp:demo  39.9ms   22:40:05
GET     403     /minimal/api/rest/auto/v1/acme/hrd/ms/acme_sr/salary               mcp:demo  63us     22:40:05
GET     200     /minimal/api/rest/auto/v1/acme/hrd/ms/acme_sr/department           admin     44.4ms   22:40:05
```

`admin` owns the REST token; `mcp:demo` is the MCP agent. Both got `200` where they were allowed and `403` on `salary`. A refusal takes microseconds, because it is decided before StarRocks is asked; the reads took about 40 ms from a laptop to the cluster in AWS Mumbai. That is one run, not a benchmark.

![Minimal Studio, Activity Log filtered to /ms/acme_sr/: calls from admin and mcp:demo, 200 on department and attendance_monthly, 403 on salary.](16-studio-activity-log-both-users.jpg)
*The activity log: both callers, both outcomes.*

### Change the schema, keep the endpoint

Add a column to `holiday` in StarRocks and call the same endpoint: the column is there on the very next call, with no re-index and no restart.

```text
$ ./sr.sh <<< 'ALTER TABLE acme_sr.holiday ADD COLUMN is_optional BOOLEAN NOT NULL DEFAULT "false";'
$ curl -H "LB-Access-Token: $TOKEN" ".../ms/acme_sr/holiday?pg=0&ps=1&oy=id.as"
[{"id":1,"is_optional":0,"name":"New Year","observed":"2021-01-01T00:00:00Z","region":"UK"}]
HTTP 200
```

StarRocks applied the column change in the same second (`SHOW ALTER TABLE COLUMN` reports it `FINISHED`). Dropping the column again works the same way.

## Four things to build with it

1. **A department-hours feed.** `attendance_monthly` is already an endpoint, and StarRocks refreshes it when attendance changes (`REFRESH ASYNC`). A dashboard reads the roll-up, never the raw rows.
2. **A read-only HR data service.** Keep the template as it is. Internal tools read `department`, `employee` and `attendance`, and `salary` stays locked until someone with a reason asks.
3. **A governed MCP source for an assistant.** Open MCP read table by table, as done here for `department`. A refused call is a normal, logged outcome.
4. **One token per consumer.** Mint a separate token for each tool or team, so the audit log tells you who asked for what.

## Try it

More films: [short cut](https://youtu.be/ssL7TCNQfSU) · [Studio walkthrough](https://youtu.be/cWxaFVRchKE) · [under a minute](https://youtube.com/shorts/rjfjpBjtpZ8).

The quickstart (loader, queries, smoke scripts and every transcript quoted above) is in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/starrocks). To run Minimal on your own machine, start at https://github.com/littlebitlabs/minimal-pitstop?utm_source=starrocks&utm_medium=blog&utm_campaign=tier3. More about Minimal: https://littlebitlabs.com/?utm_source=starrocks&utm_medium=blog&utm_campaign=tier3.

If you run the quickstart and something does not match this post, tell us: hello@littlebitlabs.com.
