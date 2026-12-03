---
title: "RisingWave Cloud: stream data to AI agents over governed APIs"
description: "Serve RisingWave Cloud to AI agents over MCP and to apps over REST, with a token, never the database password. Cloud setup and the output from our run."
summary: "Serve RisingWave Cloud to AI agents over MCP and to apps over REST, with a token, never the database password. Cloud setup and the output from our run."
date: 2026-12-03
draft: false
tags: ["risingwave", "postgres", "api", "mcp"]
series: ["Cloud Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "RisingWave Cloud: stream data to AI agents over governed APIs"
  relative: true
---

This is the cloud side of our [RisingWave quickstart](../minimal-on-risingwave/): how we set up RisingWave Cloud, connected to it and ran Minimal against it. The scripts are in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/risingwave).

*Disclosure: Littlebit Labs makes Minimal.*

![The cloud setup: scripts on a laptop load RisingWave Cloud; apps and AI agents reach it through Minimal with a token.](architecture.svg)

We ran this on a trial cluster (RisingWave v3.1.1) in AWS Singapore. There is no free tier: as of November 2026 it was a 7-day trial, then pay as you go.

1. **Create** a Basic cluster in the RisingWave Cloud console.
2. **Create a database user.** The default user signs in with a token that lasts 2 hours; a user you create has a permanent password.
3. **Copy** the host, port `4566` and user from the project's Connect dialog. TLS is on by default.
4. **Check** the connection with `psql`, then load the data with `./load-acme.sh`.
5. **Add** the same host to Minimal: type RisingWave, SSL mode `require`, database `acme`.
6. **Delete** the project before day 7 if you do not want to pay.

![Minimal Studio's Add a database form for RisingWave, with the cloud host hidden.](05-studio-add-database-risingwave-core-can-open.jpg)

## What the cloud run printed

Long lines are shortened. Each block is one run, not a benchmark.

### Load the data

```text
$ ./load-acme.sh    # Acme HR dataset -> RisingWave Cloud (TLS)
00-schema.sql                   OK
01-insert-department.sql        OK
02-insert-employee.sql          OK
03-insert-salary.sql            OK
04-insert-hike.sql              OK
05-insert-holiday.sql           OK
06-insert-leave_request.sql     OK
07-insert-attendance.sql        OK
08-insert-audit_note.sql        OK
     table     | rows  
---------------+-------
 attendance    | 19511
 audit_note    |   400
 department    |    12
 employee      |   120
 hike          |   311
 holiday       |   144
 leave_request |  1515
 salary        |   431
(8 rows)
```

### Query it

```text
$ ./rw.sh < queries/hero-mv.sql
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_hours_by_department AS
SELECT d.name, ROUND(AVG(a.hours), 2) AS avg_hours, COUNT(*) AS punches
FROM attendance a
JOIN employee e ON e.id = a.employee_id
JOIN department d ON d.id = e.department_id
GROUP BY d.name;
$ ./rw.sh < queries/hero.sql
SELECT * FROM mv_hours_by_department ORDER BY avg_hours DESC, name;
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
(11 rows)

$ ./rw.sh < queries/hero-fresh.sql      # one INSERT, FLUSH, read again; then DELETE to put the table back
   name   | avg_hours | punches 
----------+-----------+---------
 Platform |      7.98 |     716
(1 row)

   name   | avg_hours | punches 
----------+-----------+---------
 Platform |      7.99 |     717
(1 row)

   name   | avg_hours | punches 
----------+-----------+---------
 Platform |      7.98 |     716
(1 row)

$ ./rw.sh < queries/hero-explain.sql    # the plan is a streaming job
                                                                                               QUERY PLAN                                                    ...
-------------------------------------------------------------------------------------------------------------------------------------------------------------...
 StreamMaterialize { columns: [name, avg_hours, punches], stream_key: [name], pk_columns: [name], pk_conflict: NoCheck }
 └─StreamProject { exprs: [department.name, RoundDigit(Case((count(attendance.hours) = 0:Int32), null:Decimal, (sum(attendance.hours) / count(attendance.hour...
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
(13 rows)
```

### Call the governed API: 200

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-10...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme/mv_hours_by_department?pg=0&ps=3&oy=name.as"
[{"avg_hours":7.98,"name":"Data","punches":1969},{"avg_hours":7.98,"name":"Design","punches":1969},{"avg_hours":7.98,"name":"Engineering","punches":895}]

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,curre...
[{"amount":121762.00,"currency":"GBP","employee_id":1,"id":1},{"amount":129920.05,"currency":"GBP","employee_id":1,"id":2},{"amount":139066.43,"currency":"GB...

HTTP 200
```

### Lock salary: 403

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-10...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme/mv_hours_by_department?pg=0&ps=3&oy=name.as"
[{"avg_hours":7.98,"name":"Data","punches":1969},{"avg_hours":7.98,"name":"Design","punches":1969},{"avg_hours":7.98,"name":"Engineering","punches":895}]

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,curre...
{"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}

HTTP 403
```

## Next

The [RisingWave quickstart](../minimal-on-risingwave/) covers the database itself, the full film and the Studio screens.
