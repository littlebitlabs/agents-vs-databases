---
title: "ClickHouse REST API and MCP server, governed for AI agents"
description: "Serve ClickHouse to AI agents over MCP and to apps over REST — with a token, never the database password. Lock a table and the call answers 403."
summary: "Serve ClickHouse to AI agents over MCP and to apps over REST — with a token, never the database password. Lock a table and the call answers 403."
date: 2026-11-23
draft: false
tags: ["clickhouse", "mcp", "database access", "rest", "audit"]
series: ["Database Quickstarts"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "ClickHouse REST API and MCP server, governed for AI agents"
  relative: true
---

Every post in this series so far put an agent framework in front of a Postgres database. This one changes the database instead. ClickHouse Cloud is where a lot of event and analytics data already lives, and it is exactly the kind of data people now want agents to read — and exactly the kind they should not hand an admin connection to.

The film below is a live screen recording of the whole flow in Minimal Studio: add the ClickHouse Cloud service, index its tables, assign one permission template, call a table over REST, lock a table and watch the same call come back `403`, then let an AI client in over MCP and read the audit log. Total running time: two minutes.

{{< video id="0kxG7J2vS-A" title="Minimal on ClickHouse Cloud: governed REST and MCP APIs, live" >}}

More films: [short cut](https://youtu.be/3TSXoeGtVhg) · [Studio walkthrough](https://youtu.be/KHl_9i9uJS8) · [under a minute](https://youtube.com/shorts/iHKNP7jZCXs).

## The takeaway: with and without Minimal

| | Without Minimal | With Minimal |
| --- | --- | --- |
| **An API on your events** | A service you write that wraps the ClickHouse client, plus auth | Index the tables; every table answers over REST and as MCP tools |
| **Keeping salaries private** | Your service code checks the caller before each query | Lock the table; the same call returns `403` |
| **An AI client** | A second integration, usually with the same credentials | The same tables as MCP tools, under the same template, same locks |
| **Who read what** | Whatever logging you added | Every call in the audit log, the refused ones too |

**What Minimal adds:** the rules live in the runtime between callers and ClickHouse, so one template governs your app's REST calls and your agent's MCP calls alike, and a lock takes effect on the very next call.

A note on sources: everything below comes from one recorded run and its production notes. The run used a small HR dataset — 8 tables, 19,511 attendance rows — on a real ClickHouse Cloud service. Real screens, synthetic data, one take, not a benchmark.

## What the run showed

- **REST, allowed:** the `attendance` table answered `200` with ten rows through the Auto API, in 57 ms.
- **REST, refused:** with read locked on `salary`, the same style of call came back `403 Forbidden`; unlocked again, `200` in 64 ms.
- **MCP, same rules:** Studio's MCP playground connected and listed **115 tools**. Reading `department` returned its rows; reading `salary` was refused with the same `403`, because only `department` had MCP read opened.
- **Lock beats template:** a fresh ClickHouse table starts locked, serving nothing but what you open, and a lock always wins over a permission template. MCP reads stayed closed until explicitly opened — the safe direction by default.
- **Audit:** every call landed in the activity log — who asked, for what, and the answer. (In the recorded take, the filtered view on screen showed the two MCP calls; the REST calls did not appear in that particular filter.)
- **Connection:** Minimal reaches ClickHouse Cloud over the native protocol, port 9440 with TLS, and Studio tests the connection before storing anything.

## Versions and recording details

- **Database:** a ClickHouse Cloud service holding `acme_hr` — a server-side copy of the Acme demo dataset. 8 tables; the largest, `attendance`, has 19,511 rows.
- **Minimal / Minimal Studio:** the recording's production notes do not pin the Core build; the Studio footer in related recordings from the same batch reads v0.191.0. To run Minimal yourself, see [the setup post](../minimal-setup-quick-start/).
- **Recording:** a live screen recording of Minimal Studio, with the ClickHouse host blurred or replaced throughout. Two beats (assigning the template, unlocking the table) are sped up 2.15–2.6×; the rest is real time. Recorded 2026-11-22.
- **End card claim:** "14 databases today, ClickHouse among them."

**On the managed service:** the cloud setup and its output are in [ClickHouse on ClickHouse Cloud](../cloud-clickhouse/).

## How it fits together

![Architecture: an app calls REST and an AI client calls MCP; both pass through Minimal's three checks — lock, role template, rows — before reaching ClickHouse Cloud over the native protocol; every call lands in the audit log.](architecture.svg)

Three things are worth saying out loud:

- **Nothing moves.** The data stays in ClickHouse Cloud. Minimal connects to it like any client, and serves governed endpoints in front of it.
- **One template, many tables.** The run assigns a single permission template, `acme_hr_read` — admin and users may read, through the API and through MCP — and all eight tables follow it. Locking `salary` is a per-table switch on top, not a code change.
- **The agent is not special.** The MCP tools are the same tables with the same checks. There is no "agent policy" to write, and no way for a prompt to widen access.

## The run, step by step

{{< carousel label="Minimal on ClickHouse Cloud, step by step" ratio="1920 / 1080" >}}
{{< slide src="shot-1-console.jpg" title="1. The data, before Minimal" alt="ClickHouse Cloud SQL console showing the acme_hr database with eight tables and an attendance row count query" >}}
ClickHouse Cloud's own SQL console: the `acme_hr` database, eight tables, 19,511 attendance rows. This is the starting point — data that already exists, in the service you already run. Frame from the film.
{{< /slide >}}
{{< slide src="shot-2-add-db.jpg" title="2. Add the database" alt="Minimal Studio's Add a database dialog with type ClickHouse, a blurred cloud host, port 9440 and the database name acme_hr" >}}
Minimal Studio's Add database form: type ClickHouse, the cloud host (blurred in the film), port 9440, the database name, and the password. Studio tries the connection before it stores anything. Frame from the film.
{{< /slide >}}
{{< slide src="shot-3-indexing.jpg" title="3. Indexed: eight tables" alt="Minimal Studio's Table Indexing screen listing the eight acme_hr tables after the database was added" >}}
Adding the database indexed all eight tables. A fresh table starts locked — the safe direction. Frame from the film.
{{< /slide >}}
{{< slide src="shot-4-template.jpg" title="4. One permission template" alt="Minimal Studio's Permission Templates screen with the acme_hr_read template letting admin and users read over API and MCP" >}}
The `acme_hr_read` template says who may do what — admin and users may read, through the API and through MCP — and is assigned to every table. A lock always wins over a template, so MCP reads stay closed for now. Frame from the film.
{{< /slide >}}
{{< slide src="shot-5-attendance-200.jpg" title="5. Every table is an API" alt="Minimal Studio showing a GET on the attendance table returning 200 with ten rows in 57 milliseconds" >}}
No route was written: ask for `attendance` and the Auto API answers `200`, ten rows, straight from ClickHouse Cloud, in 57 ms. Frame from the film.
{{< /slide >}}
{{< slide src="shot-6-salary-403.jpg" title="6. Lock salary, same call: 403" alt="Minimal Studio showing the same style of call on the salary table refused with 403 Forbidden after read was locked" >}}
Read access on `salary` is locked with one switch, and the same kind of call is refused: `403, Forbidden`. Unlock it and the call answers again — `200` in 64 ms. Frame from the film.
{{< /slide >}}
{{< slide src="shot-7-mcp-access.jpg" title="7. Open MCP on one table" alt="Minimal Studio's access panel for the department table showing MCP read being opened while other tables stay locked to MCP" >}}
To let an AI client in, MCP read is opened on `department` — and only that table. Per-table, per-channel: REST and MCP are separate doors. Frame from the film.
{{< /slide >}}
{{< slide src="shot-8-mcp-403.jpg" title="8. The agent meets the same rules" alt="Minimal Studio's MCP playground showing 115 tools, a successful department read and a salary read refused with 403" >}}
Studio's MCP playground connects to the MCP door: 115 tools. Reading `department` returns rows; `salary` is still closed to MCP, so the answer is the same `403`. Frame from the film.
{{< /slide >}}
{{< slide src="shot-9-audit.jpg" title="9. The audit log" alt="Minimal Studio's activity log listing the MCP calls with caller, operation and latency" >}}
Every call lands in the activity log: who asked, for what, and the answer, refusals included. In this filtered view the two MCP calls are shown. Frame from the film.
{{< /slide >}}
{{< /carousel >}}

## The moment that matters

The film's pivot is small and worth watching twice: an API call that just returned rows comes back `403` after one click, with a message naming the missing permission — and the moment the table is unlocked, the same call reads again. That is the difference between policy in code (redeploy to change) and policy in the runtime (the next call follows the new rule).

## The other three cuts

This story was staged in four lengths, all from the same run:

- **The live film** (2:03) — the screen recording this post follows.
- **A Studio cut** (2:08) — built from real captures with Studio's own words in cards beside each screen.
- **An animated cut** (2:10) — the same run redrawn from its transcripts, for channels where screen recordings read poorly.
- **A Shorts cut** (0:50) — just the lock, the 403, the unlock, and the audit log, in vertical pacing.

One number to be careful with: the Studio cut quotes 67 ms for the attendance call. That figure came from an earlier take; the live film's 57 ms and 64 ms are the honest ones for this run.

## What the film does not show, and the limits

- **One take, synthetic data.** The latency figures are single observations on a ClickHouse Cloud trial service, not a benchmark. No load was applied.
- **The audit view was filtered.** The log records REST calls too, but the filter used in the take showed only the MCP calls — the film does not demonstrate the REST entries.
- **`acme_hr` is a server-side copy** of the original demo database, made so the run could start clean.
- **Rows checks are not exercised.** The run demonstrates the lock and the role template; row-level bindings (which rows follow which caller) are not part of this film — see [the check order post](../what-an-agent-passes-through/) for where they sit.
- **Blur patches:** two moments in the Add-database beat blur Chrome's own autofill and save-password popups; the ClickHouse host is blurred or replaced throughout.
- **Unheard.** As with everything in this batch, the narration has not had a human listen; pronunciations are phonemizer-checked only.

## Next

Loader and smoke-test scripts for ClickHouse: [quickstart](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/clickhouse).

The same flow works across the other databases Minimal connects to (14 today, by the film's end card). For what an agent passes through on every one of those calls — the order of the checks — see [What an agent passes through before it touches your data](../what-an-agent-passes-through/). To run Minimal yourself: [three containers, five commands](../minimal-setup-quick-start/).
