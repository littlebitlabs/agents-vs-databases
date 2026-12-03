---
title: "What an agent passes through before it touches your data"
description: "In Minimal every call is checked in a fixed order — first the lock, then the role, then the rows. What that order means for agents, tokens and sessions, and how to run it yourself."
date: 2026-11-23
draft: false
tags: ["mcp", "agents", "database access", "security", "audit"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
---

The framework posts in this series (LangGraph, Dify, CrewAI, ADK, Langflow) all end at the same place: the agent tries something it should not, and the runtime refuses with a `403`. This post is about what produces that refusal — the fixed sequence every call passes through in [Minimal](https://littlebitlabs.com), whoever or whatever is calling. The film is just over three minutes and ends with the commands to run the whole thing yourself.

{{< video id="TODO" title="What an agent passes through before it touches your data" >}}

## The takeaway

| Question | Where it is answered | When |
| --- | --- | --- |
| Is this operation open at all? | **The lock** — table governance, per operation, per channel | First, before anything else |
| May this caller do it? | **The role** — the table's permission template, against the token | Second |
| Which rows are theirs? | **The rows** — row-level security bound to the caller's identity | Third |
| What happened? | **The audit record** — every call, under the agent's session | Always |

**Why the order matters:** a lock beats a role. If deletes are locked on a table, no role — however generous — gets a delete through, and no prompt can talk the runtime into it. Governance mistakes fail closed.

## Where the checks have to sit

The film opens with an argument before it shows a mechanism. Models, agent frameworks and orchestration are commoditizing; what does not commoditize is that **every agent still has to touch real data in an existing database**. Callers arrive over three channels — direct, through an agent using MCP, or machine to machine — and every one of those calls crosses the layer in front of the data. That layer is the choke point, so the checks belong there: not in each app, not in each framework, and not in the prompt.

Minimal is that layer: REST and MCP endpoints served from a database schema, across fifteen databases, with MCP as another door into the same governed surface — not a separate policy regime.

![Architecture: an agent's MCP call enters Minimal and passes three gates in order — the table lock, the role template, the row binding — before the query reaches the database; a refusal at any gate returns 403 and still lands in the audit record.](architecture.svg)

## The shape of the surface

Two structural facts the rest hangs on:

- **One hierarchy: organization → project → space → table.** A space is dev, staging or prod; permissions and endpoints live inside that structure, so "the same API in staging and prod with different rules" is a configuration fact, not a deployment convention.
- **Two ways to define endpoints.** The **Auto API** is zero-code create, read, update and delete straight from the schema — with paging mandatory and page size capped at 100, so an agent cannot accidentally slurp a table through one call. A **Custom API** is your own logic, defined as YAML steps, for the transitions that are genuinely yours. Both sit behind the same checks; the [Ticketstorm flash sale](../dify-ticketstorm/) is one Custom API doing an entire backend.

## Lock, then role, then rows

- **The lock** is a per-table, per-operation, per-channel switch, checked before anyone asks who is calling. A table can be open to your app over REST and locked to agents over MCP — the [War Room demo](../adk-revenue-war-room/) uses exactly that split. And because the lock is checked first, a "compromised agent" that skips model judgment entirely and fires the malicious calls directly still comes back all-403s — that experiment is the [Injection Gauntlet post](../adk-injection-gauntlet/).
- **The role** comes from the caller's token. Tokens are minted by someone, and **a token can carry at most the roles its minter holds** — the film shows a token that simply cannot carry Role E, because the minter lacks it. An agent holding a read-only token is read-only no matter what its prompt says; the prompt is not in the loop.
- **The rows** are row-level security: a column bound to the caller's identity, so two callers with the same role read different rows from the same table. Same GET, different answer — correct behaviour, not a cache bug.

One more property worth knowing before an audit asks: **a hidden table looks identical to a missing one.** A caller who may not see a table cannot distinguish "locked away" from "does not exist".

## What this means for an agent specifically

- **Agents must open a session first.** Every MCP call carries its session id, and every call the agent makes is recorded under that session — so "what did the agent do last Tuesday" is a query, not a reconstruction.
- **Refusals are information.** A `403` names the role it judged. In our showcase runs the model read the refusal and explained it to the user rather than retrying blindly.
- **Governance is a property of the layer, not of each endpoint.** Adding a table or an endpoint does not add a new place where policy can be wrong.

## The film, frame by frame

{{< carousel label="The check order, frame by frame" ratio="1920 / 1080" >}}
{{< slide src="shot-1-channels.jpg" title="1. Three channels, one choke point" alt="Diagram of three caller channels — direct, agent via MCP, machine to machine — converging on a Minimal box" >}}
Callers arrive over three channels. Every call crosses the layer in front of the data, so the checks belong in that layer.
{{< /slide >}}
{{< slide src="shot-2-one-layer.jpg" title="2. One layer in front of your database" alt="The three channels flowing through Minimal into a box labelled your database, captioned one layer in front of your database" >}}
Minimal sits in front of the database; MCP is another door to the same governed layer, not a separate policy regime.
{{< /slide >}}
{{< slide src="shot-3-two-ways.jpg" title="3. Two ways to define endpoints" alt="Two cards: Auto API with zero-code CRUD, mandatory paging and a page cap of 100, and Custom API defined as YAML steps" >}}
Auto API: zero-code create, read, update, delete, paging mandatory, page size capped at 100. Custom API: your own logic as YAML steps. Same checks on both.
{{< /slide >}}
{{< slide src="shot-4-order.jpg" title="4. Every call, in this order" alt="Three boxes in sequence — lock checked first, role checked second, rows checked third — with a note that a hidden table looks identical to a missing one" >}}
Lock, then role, then rows. A hidden table looks identical to a missing one, and permissions are set per table, per channel.
{{< /slide >}}
{{< slide src="shot-5-token.jpg" title="5. A token cannot exceed its minter" alt="A minted-by row of roles above an access token carrying a subset of them, with a role the minter lacks excluded" >}}
Tokens are minted by someone who holds roles, and carry at most those roles. The agent's ceiling is set at mint time, not in the prompt.
{{< /slide >}}
{{< slide src="shot-6-session.jpg" title="6. The session" alt="A card showing open a session followed by list tables, read rows and update a row, each marked recorded" >}}
Agents open a session first; every call they make is recorded under it. The audit trail is per-agent-session by construction.
{{< /slide >}}
{{< slide src="shot-7-in-short.jpg" title="7. The argument, in short" alt="Summary card: an agent that goes through Minimal passes one layer before it touches a table, with the session, check order and per-table per-channel bullets" >}}
One layer, one order, one audit trail. Governance is a property of the layer, not of each endpoint.
{{< /slide >}}
{{< slide src="shot-8-before-you-start.jpg" title="8. What the setup guide asks for" alt="Checklist: Docker with Compose v2 plus python3 and openssl, a self-service Minimal license, and your machine's address on the Relay access list" >}}
Before you start: Docker with Compose v2, Python 3 and OpenSSL, a self-service license, and your machine's address on the Relay access list.
{{< /slide >}}
{{< slide src="shot-9-five-commands.jpg" title="9. Five commands" alt="Terminal card listing the five setup commands: clone, run setup with license files, fetch binaries, start the containers, ping the API" >}}
Clone, setup with your license files, fetch the binaries, start the containers, ping. The guide says about ten minutes.
{{< /slide >}}
{{< /carousel >}}

## Run it yourself

The film ends with the setup guide, and it is genuinely the whole thing: Docker with Compose v2, Python 3 and OpenSSL, a self-service license, your machine's address on the Relay access list, then five commands — clone [minimal-setup](https://github.com/littlebitlabs/minimal-setup), run setup with your license files, fetch the binaries, start the containers, ping the local API. The write-up is [here](../minimal-setup-quick-start/).

## Caveats

- The film is an explainer, not a recorded test run: it illustrates the documented check order with motion graphics (two cards are marked "illustrative example" on screen) rather than capturing live responses. The series' framework posts are where the same claims are exercised against real stacks, limits listed.
- One nuance from the live captures elsewhere in this library: audit rows are written for calls from *known* callers; a call with no identity or a malformed token is rejected before it gets a row. "Every call leaves a row" has that boundary.
- "Fifteen databases" is the film's claim; the ClickHouse films from the same batch say "14 databases today" on their end cards. The honest reading: the count moves, check the site.
- The film is unpublished (placeholder embed above) and its narration has not yet had a human listen.

## Next

The problem this order exists to solve is told in 70 seconds in [Adding one endpoint: a brief tragedy](../adding-one-endpoint-a-brief-tragedy/). The same gates running live against a cloud database: [Lock a ClickHouse table, watch the 403](../minimal-on-clickhouse-cloud/). The architectural argument for checks-on-the-path: [A control plane for data access](../a-control-plane-for-data-access/).
