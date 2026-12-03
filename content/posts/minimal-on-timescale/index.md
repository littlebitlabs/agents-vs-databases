---
title: "Instant governed REST + MCP APIs on TimescaleDB"
description: "Load a small HR dataset into TimescaleDB as plain Postgres SQL, turn one table into a hypertable, roll it up by month with a continuous aggregate, then serve the tables and the roll-up as REST and MCP APIs with per-table governance. Real commands, real output."
date: 2026-12-03
draft: false
tags: ["timescaledb", "postgres", "api", "mcp"]
series: ["Databases"]
author: "Littlebit Labs"
---

*Disclosure: Littlebit Labs makes Minimal. The quickstart in this post is Apache-2.0. Minimal itself is a commercial, closed-source product.*

TimescaleDB is Postgres with time built in. You keep your tables, your SQL and your `psql`. You name one column as the time column, and the table becomes a hypertable: many small tables, one per span of time, behind one name. This post tries that on a small dataset, on a free Tiger Cloud service (PostgreSQL 18.7, TimescaleDB 2.32.1). Then it puts a governed API over the same tables, on a laptop's Minimal Core: REST and MCP, with a token, a permission template, and a table lock you can flip to watch a `403` appear. The monthly roll-up becomes an endpoint too.

Everything below was run for this post. The output is pasted from the transcripts in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/timescale).

{{< video id="6p9yx_QTuXQ" title="Minimal on TimescaleDB: full walkthrough" >}}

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

It is small on purpose. It has one table that is a time series (`attendance`: one row per person per day) and one table you would not hand to everybody (`salary`). That is enough to show both halves of this post.

## Part 1: TimescaleDB

### Connect with plain psql

No special driver. This is `psql` over TLS, with the password in the `PGPASSWORD` environment variable so it never sits on a command line:

```bash
psql "host=<service>.<project>.tsdb.cloud.timescale.com port=<port> user=tsdbadmin dbname=tsdb sslmode=require" \
  -f queries/version.sql
```

```text
                  postgres                   | timescaledb
---------------------------------------------+-------------
 PostgreSQL 18.7 (Ubuntu 18.7-1.pgdg22.04+5) | 2.32.1
```

### Load the data

The Acme SQL is a plain Postgres file, and TimescaleDB is Postgres, so nothing is translated. The quickstart's loader feeds it to `psql`:

```bash
export TSDB_HOST=<service>.<project>.tsdb.cloud.timescale.com TSDB_PORT=<port>
export TSDB_USER=tsdbadmin TSDB_DB=tsdb TSDB_PASSWORD='...'
./load-acme.sh
```

```text
00-reset.sql                    OK
01-acme.sql                     OK
02-hypertable.sql               OK
03-continuous-aggregate.sql     OK
```

Four files, all `OK`, then the row count per table shown above. The loader is safe to re-run. The one change to the source file is mechanical: the original has one `INSERT` per row, and the quickstart joins them into batches so a remote load does not take 22,444 round trips.

If you would rather stay on your laptop, the same scripts work against the container in the quickstart's `compose.yaml` (`timescale/timescaledb:2.32.1-pg17`).

### One statement makes a hypertable

`attendance` arrives as an ordinary table. This turns it into a hypertable, partitioned by day of attendance:

```sql
ALTER TABLE attendance DROP CONSTRAINT attendance_pkey, ADD PRIMARY KEY (id, on_date);
SELECT create_hypertable('attendance', by_range('on_date', INTERVAL '1 month'), migrate_data => true);
```

The table keeps its name, its columns and its rows. Underneath, the 19,511 rows now sit in 9 chunks:

```text
    chunk_name    | range_start | range_end
------------------+-------------+------------
 _hyper_1_1_chunk | 2025-08-10  | 2025-09-09
 _hyper_1_2_chunk | 2025-09-09  | 2025-10-09
 _hyper_1_3_chunk | 2025-10-09  | 2025-11-08
 _hyper_1_4_chunk | 2025-11-08  | 2025-12-08
 _hyper_1_5_chunk | 2025-12-08  | 2026-01-07
 _hyper_1_6_chunk | 2026-01-07  | 2026-02-06
 _hyper_1_7_chunk | 2026-02-06  | 2026-03-08
 _hyper_1_8_chunk | 2026-03-08  | 2026-04-07
 _hyper_1_9_chunk | 2026-04-07  | 2026-05-07
```

