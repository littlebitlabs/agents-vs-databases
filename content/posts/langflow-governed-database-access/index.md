---
title: "Give a Langflow flow database access without the keys"
description: "Connect Langflow to a real database through Minimal's governed MCP endpoint: the built-in MCP node, its two gaps, and a 110-line component that fixes both."
date: 2026-11-23
draft: false
tags: ["langflow", "mcp", "database access", "custom component"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Langflow, Minimal and Database boxes joined by arrows, under the post title"
  relative: true
---

In a visual builder like [Langflow](https://www.langflow.org), the flow is the app. Anyone who can edit the canvas can drag a node and wire it to your database, and whatever credential that node holds, the flow can use. This walkthrough connects Langflow to a database through [Minimal](https://littlebitlabs.com)'s governed MCP (Model Context Protocol) endpoint instead, so the permissions are enforced by the runtime and not by whoever drew the flow.

Tested on 2026-11-20 with Langflow 1.13.3 (Docker) against a local Minimal stack. Two routes are covered: Langflow's built-in MCP Tools component, which works but has two gaps, and a small custom component that closes both.

## The takeaway: with and without Minimal

> **Update, 5 December 2026.** On Pitstop 0.5.2 (Minimal 0.69.2) the built-in MCP Tools component in Langflow 1.13.3 works with only the `LB-Access-Token` header, so no hand-made session id is needed. Calls then share a "standing session" per identity, so use your own session if each flow needs a separate audit record. Array arguments such as `rows` still fail in the built-in component. The custom component's read and locked-table refusal still behave. The `auto_*` row tools are locked over MCP until you open a table.
>
> No model or agent node was run, and the UI screens were not tried.

| | Without Minimal | With Minimal |
| --- | --- | --- |
| **What the flow holds** | The database credential, sitting in a node | A Minimal access token (7 days by default) |
| **What limits it** | Whatever the flow's nodes do | Per-table permissions, checked by Minimal on every call |
| **Who can wire a node to the database** | Anyone who can edit the flow | Anyone — and the locked tables stay locked |
| **A delete on a locked table** | Runs, if the credential allows it | The node fails with Minimal's own 403 message |
| **A dead credential** | However your database reports it | A clear 401: "the configured credential was refused" |

**What Minimal adds:** it does not make the flow smarter. It makes the permissions real: they are enforced by the runtime, on every call, no matter who edits the flow.

## How it fits together

![Architecture: Langflow runs in Docker and calls Minimal on the host through host.docker.internal port 3046, after Langflow's SSRF protection allows that host; Minimal checks the token, session and per-table permissions before it reaches the database.](architecture.svg)

Langflow runs in a container and Minimal listens on `127.0.0.1` of the host, so Langflow reaches it through `host.docker.internal`. Langflow blocks private addresses for MCP URLs by default (SSRF protection, where SSRF is server-side request forgery), so that host has to be allowed with one environment variable. After that, every tool call goes through Minimal, which checks the token, the session and the per-table permissions before anything touches the database.

## Two routes to the same endpoint

![Two routes compared: the built-in MCP Tools node needs a hand-made session id pasted into its headers and fails on array arguments; the custom component opens the session itself, retries once when the session is lost, passes array arguments, and hands a 7-tool subset to an Agent node. Both routes end at Minimal, where a delete on a locked table is refused with a 403 either way.](two-routes.svg)

| Route | Fixes the session? | Array arguments | Notes |
| --- | --- | --- | --- |
| Built-in MCP Tools (tested) | No, paste one in by hand | **No** | Zero code; good error messages |
| Custom component (tested) | **Yes**, self-healing | Yes | One Python file; also gives agents a tool subset |
| HTTP request node | Possible | Yes | Hand-built JSON-RPC; no tool discovery |
| Sidecar shim | Yes | Yes | Works for every client; one more service |

The rest of this post walks through the two tested routes. Whichever you pick, the governance is the same: Minimal checks every call, and a refusal fails the node with a readable reason.

## What you get

- Langflow reading and writing your database through Minimal's governed MCP endpoint.
- Minimal's permissions enforced server-side; a refusal fails the node with Minimal's own message.
- A ~110-line custom component that opens the Minimal session itself and hands a small tool subset to an Agent node.

## Versions used

- **Langflow** 1.13.3, from the Docker image `langflowai/langflow:1.13.3` (it ships the `mcp` Python package 1.30.0).
- **Minimal** v0.62.13-2-g2b26815, as pinned by [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.2.2. The commands to start it are in [the LangGraph post](../langgraph-governed-database-access/#run-minimal-first); this post assumes it is running.

## Before you start

- **Docker** with Compose v2.
- **A running Minimal stack with MCP on** ([start it as shown here](../langgraph-governed-database-access/#run-minimal-first)). Check it:

  ```bash
  curl http://127.0.0.1:3046/minimal/mcp/ops/v1/health
  ```

  Expected: `{"listener":"mcp","status":"ok"}`.
- **An MCP token** (admin role; 7 days by default), created through Minimal's API with the server key. Keep it in an environment variable or a git-ignored `.env`, never in the flow:

  ```bash
  export MINIMAL_MCP_TOKEN=<your token>
  export MINIMAL_SESSION_ID=<id from the start_ai_session tool>   # built-in route only
  ```
- **A model key (optional).** Nothing below needs one. An Agent node needs one.

## 1. Run Langflow (pinned)

```yaml
# docker-compose.yml
services:
  langflow:
    image: langflowai/langflow:1.13.3
    ports: ["127.0.0.1:7870:7860"]
    environment:
      LANGFLOW_AUTO_LOGIN: "true"
      LANGFLOW_LOAD_FLOWS_PATH: /app/flows
      LANGFLOW_COMPONENTS_PATH: /app/custom_components
      MINIMAL_MCP_TOKEN: ${MINIMAL_MCP_TOKEN:-}
      # Langflow blocks private IPs for MCP URLs by default (SSRF protection).
      LANGFLOW_SSRF_ALLOWED_HOSTS: host.docker.internal
    extra_hosts: ["host.docker.internal:host-gateway"]
    volumes:
      - ./custom_components:/app/custom_components:ro
      - ./flows:/app/flows:ro
```

```bash
docker compose -p langflow-proto up -d
```

- The UI is at `http://127.0.0.1:7870`. Auto-login is on for local use.
- `LANGFLOW_SSRF_ALLOWED_HOSTS=host.docker.internal` is not optional. Without it, the tool listing fails with `SSRF Protection: Hostname host.docker.internal resolves to blocked IP address(es)`.
- Minimal listens on `127.0.0.1` only, so Langflow (in a container) uses **`http://host.docker.internal:3046/minimal/mcp/rpc/v1`**. A `127.0.0.1` URL would point at the Langflow container itself. You do not need to change Minimal's bind address.

## 2. Route A: the built-in MCP Tools component

In Langflow: **Settings → MCP Servers → Add** (or add an **MCP Tools** node and pick *Add MCP Server*):

- **Type:** Streamable HTTP
- **URL:** `http://host.docker.internal:3046/minimal/mcp/rpc/v1`
- **Headers:** `LB-Access-Token` = your token, `X-Session-Id` = your session id

The tool dropdown fills with **115 tools**. Pick one, fill the argument fields, run. Reads and filtered reads work, and failures are handled well: a refused call, a missing session or a wrong token each **fail the node** with the server's own message. That is better than Dify, which [marks a refused node as succeeded](../dify-governed-database-access/).

Two gaps, both confirmed in the test run:

1. **The session id is made outside Langflow.** Minimal wants an `X-Session-Id` header on every tool call, and the id comes from calling the `start_ai_session` tool once. The built-in node cannot do that step itself, so you paste in an id made out-of-band, shared by every flow that uses the server.
2. **Array arguments fail.** `auto_insert_rows` takes `rows`, an array of objects. The built-in node collapses that field into a single dict, and Minimal answers: `Parameter 'rows' expects array (list) but received dict`. Reads are fine; writes that take lists are not.

We drove this component through Langflow's REST API by script, so every result above is repeatable; we did not click through the UI itself (same endpoints, not the same mouse).

## 3. Route B: a custom component with automatic sessions

One Python file (~110 lines, `httpx` only, which Langflow already ships) adds two nodes under a **minimal** category. The compose file above loads it through `LANGFLOW_COMPONENTS_PATH`.

- **Minimal Tool Call**: runs one tool with JSON arguments and outputs `Data`. It opens the Minimal session on first use, opens a new one and retries once if Minimal says `session not found`, and raises on an MCP `isError` result so a refusal fails the node.
- **Minimal Tools**: hands a named subset of Minimal's tools (default 7) to an Agent node, with each tool's JSON Schema taken straight from Minimal.

Use it:

1. Export the token before `docker compose up` (compose passes `MINIMAL_MCP_TOKEN` to the container), or paste it into the node's *Access Token* field.
2. Open the ready-made flow **Minimal demo** and press run. Expected output: `[{"type":"pg","schema":"<your db>"}]`.
3. Change *Tool* and *Arguments (JSON)*, for example `auto_read_rows` with:

   ```json
   {"type": "pg", "schema": "<your db>", "table": "employees",
    "page_size": 3, "page_number": 0, "query": {"department": "eq.Sales"}}
   ```

The component code and the demo flow are in the example repo (link coming).

## The run, step by step

{{< carousel label="The test run, step by step (illustrations built from the real run's expected output)" >}}
{{< slide src="slide-1-connect.svg" title="1. Connect" alt="Terminal card: the SSRF block, the one-line fix, and 115 tools listed with two headers" >}}
The first error is the SSRF block. One environment variable allows `host.docker.internal`, and the built-in node lists 115 tools with two static headers.
{{< /slide >}}
{{< slide src="slide-2-array.svg" title="2. The array gap" alt="Terminal card: a filtered read passes, then auto_insert_rows fails because the rows parameter arrived as a dict instead of an array" >}}
Route A reads fine, filter included. The write fails: the built-in node turns the `rows` array into a dict, and Minimal says so.
{{< /slide >}}
{{< slide src="slide-3-custom.svg" title="3. The custom component" alt="Terminal card: the custom component opens the session itself and the same array write returns rows_affected 1" >}}
Route B opens the session itself. The same array write now passes: `rows_affected: 1`.
{{< /slide >}}
{{< slide src="slide-4-selfheal.svg" title="4. Self-heal and subset" alt="Terminal card: a lost session is replaced automatically, and the 7-tool subset costs 4.9k tokens instead of 61k" >}}
Kill the session and the component opens a new one and retries, once. The agent subset is 7 tools at about 4.9k tokens; all 115 would be about 61k.
{{< /slide >}}
{{< slide src="slide-5-refuse.svg" title="5. Refuse" alt="Terminal card: a delete on a locked table fails the node with Minimal's 403 message, and a wrong token gives a clear 401" >}}
A delete on a locked table **fails the node** with Minimal's 403 message, on both routes. A wrong token is a clear 401: "the configured credential was refused".
{{< /slide >}}
{{< /carousel >}}

## What you should see

| Step | Expected |
| --- | --- |
| Add server / load component | 115 tools (route A); 7 in the subset (route B) |
| `meta_list_databases` | `[{"type":"pg","schema":"…"}]` |
| `auto_read_rows` with a filter | Only the matching rows |
| `auto_insert_rows` | Route B: `{"rows_affected": 1}`. Route A: fails, see gotchas |
| `auto_delete_rows` on a locked table | Node **fails** with `MCP tool 'auto_delete_rows' failed: … 403 … insufficient permissions` |
| Missing `X-Session-Id` (route A, older builds) | Node fails with "Initiate a session first -- call the start_ai_session tool" |
| Wrong token | Tool listing fails with `rejected the request with HTTP 401: the configured credential was refused` |

## Gotchas

- **Array arguments break route A.** Use route B, or let an Agent supply the arguments (untested, see below).
- **Server names cache credentials.** Langflow caches MCP clients and tool lists per server name. Changing a token under the same name can silently keep using the old one, so a stale-credential bug looks like "it still works". Use a new server name, or restart Langflow.
- **`/run` needs an API key** even with auto-login on (`POST /api/v1/api_key/`).
- **Token lifetime:** 7 days by default, then every flow using it fails with the 401 message above.
- **A shared sample database name can hide tables.** A fresh organisation saw `[]` from `meta_list_tables` on a shared sample database; a database with its own name (we used `lfsampledb`) worked. Possibly a Minimal discovery issue; not investigated further.
- **Tool count:** 115 tools is about 61k tokens of context; the 7-tool subset is about 4.9k. Never bind all of them to an agent.
- **First start is slow:** Langflow downloads dependencies for its default stdio MCP servers, so listing servers with tool counts can take over a minute.

## What we did not test

- **A real model choosing the tools.** No model key was configured, so there was no Agent run: the tools were called through flow nodes and directly. This proves the tool path and the governance, not the model's tool selection.
- **Array arguments through an Agent.** An agent supplying the arguments may sidestep the route A array gap; untested.
- **The UI click path.** Settings → MCP Servers was driven through Langflow's REST API by script, not clicked.
- **Non-admin roles.** Only an `admin` token could open a session in the LangGraph test; we did not retest other roles here.
- **Token or session expiry in the middle of a run.**

## Next

More in this series: [LangGraph](../langgraph-governed-database-access/), [Dify](../dify-governed-database-access/), [Google ADK](../adk-governed-database-access/), [prompt injection with ADK](../adk-injection-gauntlet/), [a multi-agent revenue war room](../adk-revenue-war-room/), [Ticketstorm on Dify](../dify-ticketstorm/), [Forkful insights on Dify](../dify-forkful-insights/) and [CrewAI](../crewai-governed-database-access/). There is also [a stick-figure version of this post](../langflow-stick-figures/).
