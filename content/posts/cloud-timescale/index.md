---
title: "Tiger Cloud (TimescaleDB): governed API access for AI agents"
description: "Serve Tiger Cloud to AI agents over MCP and to apps over REST, with a token, never the database password. Cloud setup and the output from our run."
summary: "Serve Tiger Cloud to AI agents over MCP and to apps over REST, with a token, never the database password. Cloud setup and the output from our run."
date: 2026-12-03
draft: false
tags: ["timescaledb", "postgres", "api", "mcp"]
series: ["Cloud Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Tiger Cloud (TimescaleDB): governed API access for AI agents"
  relative: true
---

This is the cloud side of our [TimescaleDB quickstart](../minimal-on-timescale/): how we set up Tiger Cloud, connected to it and ran Minimal against it. The scripts are in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/timescale).

*Disclosure: Littlebit Labs makes Minimal.*

![The cloud setup: scripts on a laptop load Tiger Cloud; apps and AI agents reach it through Minimal with a token.](architecture.svg)

We ran this on a Tiger Cloud service (PostgreSQL 18.7, TimescaleDB 2.32.1). Tiger Data's docs listed free services in `us-east-1` in November 2026.

1. **Create** a service in the Tiger Cloud console.
2. **Save the config file.** The password is shown once, in that download.
3. **Note** the host `<service>.<project>.tsdb.cloud.timescale.com`, the port (it differs per service), user `tsdbadmin` and database `tsdb`.
4. **Connect** with `psql` and `sslmode=require`, then load the data with `./load-acme.sh`.
5. **Add** the same host and port to Minimal: type TimescaleDB, SSL mode `require`, database `tsdb`.
6. **Delete** the service when you are done.

![Minimal Studio's Add a database form for TimescaleDB, with the cloud host hidden.](05-studio-add-database-timescaledb-core-can-open.jpg)

## What the cloud run printed

Long lines are shortened. Each block is one run, not a benchmark.

### Load the data

```text
$ ./load-acme.sh    # Acme HR dataset -> Tiger Cloud service (TLS)
00-reset.sql                    OK
01-acme.sql                     OK
02-hypertable.sql               OK
03-continuous-aggregate.sql     OK
                  postgres                   | timescaledb 
---------------------------------------------+-------------
 PostgreSQL 18.7 (Ubuntu 18.7-1.pgdg22.04+5) | 2.32.1
(1 row)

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
$ ./tsdb.sh < queries/chunks.sql
SELECT chunk_name, range_start::date AS range_start, range_end::date AS range_end
FROM timescaledb_information.chunks
WHERE hypertable_name = 'attendance'
ORDER BY range_start;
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
(9 rows)

$ ./tsdb.sh < queries/hero.sql
SELECT time_bucket('1 month', on_date) AS month,
       COUNT(*)                         AS punches,
       ROUND(AVG(hours), 2)             AS avg_hours
FROM attendance
GROUP BY 1 ORDER BY 1;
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
(9 rows)

$ ./tsdb.sh < queries/hero-explain.sql
EXPLAIN (COSTS OFF)
SELECT COUNT(*) FROM attendance WHERE on_date >= DATE '2026-03-01' AND on_date < DATE '2026-04-01';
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
(9 rows)

$ ./tsdb.sh < queries/cagg.sql
SELECT month, punches, avg_hours, total_hours FROM attendance_monthly ORDER BY month;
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
(9 rows)
```

### Call the governed API: 200

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/tsdb/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-10...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/tsdb/attendance_monthly?pg=0&ps=3&oy=month.as"
[{"avg_hours":7.96,"month":"2025-08-01T00:00:00Z","punches":981,"total_hours":7811.49},{"avg_hours":8.00,"month":"2025-09-01T00:00:00Z","punches":2398,"total...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/tsdb/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,curre...
[{"amount":121762.00,"currency":"GBP","employee_id":1,"id":1},{"amount":129920.05,"currency":"GBP","employee_id":1,"id":2},{"amount":139066.43,"currency":"GB...

HTTP 200
```

### Lock salary: 403

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/tsdb/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-10...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/tsdb/attendance_monthly?pg=0&ps=3&oy=month.as"
[{"avg_hours":7.96,"month":"2025-08-01T00:00:00Z","punches":981,"total_hours":7811.49},{"avg_hours":8.00,"month":"2025-09-01T00:00:00Z","punches":2398,"total...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/pg/tsdb/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,curre...
{"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}

HTTP 403
```

## Next

The [TimescaleDB quickstart](../minimal-on-timescale/) covers the database itself, the full film and the Studio screens.
