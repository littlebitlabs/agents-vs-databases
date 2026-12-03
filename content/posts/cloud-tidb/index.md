---
title: "TiDB Cloud Serverless: connect AI agents the governed way"
description: "Serve TiDB Cloud Starter to AI agents over MCP and to apps over REST, with a token, never the database password. Cloud setup and the output from our run."
summary: "Serve TiDB Cloud Starter to AI agents over MCP and to apps over REST, with a token, never the database password. Cloud setup and the output from our run."
date: 2026-12-03
draft: false
tags: ["tidb", "mysql", "api", "mcp"]
series: ["Cloud Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "TiDB Cloud Serverless: connect AI agents the governed way"
  relative: true
---

This is the cloud side of our [TiDB quickstart](../minimal-on-tidb/): how we set up TiDB Cloud Starter, connected to it and ran Minimal against it. The scripts are in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/tidb).

*Disclosure: Littlebit Labs makes Minimal.*

![The cloud setup: scripts on a laptop load TiDB Cloud Starter; apps and AI agents reach it through Minimal with a token.](architecture.svg)

We ran this on a Starter instance (TiDB v8.5.3) in AWS Singapore. Offer details are as we read them in November 2026; check them before you start.

1. **Create** a Starter instance in the TiDB Cloud console. It is free up to 5 GiB of row storage, 5 GiB of columnar storage and 50 million request units a month.
2. **Collect** the connection details: host `gateway01.<region>.prod.aws.tidbcloud.com`, port `4000`, user `<prefix>.root` and your password. TLS is mandatory.
3. **Check** the connection with the stock `mysql` client, then load the data with `./load-acme.sh`.
4. **Add** the same host to Minimal: type TiDB, SSL mode `require`, database `acme`.
5. **Delete** the instance when you are done.

Worth knowing: on AWS public endpoints an idle connection is closed after 340 seconds.

![Minimal Studio's Add a database form for TiDB, with the cloud host hidden.](05-studio-new-project-tidb-core-can-open.jpg)

## What the cloud run printed

Long lines are shortened. Each block is one run, not a benchmark.

### Load the data

```text
$ ./load-acme.sh    # Acme HR dataset -> TiDB Cloud Starter (TLS)
00-schema.sql                   OK
01-insert-department.sql        OK
02-insert-employee.sql          OK
03-insert-salary.sql            OK
04-insert-hike.sql              OK
05-insert-holiday.sql           OK
06-insert-leave_request.sql     OK
07-insert-attendance.sql        OK
08-insert-audit_note.sql        OK
+---------------+-------+
| table         | rows  |
+---------------+-------+
| attendance    | 19511 |
| audit_note    |   400 |
| department    |    12 |
| employee      |   120 |
| hike          |   311 |
| holiday       |   144 |
| leave_request |  1515 |
| salary        |   431 |
+---------------+-------+
```

### Query it

```text
$ ./tidb.sh < queries/tiflash.sql          # ALTER TABLE acme.{attendance,employee,department} SET TIFLASH REPLICA 1
$ ./tidb.sh < queries/tiflash-status.sql   # TiDB Cloud Starter keeps 2 replicas
+------------+---------------+-----------+----------+
| TABLE_NAME | REPLICA_COUNT | AVAILABLE | PROGRESS |
+------------+---------------+-----------+----------+
| attendance |             2 |         1 |        1 |
| department |             2 |         1 |        1 |
| employee   |             2 |         1 |        1 |
+------------+---------------+-----------+----------+
$ ./tidb.sh < queries/hero.sql
SELECT /*+ READ_FROM_STORAGE(TIFLASH[a, e, d]) */ d.name, ROUND(AVG(a.hours), 2) AS avg_hours, COUNT(*) AS punches
FROM acme.attendance a
JOIN acme.employee e ON e.id = a.employee_id
JOIN acme.department d ON d.id = e.department_id
GROUP BY d.name ORDER BY avg_hours DESC, d.name;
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
$ ./tidb.sh < queries/hero-explain.sql     # where it ran: plan operator, task, table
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

### Call the governed API: 200

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ms/acme/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-10...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ms/acme/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,curre...
[{"amount":"121762.00","currency":"GBP","employee_id":1,"id":1},{"amount":"129920.05","currency":"GBP","employee_id":1,"id":2},{"amount":"139066.43","currenc...

HTTP 200
```

### Lock salary: 403

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ms/acme/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-10...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ms/acme/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,curre...
{"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}

HTTP 403
```

## Next

The [TiDB quickstart](../minimal-on-tidb/) covers the database itself, the full film and the Studio screens.
