---
title: "Connect AI agents to MariaDB with Minimal: answers, not tables"
description: "Minimal lets AI agents use the MariaDB your product already runs on: they get a finished, masked answer, the tables stay closed, and every call is recorded."
summary: "Minimal lets AI agents use the MariaDB your product already runs on: they get a finished, masked answer, the tables stay closed, and every call is recorded."
date: 2026-12-17
draft: false
tags: ["mariadb", "mcp", "ai-agents", "access-control"]
series: ["Database Quickstarts"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Connect AI agents to MariaDB with Minimal: answers, not tables"
  relative: true
---

*Disclosure: Littlebit Labs makes Minimal. Minimal is a commercial, closed-source product.*

We asked an AI agent what each department at our made-up company typically earns. It asked our MariaDB, through Minimal. It got eleven rows: amounts rounded, no names, and one department withheld because only four people work there.

Then we asked it for individual salaries. It tried the `salary` table, was refused, and told us so.

![A terminal: the agent calls Minimal's call_api and answers with typical pay for ten departments, Platform withheld. Asked for individual salaries, it calls auto_read_rows, gets 403 Forbidden, and says the table is locked against reads by agents.](23-terminal-ai-agent.jpg)
*Claude Code in a terminal, with Minimal as its only tools.*

{{< video id="ywjKA8Om0JI" title="How AI agents get answers from MariaDB, not tables" >}}

[Watch on YouTube](https://youtu.be/ywjKA8Om0JI) · [The screen-by-screen walkthrough](https://youtu.be/VvzvGLsQ33c)

That is a useful way to let AI agents into a product: give them the answer, and keep the table. This post shows how we did it with Minimal on a plain MariaDB, and one permission to get right before you copy it.

## The problem with giving an agent a database login

Your product already has a MariaDB full of useful answers. The quick way to let an agent use it is to hand over a login. Then the agent can read everything that login can read, row by row.

Minimal sits in between. It is self-hosted, it connects to the MariaDB you already have, and it gives agents an MCP server. Your team decides what is behind it:

- **Custom APIs** give an agent a finished answer: joined, filtered, renamed or masked.
- **Tables are closed** to agents until a person opens them.
- **Each agent has its own token**, with its own roles and expiry.
- **Every call is recorded**, including the refused ones.

Your product's code does not change.

## What we ran

| | |
|---|---|
| Database | MariaDB 10.11.14, Ubuntu's own package |
| Data | "Acme", a made-up company's HR data: 8 tables, 22,444 rows. It stands in for your product's database |
| Minimal | Core 0.69.2, from the [Minimal VM image](../minimal-vm-image/) 0.1.1, on a Hetzner Cloud server with 2 vCPU and 3.7 GiB RAM |
| The agent | Claude Code 2.1.311 with Claude Sonnet 5.5 |

**Tested versions:** we ran this on MariaDB 10.11 (this post) and on MariaDB Cloud's 12.3 ([cloud post](../cloud-mariadb/)).

## Step 1: Connect the database

Give Minimal its own login, never the root account:

```sql
CREATE USER 'acme_app'@'127.0.0.1' IDENTIFIED BY '<generated>';
GRANT SELECT, INSERT, UPDATE, DELETE ON acme.* TO 'acme_app'@'127.0.0.1';
```

This login is the ceiling: nothing can do more through Minimal than `acme_app` can do. If agents and apps will only read, grant only `SELECT`. (Our test server's login had `ALL`. The four privileges above are what we used on MariaDB Cloud.)

In Minimal Studio, create a project and add the connection. Wait for "The Core can open this connection."

![Minimal Studio, New project dialog: a MariaDB connection to 127.0.0.1:3306, database acme, with the message "The Core can open this connection."](05-studio-new-project-mariadb-core-can-open.jpg)

A new project also needs three things once: a role under **Projects → Schema roles**, a space, and a feature.

## Step 2: See that agents start with nothing

Minimal found the eight tables, and every one of them was closed to agents:

![Minimal Studio, Table Governance: the eight acme tables, each "fresh from indexing, serving reads only", with the note "mcp: all" under locks.](07-studio-table-governance-fresh.jpg)
*`mcp: all` is the list of what is locked: create, read, update and delete.*

You do not have to remember to protect `salary`. We left all eight tables closed.

## Step 3: Write the answer you are willing to give

A custom API is one document: a path, who may call it, and the SQL behind it.

```yaml
http:
  uri: pay/by-department
  method: get
  version: "1.0"

permission: [ admin ]

mcp:
  enabled: true
  mcp_roles: [ pay-analyst ]

database:
  type: mariadb
  name: acme

logic:
  - sql: |
      SELECT d.name AS department, COUNT(*) AS people,
        CASE WHEN COUNT(*) >= 5
          THEN ROUND(AVG(s.amount) / 5000) * 5000
        END AS typical_pay_gbp,
        CASE WHEN COUNT(*) >= 5 THEN 'rounded to 5,000'
          ELSE 'withheld: fewer than 5 people'
        END AS note
      FROM salary s
      JOIN employee e ON e.id = s.employee_id
      JOIN department d ON d.id = e.department_id
      WHERE e.is_active AND s.effective_on = (
        SELECT MAX(x.effective_on) FROM salary x
        WHERE x.employee_id = s.employee_id)
      GROUP BY d.name ORDER BY d.name
```

- It **joins** three tables, and **filters** to current staff and their latest salary.
- It **masks**: averages are rounded to the nearest 5,000, and a department with fewer than five people gets no number at all.
- `mcp_roles` is the list for agents. Only an agent with the role `pay-analyst` may call it. `permission` is a separate list, for people and apps.

You can write and deploy it on Studio's **Custom API** page, which also fills in the project's details. This is the answer it gives:

![Minimal Studio, Custom API page: pay/by-department returns 11 rows. Platform shows null, with the note "withheld: fewer than 5 people".](20-studio-custom-api-pay-by-department.jpg)

**Have someone review it first.** Table locks do not apply to the SQL inside a custom API. Publishing one gives its callers whatever it returns. That is what makes it useful here, and why the query deserves the same review as any other code.

## Step 4: Let one agent in

These are for a person to do:

1. **Switch MCP on for the space.** It is an operator's API call (`PATCH /minimal/system/api/v1/space/mcp`), not a Studio button.
2. **Issue a token** of type MCP agent for `mcp:pay-agent`: role `pay-analyst`, read-only, valid for one day.
3. **Add `pay-analyst` to the project's write roles.** Minimal records an agent's MCP work in a session, and opening a session needs that. Without it, our agent was refused before it could call anything.

### Choose the agent's roles with care

Decide what each agent needs before you assign it a role. The write role in step 3 covers more than sessions: it also reaches the project's settings, including its database connection. So treat it as a deliberate decision, made by someone who owns the project:

- **Give each agent its own role**, used for nothing else, and only on the projects it works with.
- **Issue read-only tokens with a short expiry.** With ours, the agent could not change a table's lock when we tried.
- **Let agents reach only the MCP port** (3046), and keep the REST port (3045) for your apps.
- **Give Minimal a database login with only the rights it needs.**
- **Review the roles** from time to time, and remove the ones an agent no longer uses. We removed ours after the test.

## Step 5: Connect your agent

Any MCP client that can send a header will do. This is the configuration we gave Claude Code. The token comes from an environment variable, so it is not in the file:

```json
{
  "mcpServers": {
    "minimal": {
      "type": "http",
      "url": "http://localhost:3046/minimal/mcp/rpc/v1",
      "headers": { "LB-Access-Token": "${MINIMAL_TOKEN}" }
    }
  }
}
```

Then ask:

```bash
claude -p "What does each department at Acme typically earn?" \
  --mcp-config minimal.json --strict-mcp-config --tools "" \
  --allowedTools "mcp__minimal__call_api,mcp__minimal__auto_read_rows"
```

- `--strict-mcp-config` and `--tools ""` leave Minimal as the agent's only way to do anything: no files, no shell.
- `--allowedTools` narrows Minimal's 116 tools to two: call a custom API, and read a table.
- A short instruction (`--system-prompt`) told it which custom API answers pay questions, which two tools it has, and to stop if a call is refused. The `ask-agent` command in the picture wraps all this and prints each call as it happens.

## Step 6: What happened

The picture at the top is the whole run.

**The first question** took one call. The agent got eleven rows, gave us ten amounts, and said why Platform had none. It could not have told us more: the individual salaries never reached it.

**The second question** took one call too. Minimal refused it:

```text
403 Forbidden: this table is locked for read for agents
```

The agent passed that on, and added that a project owner could change the lock.

The refusal does not depend on the agent behaving well. The check is in Minimal, on every call. We made the same calls from a script, with no AI involved, and added the `employee` and `department` tables. All three tables refused.

## Step 7: Check what it did

![Minimal Studio, Activity Log: calls by mcp:pay-agent, alternating 200 on the custom API and 403 on the salary table.](22-studio-activity-log-pay-agent.jpg)

Every call is there, with the agent's identity, its token's name and the tool it used. (We ran the two questions three times, so there are three pairs.) The refused calls are recorded like the successful ones. Often those are the more useful lines: they tell you what an agent tried to reach.

## When an agent does need a table

You can open one. A permission template says which roles may read, and a switch on the table opens it to agents. In a separate run we opened `department` only. An agent with the `admin` role read it, and was still refused `salary`.

![Minimal Studio, Access dialog for acme.department: MCP read is open for admin; create, update and delete are blocked.](12-studio-access-department-mcp-read-open.jpg)

When we closed `department` again, the same token was refused on its next call. Nothing restarted.

## Your apps can use the same database over REST

The same tables and custom APIs are available to your apps over REST, under the same rules. We read and wrote test rows that way too, after opening writes on one table. Give each real app its own token, as in the [CockroachDB post](../minimal-on-cockroachdb/).

## What this run did not show

**Other agents.** We tried one client, one model and two questions. The checks are the same for any MCP client, but how well an agent finds and explains things will vary.

## Try it

- [Minimal for MySQL and MariaDB](https://littlebitlabs.com/products/minimal-core/mysql-mariadb)
- [Custom APIs, in the Book of Minimal](https://littlebitlabs.com/docs/book-of-minimal/vol-2#ch-01-custom-api-and-definitions)
- [Watch the demo](https://www.youtube.com/watch?v=1oVSOmVbtUA)
- [Answers from MariaDB's history](../mariadb-table-history/): the follow-up, with system-versioned tables
- [Put Minimal on a server](../minimal-vm-image/) with the VM image
- [The Acme data](https://github.com/littlebitlabs/agents-vs-databases/tree/main/quickstarts/tidb/sql) loads on MariaDB without changes

If something here does not match what you see, tell us: hello@littlebitlabs.com.