### The two gotchas

**The primary key.** A hypertable's unique indexes must include the partition column. `attendance` had `PRIMARY KEY (id)`, so `create_hypertable` refuses it until the key is `(id, on_date)`. That is the `ALTER TABLE` line above.

**"1 month" is 30 days.** Look at the chunk boundaries. I asked for `INTERVAL '1 month'` and got 30-day chunks that start on the 10th, the 9th, the 8th. A chunk interval is a fixed length of time, not a calendar month. Nothing is wrong, but a query for one calendar month can read two chunks, as the plan below shows.

### time_bucket

Now the query. Punches and average hours per month, over all 19,511 attendance rows:

```sql
SELECT time_bucket('1 month', on_date) AS month,
       COUNT(*)                         AS punches,
       ROUND(AVG(hours), 2)             AS avg_hours
FROM attendance
GROUP BY 1 ORDER BY 1;
```

```text
   month    | punches | avg_hours
------------+---------+-----------
 2025-08-01 |     981 |      7.96
 2025-09-01 |    2398 |      8.00
 2025-10-01 |    2507 |      7.99
 2025-11-01 |    2180 |      7.98
 2025-12-01 |    2507 |      7.98
 2026-01-01 |    2398 |      7.97
 2026-02-01 |    2180 |      8.00
 2026-03-01 |    2398 |      7.98
 2026-04-01 |    1962 |      8.01
```

`time_bucket` does use calendar months here: every bucket starts on the 1st. And when a query names a time range, TimescaleDB reads only the chunks that can hold it. Counting March 2026:

```sql
EXPLAIN (COSTS OFF)
SELECT COUNT(*) FROM attendance WHERE on_date >= DATE '2026-03-01' AND on_date < DATE '2026-04-01';
```

```text

                                              QUERY PLAN
------------------------------------------------------------------------------------------------------
 Finalize Aggregate
   ->  Append
         ->  Partial Aggregate
               ->  Index Only Scan using _hyper_1_7_chunk_attendance_on_date_idx on _hyper_1_7_chunk
                     Index Cond: ((on_date >= '2026-03-01'::date) AND (on_date < '2026-04-01'::date))
         ->  Partial Aggregate
               ->  Index Only Scan using _hyper_1_8_chunk_attendance_on_date_idx on _hyper_1_8_chunk
                     Index Cond: ((on_date >= '2026-03-01'::date) AND (on_date < '2026-04-01'::date))
 Allocated Memory: allocated_by_plan=4129kB base_allocation=2060kB base_allocation_increase=2044kB
```

Two chunks of nine. The other seven are never opened.

### A continuous aggregate

The monthly roll-up is the kind of query a dashboard asks again and again. A continuous aggregate stores the answer and keeps it up to date:

```sql
CREATE MATERIALIZED VIEW attendance_monthly
WITH (timescaledb.continuous) AS
SELECT time_bucket('1 month', on_date) AS month,
       COUNT(*)                         AS punches,
       ROUND(AVG(hours), 2)             AS avg_hours,
       SUM(hours)                       AS total_hours
FROM attendance
GROUP BY 1;
```

```text
   month    | punches | avg_hours | total_hours
------------+---------+-----------+-------------
 2025-08-01 |     981 |      7.96 |     7811.49
 2025-09-01 |    2398 |      8.00 |    19182.55
 2025-10-01 |    2507 |      7.99 |    20020.25
 2025-11-01 |    2180 |      7.98 |    17386.19
 2025-12-01 |    2507 |      7.98 |    20009.98
 2026-01-01 |    2398 |      7.97 |    19120.27
 2026-02-01 |    2180 |      8.00 |    17432.07
 2026-03-01 |    2398 |      7.98 |    19125.27
 2026-04-01 |    1962 |      8.01 |    15717.91
```

It reads like a view. Keep its name in mind: `attendance_monthly` comes back in part 2.

## The cloud flow: Tiger Cloud

