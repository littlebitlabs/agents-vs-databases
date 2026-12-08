---
title: "Give a CrewAI crew database access without the keys"
description: "Connect a two-agent CrewAI crew to a real database through Minimal's governed MCP endpoint, with a human approval hook before writes and readable refusals."
date: 2026-11-23
draft: false
tags: ["crewai", "mcp", "database access", "human-in-the-loop"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "CrewAI, Minimal and Database boxes joined by arrows, under the post title"
  relative: true
---

One agent that can query your database is useful. A whole crew that can write to it, with credentials you handed over, is a bigger risk. This walkthrough shows the middle path: a [CrewAI](https://www.crewai.com/) crew of two agents — an analyst that writes, and a reviewer that reads the change back — working on a real database through [Minimal](https://littlebitlabs.com)'s governed MCP (Model Context Protocol) endpoint, where permissions are enforced by the runtime and not by the prompt.

First tested on 2026-11-20 and retested on 2026-12-05, against a local Minimal stack. Everything below is pinned. One honest note up front: the run shown here is driven by a scripted stand-in model. It proves the tool path, the hook and the governance. When we tried a real model, it could not insert or filter, because of the tool schemas CrewAI 1.15.44 gives it ([details](#what-we-did-not-test-and-the-limits)).

## The takeaway: with and without Minimal

> **Retested 5 December 2026** on Minimal 0.69.2 (minimal-setup 0.3.0). The scripted run works as described below. **A real model could not insert or filter** with CrewAI 1.15.44; see the limits. For your own tables: the `auto_*` row tools answer 403 over MCP until you open the table (permission template plus unlock).

| | Without Minimal | With Minimal |
| --- | --- | --- |
| **What the crew holds** | The database credential | A Minimal access token (7 days in this demo) |
| **What limits a write** | The prompt, plus any hook you wrote | The same hook, and per-table permissions checked by Minimal on every call |
| **A write the hook approves** | Runs, whatever table it touches | Still checked: a locked table answers 403 even after the yes |
| **A delete on a locked table** | Runs, if the credential allows it | Refused with a 403 the agent can read; the crew keeps running |
| **"I inserted the row"** | You take the agent's word for it | The reviewer reads it back through Minimal: PRESENT or ABSENT |

**What Minimal adds:** CrewAI gives you the approval hook and the skeptical reviewer. Minimal makes the refusal real: the 403 on a locked table holds even when the approval said yes, and the reviewer's verdict comes from a real read, not the analyst's claim.

## How it fits together

![Architecture: agent frameworks such as LangGraph, CrewAI, Google ADK, Dify and Langflow connect over MCP or REST to Minimal, which checks the token, session and per-table permissions before reaching the databases.](architecture.svg)

The crew only ever talks to Minimal. Minimal checks the access token, the session and the per-table permissions, and only then reaches the database. The same setup works for any framework that speaks MCP or REST, which is why this series repeats it — this is the CrewAI leg.

## The crew: one writes, one checks

![Flow diagram: the analyst's reads go straight to Minimal; its writes pass through a before_tool_call hook where a person approves or blocks; Minimal checks per-table permissions before the database; the reviewer reads the row back through Minimal and answers PRESENT or ABSENT.](crew-loop.svg)

- **The analyst** counts the Sales staff, then inserts a new hire. Its writes pass through a `before_tool_call` hook, where a person approves or blocks.
- **The reviewer** trusts nothing. It reads the row back with a read-only call and answers `PRESENT` or `ABSENT`.
- **Minimal** sits between both agents and the database. Even an approved write is still checked against the table's permissions.

The reviewer matters because a failed write comes back as text, and a weak model can read an error and still claim success. The reviewer's read goes through Minimal too, so the verdict rests on what is actually in the table.

## What you get

- A CrewAI crew (analyst plus reviewer) that reads and writes your database through Minimal's governed MCP endpoint (proven with the scripted model; see the limits for real models).
- A human approval before every write, using CrewAI's own tool hook.
- Minimal's refusals and errors reaching the agents as readable tool failures.

## Versions used

- **CrewAI** 1.15.44 with `crewai-tools[mcp]` 1.15.44, `mcpadapt` 0.1.20 and `mcp` 1.30.0, on Python 3.12.12 (CrewAI supports 3.10–3.13).
- **Minimal** 0.69.2, as pinned by [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.3.0. This is the stack every step below ran on.

## Run Minimal first

The Minimal stack is the same one the LangGraph post sets up, so the commands are not repeated here: follow [Run Minimal first](../langgraph-governed-database-access/#run-minimal-first) in that post. When it is up, the MCP server answers on loopback:

```bash
curl http://127.0.0.1:3046/minimal/mcp/ops/v1/health   # {"listener":"mcp","status":"ok"}
```

## Before you start

- **Python 3.12** and the running Minimal stack above.
- **An MCP token** (7 days in this demo). Set `expires_in_days` on your own tokens: without it, a token on this setup never expires. Keep it in a git-ignored file, never in code:

  ```bash
  cp .env.example .env.local   # then edit MINIMAL_MCP_TOKEN
  ```
- **A model key (optional).** Without one, `crew.py` uses a scripted stand-in model. That proves the tool path, not the model's tool choice.

## 1. Install (pinned)

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
```

```text
crewai==1.15.44
crewai-tools[mcp]==1.15.44
mcp==1.30.0
mcpadapt==0.1.20
```

- The first install is large (`lancedb`, `chromadb` and friends): several minutes.
- The `[mcp]` extra matters. Plain `crewai-tools` installs, but `MCPServerAdapter` then asks "You are missing the 'mcp' package. Install it? [y/N]" (the package actually missing is `mcpadapt`) and aborts in a non-interactive shell.

## 2. Connect: two ways

**A. Native `mcps=` (recommended)**

```python
from crewai import Agent
from crewai.mcp import MCPServerHTTP

mcp = MCPServerHTTP(
    url="http://127.0.0.1:3046/minimal/mcp/rpc/v1",
    headers={"LB-Access-Token": TOKEN, "X-Session-Id": sid},
    tool_filter=lambda t: t["name"] in SUBSET,     # 7 tools instead of 116
)
agent = Agent(role="Analyst", goal="...", backstory="...", llm=..., mcps=[mcp])
```

- Auth is static headers only. The `X-Session-Id` header is optional; if you want your own session, open it before you build the config (next step).
- Pass the `MCPServerHTTP` object. A bare URL string (`mcps=["https://..."]`) is looked up as a CrewAI platform integration and fails with "Config not found"; it also cannot carry headers.

**B. `MCPServerAdapter` (crewai-tools)**

```python
from crewai_tools import MCPServerAdapter
params = {"url": URL, "transport": "streamable-http", "headers": {...}}
with MCPServerAdapter(params, "auto_read_rows", "meta_list_tables") as tools:   # names = subset
    agent = Agent(..., tools=tools)
```

Of the clients in this series so far, the native `mcps=` path is the best on errors: a refusal maps to a structured tool failure, and a bad token to a clear `MCPAuthenticationError`.

## 3. Name the session (optional)

You can skip this step. Without it, calls run under a "standing session" that agents using the same identity share. Open your own session when each run needs its own audit record. The id goes in an `X-Session-Id` header and comes from a tool call. `mcps=` has no hook for a dynamic header, so make one plain JSON-RPC call first — about 6 lines of glue:

```python
def start_session(name="crewai", context="proto"):
    out = rpc({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "start_ai_session",
                          "arguments": {"name": name, "context": context}}})
    return json.loads(out["result"]["content"][0]["text"])["session_id"]

sid = start_session("my crew", "analyst+reviewer")
```

With the adapter you can instead open it once with `MCPServerAdapter(params, "start_ai_session")` and reuse the id in a second adapter.

In the LangGraph retest, an `admin` or `power` token could open a session and a `viewer` token was refused. We did not retest roles here.

## 4. Pick a small tool set

The full list is now 116 tools. The older 115-tool list was about 61k tokens of schemas, and the 7 used here about 5.8k (not re-measured):

```python
SUBSET = ["meta_list_databases", "meta_list_tables", "meta_describe_table",
          "auto_read_rows", "auto_insert_rows", "auto_update_rows", "auto_delete_rows"]
```

Tool names reach the model prefixed with the server slug: `mcp_127_0_0_1_3046_minimal_mcp_rpc_v1_auto_read_rows`. Long and awkward, but that is the name to use in prompts, hooks and filters.

## 5. Human approval before writes

CrewAI's `before_tool_call` hook can block a tool and ask a person:

```python
from crewai.hooks import before_tool_call

@before_tool_call(tools=[PREFIX + w for w in WRITES])
def approve_writes(ctx):
    ok = ctx.request_human_input(prompt="Approve write? (yes/no)").strip().lower() == "yes"
    return None if ok else False          # False blocks the call
```

When the hook blocks, the agent sees "Tool execution blocked by hook" and can react. `Task(human_input=True)` is different: it reviews the task's final answer, not individual writes.

## 6. Run the demo

```bash
.venv/bin/python t1_adapter.py     # session bootstrap, 116 tools, subset, schema, read, refusals
.venv/bin/python t2_mcps.py        # native mcps=: tool_filter, names, read, refused delete
.venv/bin/python t3_failures.py    # bad token, bogus session, missing session through mcps=
.venv/bin/python crew.py           # two-agent crew, scripted model, auto-approve
.venv/bin/python crew.py --reject  # approval hook blocks the write
.venv/bin/python crew.py --ask     # you type yes/no
```

The scripts are in the example repo (link coming). Here is what each step looks like:

{{< carousel label="The demo run, step by step (illustrations built from the real run's expected output)" >}}
{{< slide src="slide-1-bootstrap.svg" title="1. Bootstrap" alt="Terminal card: t1_adapter.py shows the start_ai_session bootstrap tool, a session id, 116 tools and a subset of 7" >}}
One plain call to `start_ai_session` returns the session id. With the static session header set, the crew sees 116 tools, filtered down to 7.
{{< /slide >}}
{{< slide src="slide-2-read.svg" title="2. Read" alt="Terminal card: a filtered read on department eq.Sales returns Chen Li and Dina Park only" >}}
A filtered read (`department eq.Sales`) returns Chen Li and Dina Park, and nothing else. Reads go straight through.
{{< /slide >}}
{{< slide src="slide-3-approve.svg" title="3. Approve" alt="Terminal card: the hook approves the insert, Minimal answers rows_affected 1, the reviewer reads the row back and says PRESENT" >}}
The hook approves the insert, Minimal answers `rows_affected: 1`, and the reviewer reads the row back: `PRESENT`.
{{< /slide >}}
{{< slide src="slide-4-reject.svg" title="4. Reject" alt="Terminal card: with --reject the hook blocks the write, the agent sees Tool execution blocked by hook, and the reviewer's read is empty: ABSENT" >}}
With `--reject`, the agent sees `Tool execution blocked by hook`. The reviewer's read comes back empty: `ABSENT`. Nothing was written.
{{< /slide >}}
{{< slide src="slide-5-refuse.svg" title="5. Refuse" alt="Terminal card: a delete on a locked table comes back as a 403 Forbidden tool failure the agent can read" >}}
A delete on a locked table is refused by Minimal: `403 Forbidden`, "this table is locked for delete for every caller", delivered as a readable tool failure, not a crash.
{{< /slide >}}
{{< /carousel >}}

## What you should see

| Step | Expected |
| --- | --- |
| Bootstrap adapter | `['start_ai_session']`, then a session id |
| All tools / subset | 116 / 7 |
| Filtered read (`department eq.Sales`) | Chen Li, Dina Park only |
| Insert, approved | `{"rows_affected": 1}`; reviewer reads the row back (`PRESENT`) |
| Insert, `--reject` | `Tool execution blocked by hook`; reviewer reads `[]` (`ABSENT`) |
| Delete (locked verb) | `403 Forbidden`, "this table is locked for delete for every caller", as a tool failure |
| Wrong token | `MCPAuthenticationError: ... HTTP 401 ... check the credentials sent in the server's headers` |
| Bogus session | `recording this call failed ... session not found` |
| No session header | The call runs under the standing session |

## Gotchas

- **Insert needs an explicit `id`** even on a serial column (`417 missing required fields: [id]`). The error comes back as text and a scripted or weak model may still claim success: verify with a read. That is what the reviewer is for.
- **A bad token through the adapter** is slow and opaque: it waits 30 seconds and says "Couldn't connect to the MCP server after 30 seconds"; the 401 only shows in a thread traceback. The native `mcps=` path fails fast with a clear 401 message.
- **`MCPServerAdapter` must stay in its `with` block** while the tools are used.
- **Adapter and `query`:** pass `query={}`; an omitted argument is sent as `null` and refused.
- Pydantic warnings about tool fields named `schema` or `register` shadowing `BaseModel` are harmless.
- **Token expiry:** 7 days in this demo, then a bare 401. Re-mint the token, and keep it out of code, logs and commits.

## What we did not test, and the limits

- **A real model cannot insert or filter (CrewAI 1.15.44).** We ran Claude Haiku 5.5 on 5 December. The approval showed `rows: [{}]`, the call failed with "missing properties: rows" and nothing was written. A filter arrived empty (`query {}`). Minimal publishes `rows` items and `query` as open objects, and CrewAI 1.15.44 hands the model closed, empty ones, with both `mcps=` and the adapter. Calling the tool directly with a full row works. We did not check this on older Minimal or a newer CrewAI. Given a task with no salary, the model did not try to insert at all.
- **That model run was not the demo as written.** It used `crewai[anthropic]==1.15.44` and a fuller task text.
- **Non-admin roles.** Not tested with CrewAI.
- **Token or session expiry in the middle of a run.**

## Next

More in this series: [LangGraph](../langgraph-governed-database-access/), [Dify](../dify-governed-database-access/), [Google ADK](../adk-governed-database-access/), [prompt injection with ADK](../adk-injection-gauntlet/), [a multi-agent revenue war room](../adk-revenue-war-room/), [Ticketstorm on Dify](../dify-ticketstorm/), [Forkful insights on Dify](../dify-forkful-insights/) and [Langflow](../langflow-governed-database-access/). Prefer drawings? This post also exists as [a stick-figure comic](../crewai-stick-figures/).
