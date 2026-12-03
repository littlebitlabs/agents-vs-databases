---
title: "StarRocks on PhoenixAI Cloud (ex-CelerData): governed APIs for AI agents"
description: "Serve PhoenixAI Cloud to AI agents over MCP and to apps over REST, with a token, never the database password. Cloud setup and the output from our run."
summary: "Serve PhoenixAI Cloud to AI agents over MCP and to apps over REST, with a token, never the database password. Cloud setup and the output from our run."
date: 2026-12-03
draft: false
tags: ["starrocks", "olap", "api", "mcp"]
series: ["Cloud Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "StarRocks on PhoenixAI Cloud (ex-CelerData): governed APIs for AI agents"
  relative: true
---

This is the cloud side of our [StarRocks quickstart](../minimal-on-starrocks/): how we set up PhoenixAI Cloud, connected to it and ran Minimal against it. The scripts are in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/starrocks).

*Disclosure: Littlebit Labs makes Minimal.*

![The cloud setup: scripts on a laptop load PhoenixAI Cloud; apps and AI agents reach it through Minimal with a token.](architecture.svg)

PhoenixAI Cloud (formerly CelerData) runs StarRocks inside your own cloud account. We used AWS Mumbai and engine `4.1.8-ee`. The trial was 30 days with no card in November 2026, but AWS still bills you for the machines.

1. **Create** a cluster in the console: AWS, a region, "Try free cluster size", then quick deployment by CloudFormation.
2. **Run the stack** in your AWS account and set the `admin` password when it asks.
3. **Connect** with the `mysql` client on port `9030`. Our endpoint was a public IP, so we used TLS mode `require`.
4. **Load** the data with `./load-acme.sh`.
5. **Add** the same endpoint to Minimal: type StarRocks, SSL mode `require`, database `acme_sr`.
6. **Clean up both sides:** release the cluster, then delete the CloudFormation stack. Until then AWS keeps billing.

![Minimal Studio's Add a database form for StarRocks, with the cloud host hidden.](05-studio-add-database-starrocks-core-can-open.jpg)

## What the cloud run printed

Long lines are shortened. Each block is one run, not a benchmark.

### Load the data

```text
$ ./load-acme.sh    # Acme HR dataset -> StarRocks 4.1.8-ee on PhoenixAI Cloud (TLS)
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
$ ./sr.sh < queries/mv-status.sql     # created by sql/09-attendance-monthly.sql: REFRESH ASYNC
+--------------------+--------------+-----------+
| TABLE_NAME         | REFRESH_TYPE | IS_ACTIVE |
+--------------------+--------------+-----------+
| attendance_monthly | ASYNC        | true      |
+--------------------+--------------+-----------+
+---------+-------------+--------+
| mv_rows | departments | months |
+---------+-------------+--------+
|      99 |          11 |      9 |
+---------+-------------+--------+
$ ./sr.sh < queries/hero.sql          # hours per department per month, written against attendance/employee/department
SELECT d.name AS department, date_trunc('month', a.on_date) AS month,
       COUNT(*) AS punches, SUM(a.hours) AS hours
FROM attendance a
JOIN employee e ON e.id = a.employee_id
JOIN department d ON d.id = e.department_id
WHERE a.on_date >= '2026-01-01'
GROUP BY d.name, date_trunc('month', a.on_date)
ORDER BY month, department
LIMIT 12;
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
$ ./sr.sh < queries/hero-explain.sql | grep -E 'TABLE:|PREDICATES|rollup|MaterializedView'    # what the plan scans
|      TABLE: attendance_monthly                                                  |
|      PREDICATES: 26: month >= '2026-01-01'                                      |
|      rollup: attendance_monthly                                                 |
|      MaterializedView: true                                                     |
```

### Call the governed API: 200

```text
$ ./smoke.sh open    # read-only token (type User, role admin) in headers.txt; acme_hr_read on all 9 objects
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ms/acme_sr/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-10...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ms/acme_sr/attendance_monthly?pg=0&ps=3&oy=month.as,department_i...
[{"department":"Engineering","department_id":1,"hours":"345.50","month":"2025-08-01T00:00:00Z","punches":45},{"department":"Platform","department_id":2,"hour...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ms/acme_sr/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,cu...
[{"amount":"121762.00","currency":"GBP","employee_id":1,"id":1},{"amount":"129920.05","currency":"GBP","employee_id":1,"id":2},{"amount":"139066.43","currenc...

HTTP 200
```

### Lock salary: 403

```text
$ ./smoke.sh locked    # same token; Table Governance: table-wide read lock on acme_sr.salary
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ms/acme_sr/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-10...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ms/acme_sr/attendance_monthly?pg=0&ps=3&oy=month.as,department_i...
[{"department":"Engineering","department_id":1,"hours":"345.50","month":"2025-08-01T00:00:00Z","punches":45},{"department":"Platform","department_id":2,"hour...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ms/acme_sr/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,cu...
{"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}

HTTP 403
```

## Next

The [StarRocks quickstart](../minimal-on-starrocks/) covers the database itself, the full film and the Studio screens.
