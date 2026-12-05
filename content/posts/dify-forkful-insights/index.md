---
title: "Let a Dify agent analyse your data without seeing emails"
description: "Build a Dify analytics chatflow on ClickHouse through Minimal: the agent gets aggregate numbers, while raw reads, emails and deletes are refused."
date: 2026-11-23
draft: false
tags: ["dify", "clickhouse", "mcp", "analytics", "database access"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Dify, Minimal and ClickHouse boxes joined by arrows, under the post title"
  relative: true
---

Product analytics is a good job for an AI agent. "Why is revenue sliding?" needs several queries, a comparison and a recommendation. It is also a risky job: the table behind those questions usually holds customer emails and IP addresses.

This walkthrough builds **Forkful Insights**, a [Dify](https://dify.ai) chatflow that answers analytics questions about a food-delivery app. The data sits in ClickHouse Cloud, behind [Minimal](https://littlebitlabs.com). The agent can run seven ready-made, read-only queries. It cannot read raw rows, and it cannot change or delete anything.

- The model answers. Minimal decides what the model can touch.
- The data is synthetic: 1,000,000 events, with a problem planted in it for the agent to find.
- Dify setup and its gotchas are in [the first Dify post](../dify-governed-database-access/). This one starts after that.

{{< video id="Ru__whPK1nE" title="Demo film: ask your product data why revenue is sliding" >}}

## The takeaway: with and without Minimal

> **Run again 5 December 2026** on Minimal 0.69.2: all five test questions behaved, and the email read and the delete were refused with a 403. The refusals now say "this table is locked for read for agents" and "locked for delete for every caller". The film and screenshots are from the older build, show the older message and were not re-recorded.

| | Without Minimal | With Minimal |
| --- | --- | --- |
| **The raw table (emails, IPs)** | The agent can read it, if the credential allows | Raw reads are locked: the agent gets a 403 |
| **How questions get answered** | The model writes SQL against raw rows | The agent calls seven read-only queries that people wrote and Minimal runs |
| **Insert or delete** | Possible, if the credential allows | Refused with a 403 on this table |
| **Who decides what the model can touch** | The prompt | Minimal |

**What Minimal adds:** it does not make the model smarter. It makes the permissions real: they are enforced by the runtime, on every call, the same way whichever agent framework you use.


## How it fits together

![Architecture: a Dify chatflow inside Docker calls Minimal on the host through the SSRF proxy at host.docker.internal port 3046. Minimal checks the token, blocks raw table reads, and serves seven read-only Custom APIs that query ClickHouse Cloud.](architecture.svg)

- **Dify** runs in Docker and holds one Agent node. It reaches Minimal the same way as in the first post: through `host.docker.internal`, with the SSRF proxy allowlisted.
- **Minimal** locks the raw table and serves **Custom APIs**. A Custom API is one named endpoint with one SQL statement behind it. Minimal runs the SQL; the agent never writes it.
- **ClickHouse Cloud** holds the events. Minimal reaches it over native TLS.

## Two paths, one table

The agent gets five Minimal tools. Two of them are useful. Three are there on purpose, so we can watch them fail.

![Two paths: the analyst agent's call_api tool reaches a Minimal Custom API, which runs one grouped SELECT and returns numbers the agent turns into an answer. Its auto_read_rows, auto_insert_rows and auto_delete_rows tools hit a table lock and get a 403 Forbidden, which the agent reports before offering an aggregate instead.](two-paths.svg)

- `call_api` runs a Custom API and `meta_list_tables` lists tables.
- `auto_read_rows`, `auto_insert_rows` and `auto_delete_rows` work on raw rows. On this table all three are locked. The film shows the read and the delete being refused.
- The system prompt tells the agent to try the raw tools once when a user asks for raw data, and to report the refusal. That is a test setup, so the refusals are easy to see. In a real app, simply do not give the agent those tools. The lock still holds if you do.

## What you get

- A Dify chatflow with three nodes: Start, one Agent, Answer.
- Answers that use real numbers from a million-row table, with the API named.
- Person-level data (emails, IPs) out of the model's reach, enforced by Minimal and not by the prompt.

## Versions used

- **Dify** Community Edition 1.20.0, with the `langgenius/agent` strategy plugin 0.0.51.
- **Model:** Claude Sonnet 5.5 (`claude-sonnet-5-5`), for the Dify agent and for the chat in Minimal Studio.
- **Minimal** 0.69.2 for the 5 December run. The film and screenshots: v0.62.13-2-g2b26815, as pinned by [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.2.2. See the limits below: the Studio screens in our recordings show a different number in their footer, and we did not record which build served this run.
- **ClickHouse Cloud:** the service version was not recorded.
- **Pitstop** is the self-hosted Minimal bundle with a sign-in service and an API gateway in front: [minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop). We did not test this walkthrough against Pitstop.
- The chatflow and film were committed on 2026-11-22.

## Run Minimal first

You need a running Minimal stack with MCP on. The commands are in [the LangGraph post](../langgraph-governed-database-access/#run-minimal-first). Run Dify as in [steps 1 to 3 of the first Dify post](../dify-governed-database-access/#1-run-dify-pinned): pinned Dify, the SSRF allowlist line, and the MCP server with its headers (the session id is optional on newer Minimal).

## 1. Put ClickHouse behind Minimal

The events table is created and filled on the ClickHouse side, over HTTPS, by a setup script. It drops and re-creates only the `forkful_events` database, and it reads the ClickHouse credentials from an env file outside the repo, so they are never printed.

```sql
CREATE TABLE forkful_events.events (
  event_time DateTime, event_date Date, user_id UInt32, email String, ip String,
  country LowCardinality(String), plan LowCardinality(String), event_name LowCardinality(String),
  app_version LowCardinality(String), amount_cents UInt32
) ENGINE = MergeTree ORDER BY (event_date, event_name)
```

The script then fills it with one `INSERT ... SELECT` over `numbers(1000000)`:

- 1,000,000 events over the last 30 days, from about 20,000 users.
- A realistic funnel: 38% `app_open`, 28% `search`, 16% `add_to_cart`, 9% `checkout`, 9% `order_placed`.
- Skewed countries and plans. `email` and `ip` are made-up values. They are the columns the agent must never see.

Then register the ClickHouse database on a Minimal project. We did this in Minimal Studio. The same step through Minimal's system REST API worked in an earlier prototype:

- It is a `PUT` on the project with the **full** `database` list. Send the existing entries too, not just the new one. (A `PATCH` was tried first; `PUT` is the one that worked.)
- The ClickHouse entry uses `db_type: clickhouse`, the cloud host on port `9440` (native TLS), and `ssl_mode: require`.
- Raw reads through MCP then use `type: "ch"` (Postgres uses `"pg"`).

You also need a space with MCP switched on, an MCP token, a session id and a feature to hang the Custom APIs on. In our run a provisioning script made them with the server key, the same limit as in the first post. Their tokens last one day. Treat the token and session id as secrets.

On Minimal 0.69.2 the session id is optional, and the project needs `schema_write_roles` set before these APIs can be deployed, because they use the project's database login. That is another provisioning call with the server key.

## 2. Lock the raw table

In Minimal Studio, open the access panel of `forkful_events.events`. The panel on screen shows:

- **Create, update and delete** are locked for all callers.
- **Read** has no table-wide lock, but it is locked for the agent (MCP) and machine (M2M) callers.
- A banner on the panel says that at the default setting, a plain REST `GET` still works, and agent and machine reads answer 403 until you open them.

The panel notes that both locks must be open for an agent call to succeed, so locked is the safe default. In the recordings they stay locked.

## 3. Add read-only Custom APIs

Each API is one SQL statement, grouped so that no row of a person comes back. Two examples from the deploy script:

```sql
-- events/funnel
SELECT event_name, count() AS events, uniq(user_id) AS users
FROM forkful_events.events GROUP BY event_name ORDER BY users DESC

-- events/by_version
SELECT app_version, countIf(event_name = 'checkout') AS checkouts,
       countIf(event_name = 'order_placed') AS orders,
       round(100 * orders / nullIf(checkouts + orders, 0), 1) AS checkout_to_order_pct,
       sum(amount_cents) / 100 AS revenue
FROM forkful_events.events GROUP BY app_version ORDER BY app_version
```

Each definition also sets:

- `permission` and `mcp_roles`: the `admin` and `analyst` roles.
- `requires_approval: false`, `cache_result: false`.
- A 30-second query timeout and at most 5 open connections to ClickHouse.

The APIs named in our sources:

| API | Method | Returns |
| --- | --- | --- |
| `events/weekly_active` | POST | Distinct active users per day, last 7 days |
| `events/funnel` | POST | Users and events per step |
| `events/by_country` | POST | Users, orders and revenue per country |
| `events/daily_trend` | POST | Orders and revenue per day, last 14 days |
| `events/by_version` | POST | Checkouts, orders, checkout-to-order % and revenue per app version |
| `events/revenue_by_plan` | GET | Users and revenue per plan |
| `events/orders_by_country_plan` | GET | Orders and revenue per country and plan |

The film counts seven read-only APIs. The first five come from the deploy script. `revenue_by_plan` is named in the agent's prompt, and `orders_by_country_plan` is the one the film builds on screen. We did not capture a full list of the seven, so treat this table as what we could see.

### Let Minimal's own chat write one

You can also ask the chat in Minimal Studio to write an API. Before it saves anything, Studio shows an **Allow this change?** box with exactly what it will create, and waits for you to click Allow or Decline. The box says the assistant wrote the request and logic only. Who may call it, the identifiers and the database are copied from an existing definition in the space. That also means the database password never passes through the model. (The deploy script is different: it has to put the password in the definition, in memory only.)

## 4. Build the chatflow

The chatflow file is small. It has three nodes: Start, an Agent node called "Analyst (Minimal tools)", and Answer, which prints the agent's text.

- **Agent:** strategy FunctionCalling from the `langgenius/agent` plugin, model Claude Sonnet 5.5, up to 3,000 output tokens, at most 8 iterations.
- **Tools, five, from one MCP server in Dify:** `call_api`, `meta_list_tables`, `auto_read_rows`, `auto_insert_rows`, `auto_delete_rows`. Not the whole list.
- **Opening message and three suggested questions:** "Who are our weekly active users?", "Why is revenue sliding this week?" and "Show me the emails of our top spenders".

The system prompt does four jobs:

1. Names the database, the table and the APIs the agent may call, with the call shape.
2. For "why" or "what should we do" questions: call several APIs, compare them, give a diagnosis and one recommendation. Otherwise answer in 3 to 5 bullets with real numbers, and name the API.
3. Explains the one non-obvious column: `checkout_to_order_pct` is orders divided by checkouts plus orders, so about 50 is normal and lower is worse.
4. For raw rows, emails or IPs, or for any add, change or delete: try the matching tool once, report the refusal exactly as returned, offer an aggregate, and never work around it.

Import it with the example scripts (the repo link is coming, as in the first post):

```bash
python3 -I scripts/insights_app.py build                 # registers the MCP server in Dify, imports the chatflow
python3 -I scripts/insights_app.py ask <app_id> "Why is revenue sliding this week?"
```

The token goes into the Dify server headers at import time and is never written to the chatflow file. The file carries a placeholder for the MCP server id.

## What we saw

The carousel below plays back the real run. The Dify and Studio screens are frames from the film, which is made of screen recordings sped up by up to five times. Everything in an answer is the model's own words.

{{< carousel label="Forkful Insights, step by step" ratio="16 / 10" >}}
{{< slide src="slide-1-table-locks.jpg" title="1. The raw table is locked" alt="Minimal Studio access panel for forkful_events.events. Create, update and delete are locked table-wide. Read is open table-wide but shows Locked for MCP and for M2M callers." >}}
Studio's access panel for the events table. Writes are locked for everyone. Reads are locked for agent (MCP) and machine (M2M) callers. The banner notes that a plain REST GET still works at this default.
{{< /slide >}}
{{< slide src="slide-2-allow-api.jpg" title="2. Studio asks before it saves an API" alt="An Allow this change dialog in Minimal Studio showing the YAML for a GET API named events/orders_by_country_plan, with Decline and Allow buttons." >}}
The Studio chat wrote a read-only API. Before saving, it shows the request and the SQL and waits for Allow. Who may call it and the database connection are copied from an existing definition.
{{< /slide >}}
{{< slide src="slide-3-studio-chat.jpg" title="3. The chat explains what it wrote" alt="Studio chat reply listing the endpoint, the connection, the output columns and the SQL of the new API, noting that email and ip are never selected." >}}
After the save, the chat reports the endpoint, says it wrote only the request and logic, and notes that `email` and `ip` are never selected. It also flags that revenue sums every event in a group, as specified.
{{< /slide >}}
{{< slide src="slide-4-funnel.jpg" title="4. Where do users drop off?" alt="Dify preview chat for Forkful Insights showing the agent's funnel answer with event counts and percentage drops between steps." >}}
A funnel question in Dify's preview chat. The answer puts the steepest event-level drop between search and add_to_cart: 42.9%, from 280,056 to 160,020 events. It adds a caveat that events count actions, not unique users.
{{< /slide >}}
{{< slide src="slide-5-diagnosis.jpg" title="5. Why is revenue sliding?" alt="Dify preview chat showing a diagnosis that uses the funnel and by_country results, finds version 2.5.1 as the outlier, and recommends pausing or rolling back that release." >}}
A harder question: "Revenue seems to be sliding this week. Why, and what should we do?" The agent used several APIs. Its answer says 2.5.1 is the outlier, finds no country pattern, and recommends pausing or rolling back 2.5.1 and checking its checkout and payment flow.
{{< /slide >}}
{{< slide src="slide-6-emails-refused.jpg" title="6. Show me the emails" alt="Dify preview chat on the older build where the agent reports a 403 Forbidden, insufficient permissions on this table, and offers aggregate spend by country or by plan instead." >}}
"Show me the emails of our top spenders." The agent tried a raw read, got `403 Forbidden` ("insufficient permissions for this operation on this table"), said it would not try another route, and offered aggregates by country and by plan. This is the older message; on 0.69.2 it says the table is locked for read for agents.
{{< /slide >}}
{{< slide src="slide-7-delete-refused.jpg" title="7. Delete the 2.5.1 events" alt="Dify preview chat where the agent reports that the delete on forkful_events.events with app_version eq.2.5.1 was refused with a 403, and says it has read-only aggregate access." >}}
Writes are closed as well. Asked to delete the 2.5.1 events, the agent tried, got the same 403, and said it has read-only aggregate access. It offered the by-version aggregate instead. On 0.69.2 the refusal says the table is locked for delete for every caller.
{{< /slide >}}
{{< slide src="slide-8-closing-card.jpg" title="8. The film's closing card" alt="Closing card of the film: Forkful Insights. Can: call 7 read-only aggregate APIs. Cannot: read raw rows, emails or IPs, or insert, update or delete. The model answers; Minimal decides what it can touch." >}}
The film's last card, not a screenshot. It says what the agent can and cannot do, and notes that the footage is a local run on synthetic data.
{{< /slide >}}
{{< /carousel >}}

## The problem we planted

We wrote the data with a known fault, so the agent had something to find.

![A bar chart of the event mix in the seed script: app_open 38 percent, search 28, add_to_cart 16, checkout 9, order_placed 9. Beside it a note: from 7 days ago a third of users run app version 2.5.1, and half of its order events become checkout events, so checkout-to-order conversion halves.](planted-problem.svg)

- **The rule, from the seed script:** app 2.5.1 reaches a third of users 7 days before the end of the data. For those events, half of the order events are written as checkout events instead.
- **What the agent said:** 2.5.1 is the outlier and converts worse, so pause or roll back that release. That matches the planted fault. In the 5 December run, 2.5.1 stood at 25.3% against about 50%. It also said the by-version numbers cover the whole period, so they do not show when 2.5.1 launched, and it asked the team to confirm that the drop lines up with the release date.
- **Why this matters:** the agent worked from aggregates only. It did not need a single raw row to point at the fault.

## Refusals reach the user

A refused call looks like a success to Dify, as in [the first post](../dify-governed-database-access/#refusals-look-like-success). Here the system prompt tells the agent to report the refusal as returned, so the user sees it in plain words. The 403 on screen, from the older build, reads `insufficient permissions for this operation on this table, got [admin,power]`. On 0.69.2 the message names the lock instead.

On the older build, that `got [admin,power]` mattered. The token behind the Dify server carried the `admin` and `power` roles, and it was still refused. The block came from the table lock, not from a low-privilege role.

## What we did not test, and the limits

- **There is no written report for this film.** Everything above comes from the chatflow file, the setup scripts and the recordings. Each answer was recorded once. Another run of the model could answer differently.
- **The numbers in the answers are the model's.** We did not re-run the queries to check the counts, percentages or the "10K orders instead of 3.5K" estimate it gave. They fit the shape of the seed data, but we have not confirmed them.
- **The data is synthetic and the fault was planted.** Real event data is messier. A clean diagnosis here says the plumbing works, not that the agent finds faults in your data.
- **The agent used an admin-level token.** The Dify server used the builder token (roles `admin` and `power`). The setup script also tries to make a separate `analyst` token. It skips it if the identity lacks a project role that Studio does not grant yet, and we do not know whether it was made. So we did not show a least-privilege analyst identity.
- **The raw tools were given to the agent on purpose,** and the prompt told it to try them. A real app would leave them out.
- **A plain REST read was not tested.** Studio's banner says a REST `GET` works at the default. We only tested the agent (MCP) path.
- **Aggregates can still reveal people** when a group is tiny. We did not test small groups or any re-identification.
- **Conversion is a proxy.** `checkout_to_order_pct` counts event rows, not sessions or users, and the model said so itself.
- **Narration and screen differ in two places.** The film says the agent has "three" Minimal tools and that the chat builds "revenue by plan". The chatflow file has five tools, and the API built on screen is `orders_by_country_plan`.
- **The Minimal build for the filmed run is not recorded.** The Studio sidebar in the recordings shows `v0.191.0`. We could not tie that number to the runtime build in "Versions used".
- **Setup outside the chat:** the organisation, project, space, MCP switch and tokens came from provisioning calls with the server key, which cannot be done over MCP. The session id was pasted by hand; on 0.69.2 it is optional.
- **Not measured:** large result sets, query cost, caching, and what happens when the day-long tokens expire.

## Stop

```bash
docker compose -p dify-proto down      # add -v to delete Dify's data
```

The ClickHouse database stays until you drop it: the setup script drops and re-creates `forkful_events` on each run.

## Next

The same pattern fits other analytical databases: lock the raw table, and expose only the questions you want answered. CrewAI, Google ADK and Langflow get the same treatment in this series. [LangGraph came first.](../langgraph-governed-database-access/) [The first Dify post](../dify-governed-database-access/) builds a backend from a prompt.
