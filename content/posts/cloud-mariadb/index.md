---
title: "Connect AI agents to MariaDB Cloud with Minimal: answers, not tables"
description: "Give AI agents a finished, masked answer from MariaDB Cloud over MCP, with every table closed. What to set up on the cloud side first, and what the agent saw."
summary: "Give AI agents a finished, masked answer from MariaDB Cloud over MCP, with every table closed. What to set up on the cloud side first, and what the agent saw."
date: 2026-12-17
draft: false
tags: ["mariadb", "mariadb-cloud", "mcp", "ai-agents"]
series: ["Cloud Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Connect AI agents to MariaDB Cloud with Minimal: answers, not tables"
  relative: true
---

*Disclosure: Littlebit Labs makes Minimal. Minimal is a commercial, closed-source product.*

Your product's data is in MariaDB Cloud, and you want AI agents to use it. You do not want them reading your tables.

With Minimal in between, an agent can get an answer without the table behind it. We asked ours for typical pay by department, and it answered with rounded amounts and one small department withheld. We asked for individual salaries, and it was refused.

```text
AI agent ──MCP, own token──► Minimal (your server) ──TLS──► MariaDB Cloud
                             answers you publish
                             tables closed, calls recorded
```

{{< video id="lSES4GxJvuQ" title="How AI agents get answers from MariaDB Cloud, not tables" >}}

[Watch on YouTube](https://youtu.be/lSES4GxJvuQ) · [The screen-by-screen walkthrough](https://youtu.be/7UMoBPTrmx4)

We ran this on a MariaDB Cloud service on the free tier. The agent side took the same steps as on a [MariaDB we run ourselves](../minimal-on-mariadb/). The cloud side had four things worth knowing first.

| | |
|---|---|
| Database | MariaDB Cloud Serverless, `eu-central-1`, free tier, server 12.3.3 |
| Data | "Acme", a made-up company's HR data: 8 tables, 22,444 rows |
| Minimal | Core 0.69.2, self-hosted on a Hetzner Cloud server from the [Minimal VM image](../minimal-vm-image/) |
| The agent | Claude Code 2.1.311 with Claude Sonnet 5.5 |

**Tested versions:** we ran this on MariaDB Cloud's 12.3 (this post) and on our own MariaDB 10.11 ([first post](../minimal-on-mariadb/)).

## First, the cloud side

### 1. Check who can reach the database

Open **Manage → Manage allowlist**. Ours was open to every address.

![The IP allowlist dialog: "Open to all: 0.0.0.0/0" is selected; the other option allows only listed addresses.](03-mariadb-cloud-allowlist.jpg)

Agents should come through Minimal, so only Minimal needs to get in. Choose **Allow access only to the following** and add your Minimal server's address. We left our test service open. Do not do that with real data.

### 2. Make a login for Minimal, not for the agent

**Connect** shows the host, the port (`4015`) and the default admin login.

![The Connect dialog: host, read-write port 4015, username, hidden default password, CA chain download and a mariadb command.](02-mariadb-cloud-connect.jpg)
*The username is changed in this screenshot.*

Use the admin once, to create a smaller login:

```sql
CREATE USER 'acme_app'@'%' IDENTIFIED BY '<generated>';
GRANT SELECT, INSERT, UPDATE, DELETE ON acme.* TO 'acme_app'@'%';
```

`GRANT ALL` does not work here. The default admin does not hold every privilege, so the service refuses with `ERROR 1044`. The smaller grant is the better one anyway: `acme_app` cannot create, change or drop a table, so no agent can either.

### 3. Expect a password policy

Our first generated password, 32 hex characters, was refused with `ERROR 1819` (`simple_password_check`). One with upper and lower case letters, digits and a special character was accepted.

### 4. Wait a few seconds

The first login with the new user was refused. The next try, ten seconds later, worked. If a script creates the user, let it retry.

## Connect it to Minimal

In Minimal Studio, create a project and add the connection: type MariaDB, the host and port from **Connect**, user `acme_app`. Under **SSL and pool settings**, set **SSL mode** to `require`.

![Minimal Studio, New project dialog: a MariaDB connection to the cloud host, port 4015, SSL mode require, with the message "The Core can open this connection."](05-studio-new-project-mariadb-cloud-core-can-open.jpg)

`require` encrypts the connection. It does not check the server's certificate. MariaDB Cloud offers its certificate chain under **Connect** for that, and we have not tried it with Minimal.

A new project also needs three things once: a role under **Projects → Schema roles**, a space, and a feature.

## Publish an answer, keep the tables closed

Minimal found the eight tables, and every one of them was closed to agents:

![Minimal Studio, Table Governance: the eight acme tables, each "fresh from indexing, serving reads only", with "mcp: all" listed as locked.](07-studio-table-governance-fresh.jpg)
*`mcp: all` is the list of what is locked: create, read, update and delete.*

We left them closed and published one custom API, `pay/by-department`. It joins `salary`, `employee` and `department`, counts current staff, rounds the average to the nearest 5,000, and gives no number for a department with fewer than five people. It is the same document we used on our own MariaDB, without a change. The [first post](../minimal-on-mariadb/) has it in full.

![Minimal Studio, Custom API page: pay/by-department on MariaDB Cloud returns 11 rows. Platform shows null, with the note "withheld: fewer than 5 people".](20-studio-custom-api-pay-by-department.jpg)

Table locks do not apply to the SQL inside a custom API, so publishing one gives its callers whatever it returns. Have someone review it first.

## Let one agent in

A person switches MCP on for the space, issues the agent's token, and adds the agent's role to the project's write roles, which an MCP session needs. Our token was read-only, for the single role `pay-analyst`, and expired after one day.

**Choose the agent's roles with care.** The write role covers more than sessions: it also reaches the project's settings, including its database connection. Decide what each agent needs, give it a role of its own, and keep its token read-only and short. Let agents reach only Minimal's MCP port, and connect Minimal with the smaller `acme_app` login from step 2, never the cloud admin. The [first post](../minimal-on-mariadb/) has the full list.

## What the agent saw

We connected Claude Code to Minimal as its only tools, allowed it two of them (call a custom API, read a table), and asked two questions in a terminal:

![A terminal: the agent calls Minimal's call_api and lists typical pay for ten departments, Platform withheld. Asked for individual salaries, it calls auto_read_rows, gets 403 Forbidden, and says the table is locked against reading by agents.](23-terminal-ai-agent.jpg)
*The [first post](../minimal-on-mariadb/) has the configuration and the command.*

Its instructions named the custom API and the two tools, and told it to stop if a call was refused. In an earlier try they did not mention the two-tool limit. The agent reached for a third tool, and Claude Code itself stopped it. So we named them and ran it again.

The refusal in the picture is Minimal's, and it does not depend on the agent behaving well. We made the same calls from a script, with no AI involved, and added the `employee` and `department` tables. All three tables refused.

The agent's calls are in the activity log, with its identity, its token's name and the tool it used:

![Minimal Studio, Activity Log: calls by mcp:pay-agent, alternating 200 on the custom API and 403 on the salary table.](22-studio-activity-log-pay-agent.jpg)
*We ran the two questions twice with these instructions, so there are two pairs.*

Minimal refused in under a millisecond. The answers took about 8 ms, with the trip to MariaDB Cloud. Two runs, not a benchmark.

When we were done, we removed the role and switched MCP off for the space.

## Your apps can use it too

The same database is available to your apps over REST, under the same rules. We read one table, locked another and got a 403, and inserted, updated and deleted a test row, checking each write in the cloud database. Give each real app its own token.

## What it used

Loading the data and our REST tests used 0.07 of the free tier's 10 MCU-hours a month. We read the meter before the agent's calls.

![MariaDB Cloud dashboard: one Serverless service in eu-central-1, and the banner "Monthly free tier: Serverless 0.07 / 10 MCU-h".](01-mariadb-cloud-dashboard.jpg)

## What this run did not show

- **Other agents.** We tried one client, one model and two questions.
- **MariaDB's own MCP server.** The dashboard links to one under **Dev Resources**. We did not try it, so this is not a comparison.

## Try it

- [Minimal for MySQL and MariaDB](https://littlebitlabs.com/products/minimal-core/mysql-mariadb)
- [Custom APIs, in the Book of Minimal](https://littlebitlabs.com/docs/book-of-minimal/vol-2#ch-01-custom-api-and-definitions)
- [Watch the demo](https://www.youtube.com/watch?v=1oVSOmVbtUA)
- [The same setup on your own MariaDB](../minimal-on-mariadb/), step by step
- [Search MariaDB Cloud by meaning](../mariadb-vector-search/): the follow-up, with vector search
- [The Acme data](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/tidb/sql) loads on MariaDB Cloud without changes

If something here does not match what you see, tell us: hello@littlebitlabs.com.
