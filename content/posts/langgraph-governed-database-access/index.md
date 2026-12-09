---
title: "Give a LangGraph agent database access without the keys"
description: "Connect a LangGraph agent to a real database through Minimal's governed MCP endpoint, with human approval before every write and readable refusals."
date: 2026-11-22
draft: false
tags: ["langgraph", "mcp", "database access", "human-in-the-loop"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Agent, Minimal and Database boxes joined by arrows, under the post title"
  relative: true
---

An agent that can query your database is useful. An agent that can write to it, with credentials you handed over, is a risk. This walkthrough shows a middle path: a [LangGraph](https://langchain-ai.github.io/langgraph/) agent that reads and writes a database through [Minimal](https://littlebitlabs.com)'s governed MCP endpoint, where permissions are enforced by the runtime and not by the prompt.

First tested on 2026-11-20 and retested on 2026-12-05, against a local Minimal stack. Everything below is pinned and reproducible.

## The takeaway: with and without Minimal

> **Retested 5 December 2026** on Minimal 0.69.2 (minimal-setup 0.3.0). The steps below are updated to match. For your own tables: the `auto_*` row tools answer 403 over MCP until you open the table (permission template plus unlock).

| | Without Minimal | With Minimal |
| --- | --- | --- |
| **What the agent holds** | The database credential | A Minimal access token (7 days in this demo) |
| **What limits it** | The prompt and your graph logic | Per-table permissions, checked by Minimal on every call |
| **A write** | Pauses for a human only if you build that | LangGraph still pauses for a human, and Minimal checks the table after the yes |
| **A delete on a locked table** | Runs, if the credential allows it | Refused with a 403 that the model can read; the graph keeps running |

**What Minimal adds:** it does not make the model smarter. It makes the permissions real: they are enforced by the runtime, on every call, the same way whichever agent framework you use.


## How it fits together

![Architecture: agent frameworks such as LangGraph, CrewAI, Google ADK, Dify and Langflow connect over MCP or REST to Minimal, which checks the token, session and per-table permissions before reaching the databases.](architecture.svg)

The agent framework only ever talks to Minimal. Minimal checks the access token, the session and the per-table permissions, and only then reaches the database. The same setup works for any framework that speaks MCP or REST, which is why this series repeats it for five of them.

## What changes with Minimal

Take one request, "delete the Sales rows", and send it down both paths.

![Side-by-side: without Minimal the agent holds a database credential and the delete runs if that credential allows it; with Minimal the agent holds a 7-day token, per-table permissions refuse the delete with a readable 403, and the database is untouched.](with-without-minimal.svg)

- **Without Minimal**, the only thing between the agent and the delete is the prompt. If the database credential allows the delete, it runs.
- **With Minimal**, the permission lives in the runtime. A locked table returns a 403 that the agent can read, and the database is never touched.

## What you get

- A LangGraph agent that reads and writes your database through Minimal's governed MCP endpoint.
- A human-approval pause before every write.
- Refusals from Minimal's permissions that the agent can read and react to.

## Versions used

- **Minimal** 0.69.2, with Relay 0.2.4, as pinned by [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.3.0. This is the stack every step below ran on.
- **Pitstop** is the self-hosted Minimal bundle with a sign-in service and an API gateway in front: [minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop). We also ran a read-only check of the same static-header connection through a Pitstop 0.4.0 gateway, and it worked the same way. The data-read step there needed a table unlock, so the walkthrough runs on the plain minimal-setup stack.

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

- **Python 3.12+** (tested on 3.14) and Docker.
- **A running Minimal stack with MCP on** (start it as shown above). MCP listens on `127.0.0.1:3046`. Check it:

  ```bash
  curl http://127.0.0.1:3046/minimal/mcp/ops/v1/health
  ```

  Expected: `{"listener":"mcp","status":"ok"}`.
- **An MCP token.** Create it through the Minimal API. In this demo it lasts 7 days. Set `expires_in_days` on your own tokens: without it, a token on this setup never expires. Keep it in an environment variable or a git-ignored file, never in code:

  ```bash
  export MINIMAL_MCP_TOKEN=<your token>
  ```
- **A model key (optional).** Without one, the script uses a scripted stand-in for the model. That proves the tool path, not the model's tool choice.

## 1. Install (pinned versions)

```bash
python3 -m venv .venv
.venv/bin/pip install langgraph==1.2.24 langchain-mcp-adapters==0.3.2 langchain-anthropic==1.7.12 mcp==1.30.0
```

## 2. Connect and list tools

```python
from langchain_mcp_adapters.client import MultiServerMCPClient

URL = "http://127.0.0.1:3046/minimal/mcp/rpc/v1"
client = MultiServerMCPClient({"minimal": {
    "transport": "streamable_http", "url": URL,
    "headers": {"LB-Access-Token": TOKEN},
}})
tools = await client.get_tools()      # 116 tools
```

- Auth is one header, `LB-Access-Token`.
- A wrong or expired token fails with a 401. The adapter wraps it in an `ExceptionGroup` and hides the server's message, so check the token first.

## 3. Name the session (optional)

You can skip this step. Without it, calls run under a "standing session" that agents using the same identity share. Open your own session when each run needs its own audit record. The id goes in an `X-Session-Id` header and comes from a tool call. There are two ways to handle it, about 10 lines either way.

**A. Two clients**

```python
boot = {t.name: t for t in await client.get_tools()}
sid = json.loads(await boot["start_ai_session"].ainvoke(
    {"name": "langgraph agent", "context": "demo"}))["session_id"]
# new client that now carries the session header
client2 = MultiServerMCPClient({"minimal": {"transport": "streamable_http", "url": URL,
    "headers": {"LB-Access-Token": TOKEN, "X-Session-Id": sid}}})
tools = await client2.get_tools()
```

**B. One client plus an interceptor**

```python
async def inject(request, handler):
    if request.name != "start_ai_session":
        request = request.override(headers={**(request.headers or {}), "X-Session-Id": sid})
    return await handler(request)
client.tool_interceptors.append(inject)
```

An `admin` or `power` token can start a session. A `viewer` token is refused with "does not hold a role permitted to write sessions".

## 4. Pick a small tool set

116 tools is about 64k tokens of context. Bind only what the agent needs (a 7-tool subset is about 6.6k):

```python
SUBSET = {"meta_list_databases", "meta_list_tables", "meta_describe_table",
          "auto_read_rows", "auto_insert_rows", "auto_update_rows", "auto_delete_rows", "ping"}
tools = [t for t in tools if t.name in SUBSET]
```

## 5. Add governance in the loop

![Flow diagram: the agent picks a tool; reads go straight to the ToolNode; writes pause for human approval, where approve continues and reject returns to the agent with nothing written; Minimal checks permissions before the database; the result or a 403 refusal returns to the agent.](governance-loop.svg)

- Graph shape: `agent → (write? approve[interrupt]) → tools → agent … → END`.
- Use `ToolNode(tools, handle_tool_errors=True)` so a 403 reaches the model as a readable message instead of crashing the graph.
- Use LangGraph's `interrupt` before any write tool (`auto_insert_rows`, `auto_update_rows`, `auto_delete_rows`). Resume with `Command(resume="approve")` or `"reject"`.

## 6. Run the demo

```bash
.venv/bin/python t1_connect.py        # 116 tools, start_ai_session, static session header
.venv/bin/python agent.py             # list, filtered read, approved write, refused delete
.venv/bin/python agent.py --reject    # human rejects the write at the interrupt
.venv/bin/python probes.py            # interceptor, role/token/session failures, context size
```

The scripts are in the example repo (link coming). Here is what each step looks like:

{{< carousel label="The demo run, step by step" >}}
{{< slide src="slide-1-connect.svg" title="1. Connect" alt="Terminal card: t1_connect.py loads 116 tools and opens a session" >}}
One header, `LB-Access-Token`, and the agent sees 116 tools. The optional session id comes from one extra call to `start_ai_session`.
{{< /slide >}}
{{< slide src="slide-2-read.svg" title="2. Read" alt="Terminal card: a filtered read returns only the matching rows" >}}
A filtered read (`department eq.Sales`) returns only the rows that match. Reads go straight through.
{{< /slide >}}
{{< slide src="slide-3-approve.svg" title="3. Approve" alt="Terminal card: the graph pauses before a write; approve gives rows_affected 1, reject writes nothing" >}}
Every write pauses the graph. After `approve`, Minimal reports `rows_affected: 1`. With `--reject`, nothing is written.
{{< /slide >}}
{{< slide src="slide-4-refuse.svg" title="4. Refuse" alt="Terminal card: a delete on a locked table comes back as a 403 ToolMessage" >}}
A delete on a locked table is refused by Minimal. The 403 reaches the model as a readable `ToolMessage`, so the agent can react instead of crashing.
{{< /slide >}}
{{< /carousel >}}

## What you should see

| Step | Expected |
| --- | --- |
| Load tools | 116 tools |
| Filtered read (`department eq.Sales`) | Only the matching rows |
| Write | Graph pauses; after `approve`, `rows_affected: 1` |
| Write with `--reject` | "rejected by human reviewer"; nothing written |
| Delete on a locked table | 403 ("this table is locked for delete for every caller") returned as a `ToolMessage` with `status=error` |
| Missing session header | The call runs under the standing session |

## Gotchas

- **Token expiry:** 7 days in this demo, then a bare 401. Re-mint the token.
- **Session loss:** a deleted session gives a 404 and does not recover by itself. Start a new one.
- **Tool results** arrive as content-block lists. Flatten them to text before printing.
- **Reject covers the whole turn.** If the model sends a read and a write in one message, rejecting also rejects the read. This is how the demo code works.
- Keep tokens out of logs, code and commits.

## What we did not test

- **Other models.** The 5 December retest ran Claude Haiku 5.5, approve and reject: it chose the right tools and arguments and explained the 403. No other model was tried.
- **Non-admin roles.** Only opening a session was checked for `power` and `viewer`.
- **Token or session expiry in the middle of a run.**

## Next

More in this series: [Dify](../dify-governed-database-access/), [Google ADK](../adk-governed-database-access/), [CrewAI](../crewai-governed-database-access/), [Langflow](../langflow-governed-database-access/), [prompt injection with ADK](../adk-injection-gauntlet/), [a multi-agent revenue war room](../adk-revenue-war-room/), [Ticketstorm on Dify](../dify-ticketstorm/) and [Forkful insights on Dify](../dify-forkful-insights/).
