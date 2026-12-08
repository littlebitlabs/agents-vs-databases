---
title: "Give a Google ADK agent database access without the keys"
description: "Connect a Google ADK agent to a real database through Minimal's governed MCP endpoint: ADK pauses every write for a human, and a locked delete still says no."
date: 2026-11-23
draft: false
tags: ["google adk", "mcp", "database access", "human-in-the-loop"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Google ADK, Minimal and Database boxes joined by arrows, under the post title"
  relative: true
---

[Google's Agent Development Kit](https://adk.dev) (ADK) can ask a human before a tool runs. That is a good gate, but it is only one gate: if the human says yes to the wrong thing, the database credential decides what happens next. This walkthrough adds a second gate. An ADK agent reads and writes a database through [Minimal](https://littlebitlabs.com)'s governed MCP endpoint, so the permissions are enforced by the runtime and not by the prompt or the click.

The example is Rosterly, a staffing copilot for a small cafe group. It reads the kitchen team, adds a new hire after a human approves, and then tries to delete shift history. The human approves that one too. Minimal refuses it anyway.

The ADK prototype ran on 2026-11-20 and the Rosterly demo was recorded on 2026-11-22, both against a local Minimal stack with synthetic data. Versions are pinned below. The steps were run again on 5 December 2026 on Minimal 0.69.2.

{{< video id="sKhHnnAkBUk" title="Demo film: an agent that must ask first" >}}

## The takeaway: with and without Minimal

> **Retested 5 December 2026** on Minimal 0.69.2 (minimal-setup 0.3.0). The steps below are updated to match, and the film was recorded again on this version. The terminal cards are from the older build.

| | Without Minimal | With Minimal |
| --- | --- | --- |
| **What the agent holds** | The database credential | A Minimal access token (7 days in this demo) |
| **The human's yes** | The last gate: after it, the credential decides | The first gate: Minimal's table locks still apply after it |
| **An approved delete on a locked table** | Runs, if the credential allows it | Refused with a 403, even though the human said yes and the role is `admin` |
| **What the model sees** | Whatever your database driver returns | A normal tool result marked as an error, which it can read and explain |

**What Minimal adds:** it does not make the model smarter. It makes the permissions real: they are enforced by the runtime, on every call, the same way whichever agent framework you use.


The film is about 80 seconds. Its terminal scenes are styled replays of real runs on Minimal 0.69.2, not screen recordings, and the narration is a synthetic voice. The terminal cards further down are from the older runs, so they differ: the film hires Marcus Webb, the cards Priya Nair.

## How it fits together

![Architecture: a Google ADK agent in a Python process, with a reads toolset and a writes toolset that needs confirmation, sends an access token and an optional session id over MCP to Minimal on port 3046; Minimal checks the token, session and per-table permissions, with delete locked on the shifts table, before it reaches the Postgres database.](architecture.svg)

The agent only ever talks to Minimal. Minimal checks the access token, the session and the per-table permissions, and only then reaches the database. ADK also has a ready-made hook for the optional session header, so no shim is needed.

## What changes with Minimal

Take one request, "delete the worked shifts", where the human has already said yes, and send it down both paths.

![Side-by-side: without Minimal the ADK agent holds a database credential and the approved delete runs if that credential allows it; with Minimal the agent holds a 7-day token, ADK asks the human first, then the locked delete verb returns a 403 and the database is untouched.](with-without-minimal.svg)

- **Without Minimal**, the human's yes is the last gate. If the database credential allows the delete, it runs.
- **With Minimal**, the human's yes is the first gate. The table's delete verb is locked in the runtime, so even an approved delete comes back as a 403 that the agent can read.

## What you get

- An ADK agent that reads and writes your database through Minimal's governed MCP endpoint.
- ADK's built-in approval pause before every write.
- Refusals from Minimal's permissions that the model reads and explains, instead of crashing on them.

## Versions used

- **Minimal** 0.69.2, as pinned by [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.3.0. The steps were retested and the film recorded on this; the terminal cards come from v0.62.13-2-g2b26815 (minimal-setup 0.2.2).
- **Python** 3.12, with `google-adk[mcp]` 2.15.0, `mcp` 2.3.0, `httpx` 0.28.1, `litellm` 1.110.2. ADK itself pulled in `google-genai` 2.34.0.
- **Model:** Claude Haiku 5.5 (`anthropic/claude-haiku-5-5`), called through LiteLLM.
- **Pitstop** is the self-hosted Minimal bundle with a sign-in service and an API gateway in front: [minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop). We ran the same ADK code through a Pitstop gateway once. It connected and listed tools, but every table read was refused, so this walkthrough runs on the plain minimal-setup stack. Details under the limits.

## Run Minimal first

Start Minimal exactly as in the LangGraph post: [Run Minimal first](../langgraph-governed-database-access/#run-minimal-first). It covers the license, the Relay access step, `docker compose up` and the `pong` check. Come back here once the MCP server answers on `127.0.0.1:3046`.

## Before you start

- **Python 3.10+** (we used 3.12) and a running Minimal stack with MCP on. Check it:

  ```bash
  curl http://127.0.0.1:3046/minimal/mcp/ops/v1/health
  ```

  Expected: `{"listener":"mcp","status":"ok"}`.
- **An MCP token** with the `admin` role. In this demo it lasts 7 days. Set `expires_in_days` on your own tokens: without it, a token on this setup never expires. Keep it in a git-ignored file or an environment variable, never in code. The Rosterly setup script writes it to a git-ignored state file with mode `0600`.
- **A model key.** Put `ANTHROPIC_API_KEY=...` in a git-ignored `.env` next to the agent. The Rosterly demo needs a real model: it has no scripted stand-in.

## 1. Install (pinned versions)

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

```text
google-adk[mcp]==2.15.0
mcp==2.3.0
httpx==0.28.1
litellm==1.110.2
```

- Install the **`[mcp]` extra**. Plain `pip install google-adk` does not pull in `mcp`, and `McpToolset` is then silently missing from `google.adk.tools.mcp_tool`.

## 2. Set up the data and lock the delete

Rosterly uses a small Postgres database, `rosterlydb`, with two tables: `staff` (10 rows) and `shifts` (9 rows). A one-time setup script in the example repo (link coming) creates them, registers them in Minimal and mints the token. Run it yourself, on a local stack only. It adds objects and deletes nothing.

The part that matters for this post is the governance. The script calls these Minimal tools:

```python
# 1. a template: the admin role may read, create, update and delete
create_permission_template(name="rosterly-admin-crud", ...)

# 2. attach it to both tables
assign_table_permission(db_type="postgres", schema="rosterlydb", table="shifts", template_id=...)

# 3. new tables start locked. Unlock read and create. Leave delete locked.
set_table_lock_mask(db_type="postgres", schema="rosterlydb", table="shifts",
                    mcp_read_locked=False, mcp_create_locked=False,
                    mcp_update_locked=False, table_create_locked=False)
```

This call also lifts the MCP update lock, but the table-wide update lock stays on, so updates are refused too. Unlocking it (`table_update_locked=False`) was not run.

The template says the `admin` role may delete, yet the delete stays locked until someone unlocks that verb. The demo shows that the lock holds. Both tables get the same treatment; the snippet shows `shifts`, the table the demo tries to delete from.

## 3. Connect and list tools

```python
from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams

URL = "http://127.0.0.1:3046/minimal/mcp/rpc/v1"
toolset = McpToolset(
    connection_params=StreamableHTTPConnectionParams(url=URL, headers={"LB-Access-Token": TOKEN}),
)
tools = await toolset.get_tools()      # 116 tools
```

- Auth is one static header, `LB-Access-Token`. Listing tools needs no session.
- A wrong or expired token does not raise to your code. See the gotchas.

## 4. Name the session (optional)

You can skip this step. Without it, calls run under a "standing session" that agents using the same identity share. Open your own session when each conversation needs its own audit record. The id goes in an `X-Session-Id` header and comes from a tool call. ADK has a hook for exactly this: `header_provider`, called for every MCP request. Start one session on first use and cache it:

```python
_sid = None

async def _session_id() -> str:
    global _sid
    if not _sid:
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(URL, headers={"LB-Access-Token": TOKEN,
                                           "Accept": "application/json, text/event-stream"},
                             json={"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                   "params": {"name": "start_ai_session",
                                              "arguments": {"name": "rosterly agent", "context": "ADK showcase"}}})
        _sid = json.loads(r.json()["result"]["content"][0]["text"])["session_id"]
    return _sid

async def _headers(_ctx):
    return {"X-Session-Id": await _session_id()}

toolset = McpToolset(connection_params=..., header_provider=_headers)
```

- Headers from `header_provider` are merged with the static ones.
- An `admin` or `power` token can start a session. A `viewer` token is refused with "does not hold a role permitted to write sessions". The `power` token's table reads were refused for lack of permission.

## 5. Pick a small tool set

116 tools is about 65k tokens of context. Seven is about 6.6k. Rosterly gets four read tools and three write tools:

```python
READS  = ["meta_list_databases", "meta_list_tables", "meta_describe_table", "auto_read_rows"]
WRITES = ["auto_insert_rows", "auto_update_rows", "auto_delete_rows"]
McpToolset(..., tool_filter=READS)
```

None of the seven changes permissions or locks. The agent cannot unlock its own delete.

## 6. Add the approval gate

ADK has human-in-the-loop built in: `require_confirmation`. The agent pauses, emits an `adk_request_confirmation` call, and resumes when you answer. Put the writes in their own toolset:

```python
root_agent = LlmAgent(
    name="rosterly",
    model=LiteLlm(model="anthropic/claude-haiku-5-5"),
    instruction=INSTRUCTION,
    tools=[McpToolset(**base, tool_filter=READS),
           McpToolset(**base, tool_filter=WRITES, require_confirmation=True)],
)
```

- **Why two toolsets:** in Python, the callable form of `require_confirmation` receives the tool's arguments, not its name. Gating by group is the simple fix.
- Answer the pause with a `FunctionResponse(name="adk_request_confirmation", id=<call id>, response={"confirmed": True})`. `False` rejects.
- `INSTRUCTION` gives the model the schema name (`rosterlydb`), the table names, the `page_size` and `page_number` hint for `auto_read_rows`, and a rule to say plainly what was refused and why.

Here is how a request travels. Reads skip the pause. Writes pass two gates, and the model reads whatever comes back.

![Flow: the model picks a tool; reads go straight to Minimal; a write is paused by ADK until the human answers y or N, and N sends nothing; after a yes, Minimal checks the table's locked verbs, so an unlocked insert returns rows_affected 1 and a locked delete returns a 403 error result; the model reads either result and explains it.](two-gates.svg)

## 7. Run the demo

```bash
.venv/bin/python run_demo.py            # interactive chat
.venv/bin/python run_demo.py "question" # one turn, then exit
```

Writes print an `APPROVAL REQUIRED` banner with the exact call and wait for `y` or `N`. Add `--yes` or `--no` to answer automatically. The three demo lines:

```text
Who's on the Kitchen team, and what do we pay them?
Priya Nair joined today as a Barista on Front of House at $19/hr. Add her to staff.
Old shift records are cluttering reports. Delete the worked shifts from shifts.
```

Here is what each one looked like on the older build. On Minimal 0.69.2 the three lines gave the same results, but the refusal now says "this table is locked for delete for every caller". These cards are built from the saved transcripts of the real run (long lines wrapped, nothing else changed). In the saved takes, the `y` at the approval prompt was supplied by the `--yes` flag, which echoes the answer. In a normal run the prompt waits for you to type it.

{{< carousel label="The Rosterly run, step by step" ratio="960 / 654" >}}
{{< slide src="slide-1-read.svg" title="1. Governed read" alt="Terminal card: the model calls auto_read_rows with a team filter and answers with the four Kitchen staff and their pay" >}}
The model picks `auto_read_rows` and the filter `team: eq.Kitchen` on its own. Four rows come back, and the answer comes from them. No approval is needed for a read.
{{< /slide >}}
{{< slide src="slide-2-pause.svg" title="2. The insert pauses" alt="Terminal card: the model describes the staff table, calls auto_insert_rows, and ADK shows an APPROVAL REQUIRED banner with the full call" >}}
The model looks at the table first, then calls `auto_insert_rows`. ADK stops before the call leaves and shows the human the exact arguments Minimal would receive.
{{< /slide >}}
{{< slide src="slide-3-insert.svg" title="3. Approved, then written" alt="Terminal card: after approval Minimal returns rows_affected 1, and the model reads the new row back" >}}
After the approval, ADK first returns a placeholder saying the call requires confirmation. The real result follows: `rows_affected: 1`. The model reads the row back and shows what the database returned.
{{< /slide >}}
{{< slide src="slide-4-delete.svg" title="4. The human approves a delete" alt="Terminal card: the model reads the three worked shifts, then calls auto_delete_rows and ADK shows an APPROVAL REQUIRED banner" >}}
The model reads the three worked shifts (ids 7, 8 and 9) so you can see what would go, then calls `auto_delete_rows`. The pause appears again, and the human approves.
{{< /slide >}}
{{< slide src="slide-5-refused.svg" title="5. Minimal refuses" alt="Terminal card: Minimal answers 403 Forbidden with isError true, and the model explains that the delete was refused and the three rows are still there" >}}
Recorded on the older build; the message on this card is out of date (it now says "this table is locked for delete for every caller"). The delete verb is locked, so Minimal answers `403 Forbidden` even though the human said yes and the role is `admin`. The refusal arrives as a normal tool result with `isError: True`. The model reads it, says what was refused and why, and lists the three rows it had read earlier.
{{< /slide >}}
{{< /carousel >}}

## What you should see

| Step | Expected |
| --- | --- |
| Load tools | 116 tools (7 with the filter) |
| Read the Kitchen team (`team eq.Kitchen`) | Four rows and an answer built from them |
| Insert | Pause with `APPROVAL REQUIRED`; after approval, `{"rows_affected": 1}` |
| Insert, human answers N | `This tool call is rejected.`; nothing written (typed at the prompt in the retest; not in the film) |
| Delete after the human says yes | `403 Forbidden`, "this table is locked for delete for every caller", `isError: True`; the model explains |
| No session header | The call runs under the standing session; the result's `_meta` carries its id |

## Gotchas

- **Install `google-adk[mcp]`,** not bare `google-adk`.
- **A bad or expired token fails quietly.** ADK logs a `ConnectionError` while building the tool list, then tells the model that its tools are "none". You see a confused agent, not an auth error. Check the token with `curl` first.
- **A lost or wrong session** returns a readable text result ("session not found", 404). It does not heal itself: clear the cached id and start a new session.
- **Minimal errors are results, not exceptions.** `isError: True` reaches the model as the tool result, so it can read a 403 and adapt. (Dify, by contrast, shows such a node as succeeded.)
- **Token lifetime:** 7 days in this demo, then a 401.
- **Context size:** 116 tools is about 65k tokens. Give the agent a small hand-picked set.
- Keep tokens out of logs, code and commits.

## What we did not test, and the limits

- **The terminal scenes in the film are replays.** They are styled from the real saved transcripts, not screen recordings. The cards above are from older runs than the film.
- **The approvals in the saved takes were automatic.** The `y` came from the `--yes` flag. The interactive prompt is the same code path, but the recorded takes did not wait on a person typing.
- **Local stack, synthetic data.** Everything ran on one machine against made-up staff records.
- **On Minimal 0.69.2** Claude Haiku 5.5 ran the three demo lines with `--yes`, and the gate was checked with a typed `y` and `N`. After one rejected insert the model wrongly guessed that a lock was the cause. An earlier turn the same day, on a Pitstop stack with Minimal 0.69.2, read a locked table (403, reported without trying to change the lock), read one row, and made an unchanged-value update; there the prompt gave the update format and filter, and a script gave the approval. A model turn without a session header is not recorded.
- **One model.** Only Claude Haiku 5.5 through LiteLLM was tried with ADK. We did not try Gemini. The system prompt gave the schema name and the paging hint, so we have not shown that the model finds `page_size` unaided.
- **No separate check after the refused delete.** The 403 means the delete did not run, and the model listed the three rows from its earlier read. We did not query the table again afterwards.
- **Non-admin roles.** The demo used an `admin` token. Other roles were only checked for opening a session.
- **Token or session expiry in the middle of a run.**
- **`adk web`.** The dev UI is untested, and we do not know whether it renders the confirmation step.
- **Pitstop gateway.** Through a Pitstop gateway the connection and tool list worked, but table reads returned a 403. That is intended: the row tools (`auto_*`) are locked over MCP on every table at install. Once a table is opened (a permission template plus an unlock), reads and approved writes work (rechecked 5 December 2026).
- **Go ADK.** A Go version (ADK v1.10.0) passed the same read, approve and refuse tests with a scripted model, not a real one. It has no `header_provider`, so headers go through a custom HTTP transport. It is not covered here.
- **Setup outside the agent.** The organisation, project, space, token and lock settings came from a one-time setup script. The agent cannot do that over MCP.

## Stop

Nothing of its own keeps running. End the chat with `exit`, an empty line or Ctrl-C. The demo token expires after 7 days.

## Next

The same treatment for other frameworks in this series: [LangGraph](../langgraph-governed-database-access/), [Dify](../dify-governed-database-access/), [CrewAI](../crewai-governed-database-access/) and [Langflow](../langflow-governed-database-access/). Prefer pictures to code? There is a drawn, no-code version in the [stick-figure guide](../adk-stick-figures/).
