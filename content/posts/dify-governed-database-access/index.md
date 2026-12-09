---
title: "Give a Dify workflow database access without the keys"
description: "Connect Dify to a real database through Minimal's governed MCP server, then watch a chatflow build a role-checked backend on it. Tested on Dify 1.20.0."
date: 2026-11-23
draft: false
tags: ["dify", "mcp", "database access", "self-hosted"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Dify, Minimal and Database boxes joined by arrows, under the post title"
  relative: true
---

[Dify](https://dify.ai) makes it easy to wire tools into a workflow. Every tool node that touches your database is also a hand on your data. This walkthrough connects Dify Community Edition to a database through [Minimal](https://littlebitlabs.com)'s governed MCP server, so the permissions are enforced by the runtime and not by whatever the workflow or prompt says.

First tested on 2026-11-20; the tool-node steps and the backend chatflow were run again on 2026-12-05, with Dify Community Edition 1.20.0 against a local Minimal stack. Versions are pinned, and the failure cases are covered because Dify shows some of them in surprising ways.

{{< video id="Ae6SVb6ey_s" title="Demo film: describe an app, get a governed backend" >}}

## The takeaway: with and without Minimal

> **Retested 5 December 2026** on Minimal 0.69.2 (minimal-setup 0.3.0). The tool-node steps are updated to match. They were run by script: the UI was not clicked. The chatflow in the last section needed one change to its Govern prompt on this version; after it, the customer-role checks passed. The film and screenshots are from the older build. For your own tables: the `auto_*` row tools answer 403 over MCP until you open the table (permission template plus unlock).

| | Without Minimal | With Minimal |
| --- | --- | --- |
| **What the app holds** | The database credential | A Minimal token (a session id is optional) |
| **What limits it** | Only the workflow logic | Per-table permissions, checked by Minimal on every call |
| **A delete on a locked table** | Runs, if the credential allows it | Refused with a 403 and the table is untouched |
| **What you must add** | Your own guard rails | One check in the workflow, because Dify shows the refused node as succeeded |

**What Minimal adds:** it does not make the model smarter. It makes the permissions real: they are enforced by the runtime, on every call, the same way whichever agent framework you use.


## How it fits together

![Architecture: a Dify app inside Docker calls Minimal on the host through Dify's SSRF proxy at host.docker.internal port 3046, sending an access token and an optional session id; Minimal checks permissions before it reaches the database.](architecture.svg)

Dify runs in containers and Minimal listens on `127.0.0.1` of the host, so there are two things to set up that a plain "add a tool" tutorial skips. The containers reach the host through `host.docker.internal`, and Dify's SSRF proxy has to be told that this private address is allowed.

## What changes with Minimal

Take one request, a delete on a table that should be locked, and send it down both paths.

![Side-by-side: without Minimal the Dify app holds a database credential and the delete runs if that credential allows it; with Minimal the app holds a 7-day token, per-table permissions refuse the delete with a 403, and the database is untouched.](with-without-minimal.svg)

- **Without Minimal**, the only thing between the workflow and the delete is the workflow itself. If the database credential allows the delete, it runs.
- **With Minimal**, the permission lives in the runtime. A locked table returns a 403 and the database is never touched. One Dify quirk to plan for: the node reports success, so the workflow has to check the output (more on that below).

## What you get

- Dify reading and writing your database through Minimal's governed MCP endpoint.
- Minimal's permissions enforced server-side, whatever the Dify app does.

## Versions used

- **Minimal** 0.69.2, with Relay 0.2.4, as pinned by [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.3.0. Steps 1 to 5 and the chatflow's checks were run on this. The chatflow screenshots come from v0.62.13-2-g2b26815 (minimal-setup 0.2.2).
- **Pitstop** is the self-hosted Minimal bundle with a sign-in service and an API gateway in front: [minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop). We did not test this walkthrough against Pitstop.

## Run Minimal first

You need Docker with Compose v2, `python3`, `openssl` and a Minimal license. The license is self-service: sign in to the [license portal](https://license.littlebitlabs.com) and download your two files (`minimal-license-<slug>.json` and `minimal-license-secret-<slug>.json`). Before the first start, add your machine's public address under **Relay access** in the portal. Without it, Relay exits with a 403 and nothing becomes ready:

```bash
curl -4 -s https://checkip.amazonaws.com
```

Then, from the [minimal-setup](https://github.com/littlebitlabs/minimal-setup) quick start:

```bash
git clone https://github.com/littlebitlabs/minimal-setup.git
cd minimal-setup/compose

./setup.sh <slug> /path/to/minimal-license-<slug>.json \
  /path/to/minimal-license-secret-<slug>.json
./fetch-binaries.sh      # Minimal, Relay, schema: each checked against a pinned SHA-256
docker compose up -d --build

curl http://127.0.0.1:3045/minimal/proof/v1/ping      # expect: "message":"pong"
```

That `pong` is Minimal running on your machine, with the API on `127.0.0.1:3045` and the MCP server on `127.0.0.1:3046`. Nothing is exposed beyond loopback.

**Keep it that way.** Minimal trusts the headers that say who is calling (`X-User-Id`, `X-User-Roles`), so whoever can reach port 3045 can be anyone. Before others can reach it, put [a gateway](../auth-stack-gateway/) in front.

## Before you start

- **Docker** with Compose v2.
- **A running Minimal stack with MCP on** (start it as shown above). Check it:

  ```bash
  curl http://127.0.0.1:3046/minimal/mcp/ops/v1/health
  ```
- **An MCP token**, created outside Dify through Minimal's API (7 days in this demo). Set `expires_in_days` on your own tokens: without it, a token on this setup never expires. Treat it as a secret.
- **A session id (optional).** Without it, calls run under a "standing session" that agents using the same identity share. For a separate audit record, call the `start_ai_session` tool once and use that id.
- **A model key (optional).** The demo workflow in steps 1 to 5 has no LLM node, so it runs without one. Agents and LLM nodes need a key, as in the last section.

## 1. Run Dify (pinned)

```bash
curl -sL https://github.com/langgenius/dify/archive/refs/tags/1.20.0.tar.gz \
  | tar xz --strip-components=2 dify-1.20.0/docker
cp .env.example .env
```

Add this to `.env` (pick free ports if these are taken):

```
EXPOSE_NGINX_PORT=8480
EXPOSE_NGINX_SSL_PORT=8443
NGINX_PORT=8480
NGINX_SSL_PORT=8443
SSRF_PROXY_ALLOW_PRIVATE_IPS=192.168.65.254/32
```

```bash
docker compose -p dify-proto up -d
```

- The UI is at `http://127.0.0.1:8480`. Create the local admin on your first visit.
- If Docker reports `all predefined address pools have been fully subnetted`, add a compose override that gives Dify's networks explicit subnets.
- `local_sandbox` and `agent_backend` may crash-loop on a missing `SHELLCTL_AUTH_TOKEN`. They are not needed here.

## 2. Let Dify reach Minimal

- Minimal listens on `127.0.0.1` only and Dify runs in containers, so use **`host.docker.internal`**: `http://host.docker.internal:3046/minimal/mcp/rpc/v1`.
- A `127.0.0.1` URL points at the Dify container itself and fails.
- Dify's MCP client goes through its SSRF proxy, which blocks private addresses with a **403**. The `SSRF_PROXY_ALLOW_PRIVATE_IPS` line above allows the Docker Desktop host gateway only. Use your own host address if you are not on Docker Desktop for Mac.
- You do not need to change Minimal's bind address.

## 3. Add Minimal as an MCP server

In Dify, go to **Tools → MCP → Add MCP Server** and fill in:

- **Server URL:** `http://host.docker.internal:3046/minimal/mcp/rpc/v1`
- **Name / identifier:** `minimal`
- **Custom headers:**
  - `LB-Access-Token`: your token
  - `X-Session-Id`: your session id (optional)

Save. Dify connects, imports the tool list and shows **116 tools**. Paste the values in the UI and don't commit them.

## 4. Build a workflow with tool nodes

Add Minimal tools as tool nodes (no LLM needed):

1. `meta_list_databases`
2. `meta_list_tables` (type `pg`, your schema)
3. `auto_read_rows` (your table, page size 3)
4. A **Code node** that outputs `rows` as `array[object]`, then `auto_insert_rows` taking that variable. A constant array is sent as a string and rejected by Minimal's schema check.
5. A call that should be refused, such as `auto_delete_rows` on a locked table.

The workflow file and scripts are in the example repo (link coming). Replace `{{MINIMAL_PROVIDER_ID}}` in the workflow file with the id of your imported server.

## 5. Run it

Use Dify's **Run** on the draft workflow, or the example scripts:

```bash
python3 -I scripts/build_app.py            # writes and imports the workflow
python3 -I scripts/run_app.py <app_id>     # runs the draft, prints each node result
```

## What you should see

| Step | Expected |
| --- | --- |
| Add server | 116 tools imported |
| List databases and tables, read rows | Rows from your table |
| Insert | `rows_affected: 1` |
| Delete on a locked table, or a wrong-role call | Node shows **succeeded**, with a 403 in the text output: "this table is locked for delete for every caller" for a locked table, "insufficient permissions" for a wrong role |

That last row surprises people, so it gets its own diagram.

## Refusals look like success

Dify does not turn an MCP error into a failed node. A refused call comes back as a node that succeeded, with the 403 in its text. Add an if/else node that checks the output, and branch on it.

![Flow: a tool node calls Minimal; Minimal returns a 403; Dify marks the node succeeded with the 403 only in the text; an if/else node that checks the output sends the workflow to a Refused branch or a Continue branch.](refusal-flow.svg)

Here is what Dify shows for each failure:

| Case | Dify shows |
| --- | --- |
| Wrong or expired token | A misleading "Failed to discover OAuth metadata"; the node fails |
| Wrong session id | Node "succeeded", error only in the text output |
| Permission refusal (403) | Node "succeeded", 403 text in the output |
| Private IP blocked | "Failed to connect ... 403 Forbidden" |

## Gotchas

- **Misleading 401:** an expired token shows "Failed to discover OAuth metadata". Re-mint the token and edit the server headers.
- **Wrong session id:** the node "succeeds" with an error message in the text. Re-create the session and update the header, or remove it.
- **Pass `query` filters as a JSON string.** Given as an object, the filter was dropped without an error and the read came back unfiltered; an update sent that way was refused as a blanket update. Seen in an imported workflow; not checked on the older build.
- **A 403 from the SSRF proxy** means the allowlist line is missing.
- **Token lifetime:** 7 days in this demo, then every app using the server breaks.
- **Tool count:** 116 tools is about 66k tokens. Give an agent a small, hand-picked set (about 3.6k tokens for six, measured on the older build).
- Re-importing the tool list can break existing apps.

## Going further: describe an app, get a governed backend

The tool-node workflow proves the connection. The more interesting test was an agent doing the work. One Dify chatflow took the prompt "A DoorDash-style food delivery backend", planned it, paused for approval, then built it on an empty Postgres database through Minimal's MCP tools only: tables, seed data, permissions, a custom API, and a check run as the customer role. It ran from Dify's own preview chat, in under three minutes after the approval.

Each stage's agent was given 4 to 6 tools, not the whole list.

{{< carousel label="The backend-builder chatflow, step by step" ratio="1380 / 862" >}}
{{< slide src="shot-1-plan-approve.jpg" title="1. Plan, then pause" alt="Dify preview chat showing the plan and a message asking the user to reply approve" >}}
The chatflow writes a short plan first (three tables, roles, one custom API, three checks) and stops. Nothing is built until you reply `approve`.
{{< /slide >}}
{{< slide src="shot-2-stages.jpg" title="2. Four stages build it" alt="Dify canvas with the model, govern, logic and verify stages running, and the chat showing the lock mask applied" >}}
Model creates the tables and seed data. Govern sets the permissions. Logic registers a custom API. Verify checks everything as the customer role. On Minimal 0.69.2, Govern also unlocks table read on the two public tables, because new tables start read-locked.
{{< /slide >}}
{{< slide src="shot-3-governance.jpg" title="3. Minimal holds the rules" alt="Minimal Studio table governance page listing three tables with the food-public-read and food-private templates and their locks" >}}
The agent set the permissions through MCP. The restaurants and menu tables follow a public-read template, and the orders table follows a private one.
{{< /slide >}}
{{< slide src="shot-4-custom-api.jpg" title="4. The server prices the order" alt="Minimal Studio custom API test showing a 201 response in 13 milliseconds with a total of 2800 cents" >}}
Customers cannot write to the orders table directly. They call a custom API that checks the restaurant is open and computes the total on the server. This live call returns `201` in 13 ms with `total_cents: 2800`.
{{< /slide >}}
{{< slide src="shot-5-verdict.jpg" title="5. Verified as the customer" alt="Dify chat showing the verifier's verdict: browsing works, direct order access is refused, and the order for a closed restaurant created nothing" >}}
The verifier ran as the `customer` role. Browsing works, a direct insert into `orders` is refused, and an order for a closed restaurant creates no row. It also flagged that the refusal comes back as an empty response, not an error.
{{< /slide >}}
{{< /carousel >}}

An independent check afterwards (a script, not the model) found 3 restaurants, 6 menu items and 1 order, and confirmed that the customer role is refused a direct read or insert on `orders`.

On 5 December, with the changed prompt, the customer-role checks passed on 0.69.2: 3 restaurants and 6 items could be read, a direct insert into `orders` was refused with a 403, an order came to 2800 cents, the closed restaurant created no row, and `orders` could not be read.

One detail worth copying: the database password never reaches the model. A Code node adds it from a Dify secret when the custom API is registered, so the model only writes the SQL.

## What we did not test, and the limits

- **The tool-node workflow in steps 1 to 5 has no LLM.** The chatflow in the last section used Claude Sonnet 5.5 agents.
- **The retest setup differed a little.** It used another SSL port, set Dify's network subnets, swapped one init image and left `agent_backend` and `local_sandbox` off.
- **Not re-run on 5 December:** the private-IP block row and clicks in the UI. The chatflow screenshots were not retaken.
- **Session expiry mid-run** was not observed. The shared 7-day token had already expired when we looked.
- **Setup outside the chat:** the organisation, project, space, MCP switch and tokens came from a one-time provisioning step. That cannot be done over MCP.
- **Schema changes need a grant.** `ddl_execute_run` is refused until a provisioning caller grants schema roles, which also cannot be granted over MCP. "Empty database" here means an empty database in a project that was registered first.
- **No front end was built** by the chatflow. The result is the governed backend: tables, role rules and a custom API.
- **Closed-restaurant orders return an empty response**, not an error. Add a guard step if you build on this.
- **A separate audit record still means pasting a session id by hand,** because Dify cannot create one itself.

## Stop

```bash
docker compose -p dify-proto down      # add -v to delete data
```

## Next

Two more Dify stories: [Ticketstorm](../dify-ticketstorm/) and [Forkful insights](../dify-forkful-insights/). Also in this series: [LangGraph](../langgraph-governed-database-access/), [Google ADK](../adk-governed-database-access/), [CrewAI](../crewai-governed-database-access/), [Langflow](../langflow-governed-database-access/), [prompt injection with ADK](../adk-injection-gauntlet/) and [a multi-agent revenue war room](../adk-revenue-war-room/).
