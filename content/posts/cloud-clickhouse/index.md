---
title: "Minimal + ClickHouse Cloud: cloud setup to governed API"
description: "Connect Minimal to ClickHouse Cloud and serve it as governed REST and MCP APIs. Callers hold a token, never the database password. With output from our run."
summary: "Connect Minimal to ClickHouse Cloud and serve it as governed REST and MCP APIs. Callers hold a token, never the database password. With output from our run."
date: 2026-12-03
draft: false
tags: ["clickhouse", "mcp", "database access", "rest", "audit"]
series: ["Cloud Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Minimal + ClickHouse Cloud: cloud setup to governed API"
  relative: true
---

This is the cloud side of our [ClickHouse quickstart](../minimal-on-clickhouse-cloud/): how we set up ClickHouse Cloud, connected to it and ran Minimal against it. The scripts are in the [quickstart folder](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/clickhouse).

*Disclosure: Littlebit Labs makes Minimal.*

![The cloud setup: scripts on a laptop load ClickHouse Cloud; apps and AI agents reach it through Minimal with a token.](architecture.svg)

1. **Create** a ClickHouse Cloud service (we used a trial service).
2. **Load** the data over HTTPS, port `8443`, with the quickstart's `load-acme.sh`.
3. **Add** the service to Minimal over the native protocol: port `9440` with TLS.
4. **Delete** the service when you are done.

![Minimal Studio's Add a database form for ClickHouse, with the cloud host hidden.](shot-2-add-db.jpg)

## What the cloud run printed

Long lines are shortened. Each block is one run, not a benchmark.

### Load the data

```text
$ ./load-acme.sh    # Acme HR dataset -> ClickHouse Cloud
... 17 statements, all OK
$ SELECT table, sum(rows) FROM system.parts WHERE database='acme' AND active GROUP BY table
   ┌─table─────────┬──rows─┐
1. │ attendance    │ 19511 │
2. │ audit_note    │   400 │
3. │ department    │    12 │
4. │ employee      │   120 │
5. │ hike          │   311 │
6. │ holiday       │   144 │
7. │ leave_request │  1515 │
8. │ salary        │   431 │
   └───────────────┴───────┘
```

### Query it

```text
$ SELECT d.name, round(avg(a.hours),2) AS avg_hours, count() AS punches FROM acme.attendance a JOIN acme.employee e ON e.id=a.employee_id JOIN acme.departmen...
    ┌─name────────┬─avg_hours─┬─punches─┐
 1. │ Finance     │      8.01 │    1253 │
 2. │ Support     │         8 │    2506 │
 3. │ Legal       │         8 │    2506 │
 4. │ Field Sales │      7.99 │    1611 │
 5. │ People      │      7.98 │    2506 │
 6. │ Design      │      7.98 │    1969 │
 7. │ Data        │      7.98 │    1969 │
 8. │ Platform    │      7.98 │     716 │
 9. │ Engineering │      7.98 │     895 │
10. │ Product     │      7.97 │    1253 │
11. │ Security    │      7.97 │    2327 │
    └─────────────┴───────────┴─────────┘
```

### Call the governed API: 200

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ch/acme/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-10...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ch/acme/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,curre...
[{"amount":"121762","currency":"GBP","employee_id":1,"id":1},{"amount":"129920.05","currency":"GBP","employee_id":1,"id":2},{"amount":"139066.43","currency":...

HTTP 200
```

### Lock salary: 403

```text
$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ch/acme/department?pg=0&ps=3&oy=id.as"
[{"cost_centre":"CC-1000","created_at":"2021-01-04T00:00:00Z","head_email":"head.engineering@acme.example","id":1,"name":"Engineering"},{"cost_centre":"CC-10...

HTTP 200

$ curl -H "LB-Access-Token: $TOKEN" "http://localhost:3045/minimal/api/rest/auto/v1/acme/hrd/ch/acme/salary?pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,curre...
{"code":403,"status":"Forbidden","message":"insufficient permissions for this operation on this table, got [admin]"}

HTTP 403
```

## Next

The [ClickHouse quickstart](../minimal-on-clickhouse-cloud/) covers the database itself, the full film and the Studio screens.
