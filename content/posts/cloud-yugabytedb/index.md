---
title: "Minimal + YugabyteDB Aeon: cloud setup to governed API"
description: "Connect Minimal to YugabyteDB Aeon and serve it as governed REST and MCP APIs. Callers hold a token, never the database password. With output from our run."
summary: "Connect Minimal to YugabyteDB Aeon and serve it as governed REST and MCP APIs. Callers hold a token, never the database password. With output from our run."
date: 2026-12-03
draft: false
tags: ["yugabytedb", "postgres", "api", "mcp"]
series: ["Cloud Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Minimal + YugabyteDB Aeon: cloud setup to governed API"
  relative: true
---

This is the cloud side of our [YugabyteDB quickstart](../minimal-on-yugabytedb/): how we set up YugabyteDB Aeon, connected to it and ran Minimal against it. The scripts are in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/yugabytedb).

*Disclosure: Littlebit Labs makes Minimal.*

![The cloud setup: scripts on a laptop load YugabyteDB Aeon; apps and AI agents reach it through Minimal with a token.](architecture.svg)

We ran this on a free Sandbox (one node, AWS us-east-1, `2026.1.3.1`). The console offered it with no card, one per organisation, in November 2026.

1. **Create** a Sandbox cluster in the Aeon console and keep the `admin` password it gives you.
2. **Allow your address.** Assign an IP allow list to the cluster; nothing connects without one.
3. **Connect** with `psql` to `us-east-1.<cluster-id>.aws.yugabyte.cloud`, port `5433`, `sslmode=require`.
4. **Load** the data with `./load-acme.sh`. It took 51 seconds from our laptop.
5. **Add** the same host to Minimal: type YugabyteDB, SSL mode `require`.
6. **Delete** the cluster when you are done.

A Sandbox is a single node, so use the local three-node cluster to see a node stop.

![Minimal Studio's Add a database form for YugabyteDB, with the cloud host hidden.](05-studio-add-database-yugabytedb-core-can-open.jpg)

## What the cloud run printed

Long lines are shortened. Each block is one run, not a benchmark.

### Load the data

```text
$ ./load-acme.sh    # Acme HR dataset -> YugabyteDB Aeon Sandbox (TLS), database acme_yb
create database acme_yb         OK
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

$ ./ysql.sh < queries/layout.sql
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
(8 rows)
```

### Query it

```text
$ ./ysql.sh < queries/hero.sql
SELECT d.name, ROUND(AVG(a.hours), 2) AS avg_hours, COUNT(*) AS punches
FROM attendance a
JOIN employee e ON e.id = a.employee_id
JOIN department d ON d.id = e.department_id
GROUP BY d.name ORDER BY avg_hours DESC, d.name;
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

$ ./ysql.sh < queries/hero-explain.sql     # the same query with EXPLAIN (ANALYZE, DIST): reads sent to the storage layer
                                                 QUERY PLAN                                                 
------------------------------------------------------------------------------------------------------------
 Sort (actual rows=11 loops=1)
   Sort Key: (round(avg(a.hours), 2)) DESC, d.name
   Sort Method: quicksort  Memory: 25kB
   ->  HashAggregate (actual rows=11 loops=1)
         Group Key: d.name
         Batches: 1  Memory Usage: 40kB
         ->  Hash Join (actual rows=19511 loops=1)
               Hash Cond: (a.employee_id = e.id)
               ->  Seq Scan on attendance a (actual rows=19511 loops=1)
                     Storage Table Read Requests: 14
                     Storage Table Read Ops: 21
                     Storage Table Rows Scanned: 19511
               ->  Hash (actual rows=120 loops=1)
                     Buckets: 1024  Batches: 1  Memory Usage: 14kB
                     ->  Merge Join (actual rows=120 loops=1)
                           Merge Cond: (e.department_id = d.id)
                           ->  Sort (actual rows=120 loops=1)
                                 Sort Key: e.department_id
                                 Sort Method: quicksort  Memory: 30kB
                                 ->  Index Scan using employee_pkey on employee e (actual rows=120 loops=1)
                                       Storage Table Read Requests: 1
                                       Storage Table Read Ops: 1
                                       Storage Table Rows Scanned: 120
                           ->  Index Scan using department_pkey on department d (actual rows=11 loops=1)
                                 Storage Table Read Requests: 1
                                 Storage Table Read Ops: 1
                                 Storage Table Rows Scanned: 12
(27 rows)

$ ./ysql.sh < queries/tablets.sql          # attendance: 3 tablets, one replica each, all on the single Sandbox node
 hash_from | hash_to |     leader      | replicas | rows 
-----------+---------+-----------------+----------+------
         0 |   21845 | <node-ip>  :5433 |        1 | 6636
     21845 |   43690 | <node-ip>  :5433 |        1 | 6466
     43690 |   65536 | <node-ip>  :5433 |        1 | 6409
(3 rows)
```

### Call the governed API: 200

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme_yb/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-10...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme_yb/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,cu...
[{"amount":121762.00,"currency":"GBP","employee_id":1,"id":1},{"amount":129920.05,"currency":"GBP","employee_id":1,"id":2},{"amount":139066.43,"currency":"GB...

HTTP 200
```

### Lock salary: 403

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme_yb/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-10...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme_yb/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,cu...
{"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}

HTTP 403
```

## Next

The [YugabyteDB quickstart](../minimal-on-yugabytedb/) covers the database itself, the full film and the Studio screens.
