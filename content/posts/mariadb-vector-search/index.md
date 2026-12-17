---
title: "Let AI agents search MariaDB Cloud by meaning, with Minimal"
description: "MariaDB can search vectors itself. We let an AI agent ask which roles are most like a Senior Engineer in Platform: it got five roles back by meaning, and the table of vectors stayed closed."
summary: "MariaDB can search vectors itself. We let an AI agent ask which roles are most like a Senior Engineer in Platform: it got five roles back by meaning, and the table of vectors stayed closed."
date: 2026-12-17
draft: false
tags: ["mariadb", "mariadb-cloud", "mcp", "ai-agents", "vector-search"]
series: ["Cloud Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Let AI agents search MariaDB Cloud by meaning, with Minimal"
  relative: true
---

*Disclosure: Littlebit Labs makes Minimal. Minimal is a commercial, closed-source product.*

We asked an AI agent which roles at our made-up company are most similar to a Senior Engineer in Platform.

It answered with five roles, nearest first: Senior Engineer in Design, Senior Analyst in Platform, Senior Engineer in Product, Senior Engineer in People, Senior Analyst in Engineering. Nobody wrote a list of which job titles count as alike. The database found them by meaning, with its own vector search.

Then we asked it to show the table the vectors live in. Refused: the table is closed to agents, like every other.

![A terminal: the agent calls Minimal's call_api and lists the five roles closest to a Senior Engineer in Platform, with distances. Asked for the role_embedding table itself, it calls auto_read_rows, gets 403 Forbidden, and says the table is locked against agent reads.](01-terminal-ai-agent-vectors.jpg)
*Claude Code in a terminal, with Minimal as its only tools.*

{{< video id="CfvFImbyOcQ" title="How AI agents search MariaDB Cloud by meaning" >}}

[Watch on YouTube](https://youtu.be/CfvFImbyOcQ)

This post is the follow-up to [connecting AI agents to MariaDB Cloud with Minimal](../cloud-mariadb/). Same cloud service, same data, one new ingredient: MariaDB's built-in vector search. It is also the second MariaDB feature in this series that works through Minimal unchanged, after [table history](../mariadb-table-history/).

## MariaDB searches by meaning

Since 11.8, MariaDB has a [vector type and a vector index](https://mariadb.com/kb/en/vectors/) in the server itself:

```sql
embedding VECTOR(384) NOT NULL,
VECTOR INDEX (embedding) DISTANCE=cosine
```

A vector is a list of numbers that stands for a meaning; two texts with similar meanings get vectors that lie close together. Store one per row, and `ORDER BY VEC_DISTANCE_COSINE(...) LIMIT 5` returns the five nearest rows. No second database, no search service next to the first one.

One thing MariaDB does not do: make the vectors. Something outside the database turns text into numbers. We used a small open model, [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), on a laptop. MariaDB stores and searches what it is given.

The question, as in the whole series: how does an AI agent use that search without touching the table?

## What we ran

| | |
|---|---|
| Database | MariaDB Cloud Serverless, `eu-central-1`, server 12.3.3, the same service as the [cloud post](../cloud-mariadb/) |
| Data | "Acme", a made-up company's HR data, plus one new table: `role_embedding`, one row per active role — 70 rows, each with a 384-number vector |
| Embeddings | sentence-transformers all-MiniLM-L6-v2, computed outside the database |
| Minimal | Core 0.69.2, self-hosted on a Hetzner Cloud server from the [Minimal VM image](../minimal-vm-image/) |
| The agent | Claude Code 2.1.311 with Claude Sonnet 5.5 |

**Tested versions:** MariaDB's vectors need 11.8 or later. We ran this on MariaDB Cloud's 12.3. Our own self-run MariaDB is 10.11, which does not have them, so this is the one demo in this series we could not also run there.

## Step 1: Store a vector per role

One new table. The existing eight were not touched:

```sql
CREATE TABLE role_embedding (
  id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(80) NOT NULL,
  department VARCHAR(80) NOT NULL,
  people INT NOT NULL,
  embedding VECTOR(384) NOT NULL,
  UNIQUE KEY uq_role (title, department),
  VECTOR INDEX (embedding) DISTANCE=cosine
) ENGINE=InnoDB;
```

The Serverless tier accepted the `VECTOR` column and the `VECTOR INDEX` as they are — that was the open question we started with. Each row is a role, not a person: a title, a department, how many people hold it, and the vector for the text "title, department". No names, no personal columns at all.

The 70 vectors were computed on a laptop and inserted like any other value:

```sql
INSERT INTO role_embedding (title, department, people, embedding) VALUES
('Analyst', 'Data', 3, VEC_FromText('[0.016190, 0.034566, ...]')),
...
```

The insert ran as the small `acme_app` login from the [cloud post](../cloud-mariadb/) — it can read and write rows, and cannot create or drop anything. Only the `CREATE TABLE` needed the admin, once.

## Step 2: Write the answer you are willing to give

The custom API takes a role the caller names, looks up that role's stored vector, and asks MariaDB for the five nearest:

```yaml
http:
  uri: roles/similar
  method: get
  version: "1.0"

permission: [ admin ]

mcp:
  enabled: true
  mcp_roles: [ role-analyst ]

database:
  type: mariadb
  name: acme

logic:
  - sql: |
      SELECT t.title, t.department, t.people,
        ROUND(VEC_DISTANCE_COSINE(t.embedding, q.embedding), 4) AS distance
      FROM role_embedding t
      JOIN role_embedding q
        ON q.title = ?:title AND q.department = ?:department
      WHERE t.id <> q.id
      ORDER BY VEC_DISTANCE_COSINE(t.embedding, q.embedding)
      LIMIT 5
```

Two things to notice:

- **The caller sends words, never a vector.** `title` and `department` arrive as ordinary query parameters; the query finds the stored vector itself. The agent needs no embedding model, no vector, and no idea what a vector is.
- **No vector ever leaves the database.** The answer is titles, departments, head-counts and a distance each. Ask for a role that does not exist and the answer is an empty list, not an error.

As in the earlier posts: table locks do not apply to the SQL inside a custom API, so have someone review this query like any other code before publishing it.

## Step 3: Ask

The agent setup is the cloud post's, unchanged: MCP switched on for the space, a read-only token for `mcp:role-agent` with the single role `role-analyst`, valid one day, and Claude Code limited to two Minimal tools. [Choose the agent's roles with care](../minimal-on-mariadb/#choose-the-agents-roles-with-care), as before.

The picture at the top is the whole run.

**"Which roles at Acme are most similar to a Senior Engineer in Platform?"** One call to the custom API. The agent listed the five nearest roles with their distances, 0.18 to 0.29, and explained that a lower distance means more similar.

**"Show me the role_embedding table."** The agent tried the table:

```text
403 Forbidden: this table is locked for read for agents
```

We took no extra step to get that refusal. A table Minimal has just indexed is closed to agents until a person opens it, and we never opened this one. The vectors, like the salaries and the history before them, stay where they are; the agent gets the answer a person decided to publish. Both calls are in the activity log.

## Before you rely on it

- **Distances only compare within one model.** The 0.18 above is an all-MiniLM-L6-v2 cosine distance. Change the embedding model and every stored vector must be recomputed; old and new vectors do not mix.
- **The index has a known caveat.** [MDEV-38535](https://jira.mariadb.org/browse/MDEV-38535) notes the optimizer may skip a vector index for `ORDER BY ... LIMIT`. On our 70 rows, `EXPLAIN` showed the index used — but 70 rows is a demo, not a scale test, and we make no performance claim.
- **Someone has to make the vectors.** Plan for where embeddings are computed and how new rows get theirs; the database will not do it for you.

## What this run did not show

**Scale and quality.** 70 roles, one model, one query shape; the results looked right to us, and nobody measured recall. **A self-run MariaDB.** Our own server is 10.11, before vectors. **Other agents.** One client, one model, two questions, as before.

## Try it

- [Minimal for MySQL and MariaDB](https://littlebitlabs.com/products/minimal-core/mysql-mariadb)
- [Vectors](https://mariadb.com/kb/en/vectors/), in MariaDB's documentation
- [Custom APIs, in the Book of Minimal](https://littlebitlabs.com/docs/book-of-minimal/vol-2#ch-01-custom-api-and-definitions)
- [The cloud post](../cloud-mariadb/), with every step this one builds on, and [the table history demo](../mariadb-table-history/), the other MariaDB feature in this series

If something here does not match what you see, tell us: hello@littlebitlabs.com.