We ran this on a Tiger Cloud service (PostgreSQL 18.7, TimescaleDB 2.32.1). Tiger Data's docs listed free services in `us-east-1` in November 2026.

1. **Create** a service in the Tiger Cloud console.
2. **Save the config file.** The password is shown once, in that download.
3. **Note** the host `<service>.<project>.tsdb.cloud.timescale.com`, the port (it differs per service), user `tsdbadmin` and database `tsdb`.
4. **Connect** with `psql` and `sslmode=require`, then load the data with `./load-acme.sh`.
5. **Add** the same host and port to Minimal: type TimescaleDB, SSL mode `require`, database `tsdb`.
6. **Delete** the service when you are done.

## Part 2: the same tables as governed APIs

The data is in TimescaleDB and the people who need it are one step away. This is where Minimal comes in. Minimal is a governed data-access runtime: it connects to a database and serves REST and MCP APIs over its tables and views at runtime, with permission templates, table governance, scoped access tokens and an audit log. It supports 14 databases today, TimescaleDB among them.

### Add the database

In Minimal Studio, add the database to a project. **Type** is TimescaleDB (Studio notes "connects as postgres"), your service's host and port, user `tsdbadmin`, database `tsdb`, **SSL mode** `require`. Wait for the line "The Core can open this connection."

![Minimal Studio, Add a database: type TimescaleDB, port 34283, user tsdbadmin, database tsdb, SSL mode require, with the message "The Core can open this connection."](05-studio-add-database-timescaledb-core-can-open.jpg)
*The connection form. The green line means the Core reached the Tiger Cloud service.*

### Index the tables, and the roll-up

**Table Indexing**, step 2: type the names of the 8 tables and `attendance_monthly`, then **Index tables**. The continuous aggregate is indexed as a view. Each one starts locked, serving reads only.

![Minimal Studio, Table Indexing: eight tables and attendance_monthly, listed as a VIEW, each indexed.](06-studio-table-indexing-result.jpg)
*`attendance_monthly` is indexed as a `VIEW`.*

### Say who may read

A permission template names which roles may act, per channel. Create `acme_hr_read`: read for your role on Auto API (REST) and on MCP, everything else closed. Then, in **Table Governance**, assign it to the 9 objects.

![Minimal Studio, Table Governance: the tsdb tables and attendance_monthly, each following acme_hr_read.](10-studio-template-assigned.jpg)
*Every table follows `acme_hr_read`. The fresh-index locks still close MCP until you open it table by table.*

### Call it: 200, and the roll-up is an endpoint

In **Access Tokens**, mint a read-only token. Save it as one line in a file only you can read (`headers.txt`, `chmod 600`): `LB-Access-Token: <token>`. The quickstart's `smoke.sh` makes three calls:

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/tsdb/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-1007","created_at":"2021-01-04T00:00:00Z","head_email":"head.platform@acme.example","id":2,"name":"Platform"},{"cost_centre":"CC-1014","created_at":"2021-01-04T00:00:00Z","head_email":"head.data@acme.example","id":3,"name":"Data"}]

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/tsdb/attendance_monthly?pg=0&ps=3&oy=month.as"
[{"avg_hours":7.96,"month":"2025-08-01T00:00:00Z","punches":981,"total_hours":7811.49},{"avg_hours":8.00,"month":"2025-09-01T00:00:00Z","punches":2398,"total_hours":19182.55},{"avg_hours":7.99,"month":"2025-10-01T00:00:00Z","punches":2507,"total_hours":20020.25}]

HTTP 200
```

The second one is the point of this post. The continuous aggregate from part 1 is now a REST endpoint: the same 981, 2398 and 2507 punches, the same 7.96, 8.00 and 7.99 average hours, sorted and paged by the API. TimescaleDB keeps the roll-up; Minimal serves it. `salary` answers `200` in the same way at this point.

The path is `/minimal/api/rest/auto/v1/<org>/<project>/pg/<database>/<table>`. `pg` is the code for Postgres-protocol databases, TimescaleDB included.

![Minimal Studio, Auto API page: a GET on attendance_monthly returns 200 with nine months.](14-studio-auto-api-attendance-monthly-200.jpg)
*Studio's Auto API page runs the same call on `attendance_monthly`: `200`, nine months.*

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

A note first. Tiger Data has its own MCP server, Tiger MCP, for working with your services and SQL. This is not a replacement for it. Minimal's part is governance for application access: the roles, locks and audit log above apply to MCP calls as well as REST calls.

MCP access is closed until you open it. For this run, MCP read was opened on `department` only, and `salary` stayed read-locked. The caller is a token of type "MCP agent" owned by an `mcp:` user. The quickstart's `mcp.sh` makes the calls:

```text
$ tools/list
115 tools

