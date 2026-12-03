---
title: "Minimal + CockroachDB Cloud: cloud setup to governed API"
description: "Connect Minimal to CockroachDB Cloud and serve it as governed REST and MCP APIs. Callers hold a token, never the database password. With output from our run."
summary: "Connect Minimal to CockroachDB Cloud and serve it as governed REST and MCP APIs. Callers hold a token, never the database password. With output from our run."
date: 2026-12-03
draft: false
tags: ["cockroachdb", "postgres", "api", "mcp"]
series: ["Cloud Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Minimal + CockroachDB Cloud: cloud setup to governed API"
  relative: true
---

This is the cloud side of our [CockroachDB quickstart](../minimal-on-cockroachdb/): how we set up CockroachDB Cloud, connected to it and ran Minimal against it. The scripts are in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/cockroachdb).

*Disclosure: Littlebit Labs makes Minimal.*

![The cloud setup: scripts on a laptop load CockroachDB Cloud; apps and AI agents reach it through Minimal with a token.](architecture.svg)

We ran this on a Standard cluster (v26.2.11) in AWS Mumbai, three replicas in three zones. New organisations got a 30-day trial with $400 of credit in November 2026.

1. **Create** a Standard cluster in the Cloud Console.
2. **Create a SQL user** on the SQL Users page.
3. **Allow your address** in the cluster's network settings.
4. **Connect** with `psql` on port `26257` using `sslmode=verify-full sslrootcert=system` (libpq 16 or newer).
5. **Load** the data with `./load-acme.sh`. It took 58 seconds from India to Mumbai.
6. **Add** the same host to Minimal: type CockroachDB, SSL mode `verify-full`, database `acme_crdb`.
7. **Delete** the cluster when you are done: turn off deletion protection first. This cannot be undone.

You cannot split ranges or stop a node on Cloud, so use the local three-node cluster for that.

![Minimal Studio's Add a database form for CockroachDB, with the cloud host hidden.](05-studio-add-database-cockroachdb-core-can-open.jpg)

## What the cloud run printed

Long lines are shortened. Each block is one run, not a benchmark.

### Load the data

```text
$ ./load-acme.sh    # Acme HR dataset -> CockroachDB Cloud (Standard, AWS ap-south-1, TLS verify-full)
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
$ ./crdb.sh < queries/hero.sql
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


$ ./crdb.sh < queries/replicas.sql      # the range holding attendance: one lease, three replicas, three zones
 lease_holder |   lease_zone    |   replicas   |                   replica_zones                   
--------------+-----------------+--------------+---------------------------------------------------
          117 | aws-ap-south-1a | {68,117,124} | {aws-ap-south-1b,aws-ap-south-1a,aws-ap-south-1c}
(1 row)


$ ./crdb.sh < queries/hero-explain.sql  # the same query with EXPLAIN ANALYZE (first lines)
                             info                              
---------------------------------------------------------------
 planning time: 1ms
 execution time: 33ms
 distribution: local
 plan type: generic, re-optimized
 rows decoded from KV: 19,643 (1017 KiB, 3 gRPC calls)
 regions: aws-ap-south-1
```

### Call the governed API: 200

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme_crdb/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-10...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme_crdb/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,...
[{"amount":121762.00,"currency":"GBP","employee_id":1,"id":1},{"amount":129920.05,"currency":"GBP","employee_id":1,"id":2},{"amount":139066.43,"currency":"GB...

HTTP 200
```

### Lock salary: 403

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme_crdb/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-10...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/acme_crdb/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,...
{"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}

HTTP 403
```

## Next

The [CockroachDB quickstart](../minimal-on-cockroachdb/) covers the database itself, the full film and the Studio screens.
