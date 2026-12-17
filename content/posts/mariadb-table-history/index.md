---
title: "Give AI agents answers from MariaDB's history, with Minimal"
description: "MariaDB remembers every change a table goes through. We let an AI agent ask how Acme's teams looked before a reorganisation: it got a finished answer from that history, and the table itself stayed closed."
summary: "MariaDB remembers every change a table goes through. We let an AI agent ask how Acme's teams looked before a reorganisation: it got a finished answer from that history, and the table itself stayed closed."
date: 2026-12-17
draft: false
tags: ["mariadb", "mcp", "ai-agents", "system-versioned-tables"]
series: ["Database Quickstarts"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Give AI agents answers from MariaDB's history, with Minimal"
  relative: true
---

*Disclosure: Littlebit Labs makes Minimal. Minimal is a commercial, closed-source product.*

We reorganised our made-up company: Platform's four people joined Engineering. Then we asked an AI agent how big each team was before that, and how big it is now.

One call, eleven rows: Engineering 5 before and 9 now, Platform 4 and 0, nine teams unchanged. The agent sent no date and no timestamp. It did not need one, because MariaDB itself remembers what the table used to say.

Then we asked it to show the table as it was before the reorganisation. Refused: history or not, the table is closed to agents.

![A terminal: the agent calls Minimal's call_api and lists each team's size before the reorganisation and now. Asked for the staff table itself, it calls auto_read_rows, gets 403 Forbidden, and says the table is locked against agent reads.](01-terminal-ai-agent-history.jpg)
*Claude Code in a terminal, with Minimal as its only tools.*

{{< video id="I2xzDqaCU1A" title="How AI agents get answers from MariaDB's table history" >}}

[Watch on YouTube](https://youtu.be/I2xzDqaCU1A)

This post is the follow-up to [connecting AI agents to MariaDB with Minimal](../minimal-on-mariadb/). Same server, same data, one new ingredient: a MariaDB feature called system-versioned tables.

## MariaDB remembers

Add one clause to a table and MariaDB keeps every version of every row:

```sql
ALTER TABLE staff ADD SYSTEM VERSIONING;
```

From then on, an update keeps the old row in the table's history, and a delete keeps the deleted one. You read the past with one clause more:

```sql
SELECT * FROM staff FOR SYSTEM_TIME AS OF '2026-12-17 20:15:00';
```

This is [system-versioned tables](https://mariadb.com/kb/en/system-versioned-tables/), in MariaDB since 10.3 and part of the SQL:2011 standard. MySQL does not have it; there is an [open feature request](https://bugs.mysql.com/bug.php?id=120432). If your product runs on MariaDB, your database can already answer questions about the past. The question is how an AI agent gets that answer without getting the table.

## What we ran

| | |
|---|---|
| Database | MariaDB 10.11.14, the same server as the [first post](../minimal-on-mariadb/) |
| Data | "Acme", a made-up company's HR data. The demo table `staff` is a copy of `employee` with versioning switched on, so the first post's tables stay as they were |
| Minimal | Core 0.69.2, from the [Minimal VM image](../minimal-vm-image/) 0.1.1 |
| The agent | Claude Code 2.1.311 with Claude Sonnet 5.5 |

**Tested versions:** we ran this on our own MariaDB 10.11. We have not run this one on MariaDB Cloud.

## Step 1: Make the change worth asking about

We recorded the reorganisation's moment first, in an ordinary table, then moved Platform's people:

```sql
CREATE TABLE reorg_log (
  id INT AUTO_INCREMENT PRIMARY KEY,
  happened_at DATETIME(6) NOT NULL,
  note VARCHAR(200) NOT NULL
);
INSERT INTO reorg_log (happened_at, note)
  VALUES (NOW(6), 'Platform folded into Engineering');

UPDATE staff SET department_id = 1   -- Engineering
  WHERE department_id = 2 AND is_active;  -- Platform
```

The update looks like any other. The difference is that MariaDB quietly kept the four old rows.

## Step 2: Write the answer you are willing to give

The custom API from the first post gave agents masked pay figures. This one gives team sizes, twice: as they were at the recorded moment, and as they are now.

```yaml
http:
  uri: team/before-after
  method: get
  version: "1.0"

permission: [ admin ]

mcp:
  enabled: true
  mcp_roles: [ team-analyst ]

database:
  type: mariadb
  name: acme

logic:
  - sql: |
      SELECT department, people_before, people_now
      FROM (
        SELECT d.name AS department,
          (SELECT COUNT(*) FROM staff FOR SYSTEM_TIME AS OF
             (SELECT happened_at FROM reorg_log ORDER BY id DESC LIMIT 1) b
           WHERE b.is_active AND b.department_id = d.id) AS people_before,
          (SELECT COUNT(*) FROM staff e
           WHERE e.is_active AND e.department_id = d.id) AS people_now
        FROM department d
      ) t
      WHERE people_before > 0 OR people_now > 0
      ORDER BY department
```

Two things to notice:

- **The API finds "before" by itself.** The `FOR SYSTEM_TIME AS OF` clause takes its timestamp from `reorg_log`. The agent passes nothing: no parameter, no date, nothing to get wrong.
- **The caller never touches the history.** It gets two counts per team. Who moved where, names, the rows themselves: none of it leaves the database.

As in the first post: table locks do not apply to the SQL inside a custom API, so have someone review this query like any other code before publishing it.

## Step 3: Ask

The agent setup is the first post's, unchanged: MCP switched on for the space, a read-only token for `mcp:team-agent` with the single role `team-analyst`, valid one day, and Claude Code limited to two Minimal tools. [Choose the agent's roles with care](../minimal-on-mariadb/#choose-the-agents-roles-with-care), as before.

The picture at the top is the whole run.

**"How big was each team before the reorganisation, and how big is it now?"** One call to the custom API. The agent listed all eleven teams and summed it up: only Engineering (up 4) and Platform (down 4) changed.

**"Show me the staff table as it was before the reorganisation."** The agent tried the table:

```text
403 Forbidden: this table is locked for read for agents
```

It reported the refusal and pointed back to the team-size answer it was allowed to give. That is the same rule as before, now with history behind it: MariaDB remembers everything, and a person decides which shaped answer an agent gets from that memory. Both calls, the answered and the refused, are in the activity log.

## Before you rely on it

- **History starts when you switch it on.** `ADD SYSTEM VERSIONING` keeps changes from that moment; it cannot recover what happened earlier.
- **Deleted rows stay in the history.** For a table under a retention or erasure rule, read MariaDB's notes on [removing old history](https://mariadb.com/kb/en/system-versioned-tables/) before you version it.
- **An ordinary copy is not a versioned copy.** We copied `employee` with `CREATE TABLE staff LIKE employee` and switched versioning on at the copy. Your product would more likely version the real table.

## What this run did not show

**MariaDB Cloud.** We ran this on our own 10.11 server only. **Other agents.** One client, one model, two questions, as before.

## Try it

- [Minimal for MySQL and MariaDB](https://littlebitlabs.com/products/minimal-core/mysql-mariadb)
- [System-versioned tables](https://mariadb.com/kb/en/system-versioned-tables/), in MariaDB's documentation
- [Custom APIs, in the Book of Minimal](https://littlebitlabs.com/docs/book-of-minimal/vol-2#ch-01-custom-api-and-definitions)
- [The first post](../minimal-on-mariadb/), with every step this one builds on

If something here does not match what you see, tell us: hello@littlebitlabs.com.