$ tools/call auto_read_rows
  {"type":"pg","schema":"tsdb","table":"department","page_size":3,"page_number":0}
[{"cost_centre":"CC-1000", ... "id":1,"name":"Engineering"}, ... {"id":2,"name":"Platform"}, ... {"id":3,"name":"Data"}]

$ tools/call auto_read_rows
  {"type":"pg","schema":"tsdb","table":"salary","page_size":3,"page_number":0}
the API answered 403 Forbidden: {"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}
```

The same three rows as the REST call, and the same `403`. (The department rows are shortened here; the full output is in transcript 05.) The Core's operator must switch MCP on for the space first, or the MCP door answers `403` to everything.

### The audit log

Every call is in the activity log with its caller. Filtered to the TimescaleDB path (`/pg/tsdb/`):

```text
METHOD  STATUS  PATH                                                             USER      LATENCY   TIME
GET     403     /minimal/api/rest/auto/v1/acme/hrd/pg/tsdb/salary                mcp:demo  99us      21:09:59
GET     200     /minimal/api/rest/auto/v1/acme/hrd/pg/tsdb/attendance_monthly    admin     502ms     21:09:59
GET     200     /minimal/api/rest/auto/v1/acme/hrd/pg/tsdb/department            admin     755.1ms   21:09:59
GET     200     /minimal/api/rest/auto/v1/acme/hrd/pg/tsdb/department            mcp:demo  251.7ms   21:09:59
GET     403     /minimal/api/rest/auto/v1/acme/hrd/pg/tsdb/salary                admin     87us      21:09:59
```

`admin` owns the REST token; `mcp:demo` is the MCP agent. Both got `200` where they were allowed and `403` on `salary`. Look at the latency column: a refusal takes microseconds, because it is decided before the database is asked. The reads take hundreds of milliseconds because the Core ran on a laptop and the service sits in AWS `us-east-1`. That is one run, not a benchmark.

![Minimal Studio, Activity Log filtered to /pg/tsdb/: calls from admin and mcp:demo, 200 on department and attendance_monthly, 403 on salary.](16-studio-activity-log-both-users.jpg)
*The activity log: both callers, both outcomes.*

### Change the schema, keep the endpoint

Add a column to `holiday` in TimescaleDB and call the same endpoint: the column is there, with no re-index and no restart.

## Four things to build with it

1. **A monthly attendance feed.** `attendance_monthly` is already an endpoint. Add a refresh policy in TimescaleDB (`add_continuous_aggregate_policy`) and a dashboard reads fresh roll-ups without touching the raw table.
2. **A read-only HR data service.** Keep the template as it is. Internal tools read `department`, `employee` and `attendance`, and `salary` stays locked until someone with a reason asks.
3. **A governed MCP source for an assistant.** Open MCP read table by table, as done here for `department`. A refused call is a normal, logged outcome.
4. **One token per consumer.** Mint a separate token for each tool or team, so the audit log tells you who asked for what.

## Try it

More films: [short cut](https://youtu.be/e8rpcQjnRZI) · [Studio walkthrough](https://youtu.be/sJJen-ONDnM) · [under a minute](https://youtube.com/shorts/NHBF8jGXUDU).

The quickstart (loader, queries, smoke scripts and every transcript quoted above) is in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/timescale). To run Minimal on your own machine, start at https://github.com/littlebitlabs/minimal-pitstop?utm_source=timescale&utm_medium=blog&utm_campaign=tier3. More about Minimal: https://littlebitlabs.com/?utm_source=timescale&utm_medium=blog&utm_campaign=tier3.

If you run the quickstart and something does not match this post, tell us: hello@littlebitlabs.com.
