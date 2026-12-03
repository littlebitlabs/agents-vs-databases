---
title: "Adding one endpoint: a brief tragedy"
description: "It's just a GET. Then the role check, the row filter, the audit log, the tests you promised — and an agent calling it 400 times with a filter nobody tested. There is another storyline."
date: 2026-11-23
draft: false
tags: ["minimal", "rest", "database access", "api design"]
series: ["Why Minimal"]
author: "Littlebit Labs"
---

Somewhere in your backlog right now is a ticket that says "expose the orders table". It is estimated at one point, because it's just a GET.

The film below is 70 seconds of what actually happens to that ticket. We made it because every developer we talk to has lived it, and because the punchline changed recently: the four-hundredth caller of your hand-written endpoint is no longer a person with a browser. It is an agent, trying filter combinations nobody tested, at machine speed.

{{< video id="TODO" title="Adding one endpoint: a brief tragedy" >}}

## The takeaway

| | Storyline 1: write it again | Storyline 2: declare it once |
| --- | --- | --- |
| **The route** | Written by hand, per endpoint | Exists the moment Minimal sees the schema |
| **The role check** | Copied from the other service; the copies differ | Declared per table, one place |
| **The row filter** | A `WHERE` clause someone remembers to add | A binding on the caller, applied every call |
| **The audit log** | "Promise yourself tests"; middleware on the backlog | Every call recorded, agent calls and refusals included |
| **The 400-call agent** | Hits paths nobody tested | Hits the same three checks as everyone else |

## The six stages, stage by stage

The film tells it in captions; here is the same arc with the parts that hurt spelled out.

**1. "Write the route."** The optimistic estimate is about this line and only this line. It is the only stage that is actually about your product.

**2. "Write the role check."** Who may read orders? The answer exists somewhere — in a wiki, in a colleague's head, in how the last endpoint did it. You encode your best understanding of it into this handler.

**3. "Copy the role check from the other service."** Faster than writing it again, and now there are two copies.

**4. "Notice they differ. Pick one, and hope."** This is the quiet center of the tragedy. Two services disagreeing about "who may read orders" is not one policy with a bug; it is two policies, and nobody has decided which one is right. The film's review beat asks the question every reviewer has asked: *why does this user see everyone's salary?*

**5. "Add the row filter. Add the audit log. Promise yourself tests."** Three cross-cutting concerns, implemented locally, one endpoint at a time. The audit log is the one most often promised and least often finished — the film gives it a backlog card, "audit middleware consistency", *where it will live a long and peaceful life.*

**6. "Ship it."** And then the modern ending: *an AI agent calls it 400 times, with a filter combination nobody tested.* (The number is the film's own illustrative fiction, not a benchmark. The stages are not fiction. You know they are not.)

The tragedy is not any single stage. It is that stages 2 through 5 are the same work every time, done slightly differently every time, and the differences are where the incidents live.

## The other storyline

![Two storylines. Top: a developer hand-writes route, role check, row filter and audit log for each endpoint, and each box is slightly different. Bottom: the developer points Minimal at the database schema; the endpoint exists with writes locked by default, roles declared per table, rows filtered per caller and every call recorded.](architecture.svg)

Point [Minimal](https://littlebitlabs.com) at the schema and the endpoint exists:

- **Writes stay locked until you say otherwise.** The default is the safe direction, not the convenient one.
- **Roles are declared per table** — one place, not one copy per service.
- **Rows are filtered per caller** — a binding, not a `WHERE` clause someone remembers.
- **Every agent call is recorded**, the refused ones too.

The backlog item never gets born. Not because the work was automated, but because the work was never actually about that endpoint — it was the same governance work as last time, and governance belongs in the runtime, declared once, not re-implemented each sprint in each handler.

## The film, frame by frame

{{< carousel label="The tragedy, frame by frame" ratio="1920 / 1080" >}}
{{< slide src="shot-1-just-a-get.jpg" title="1. It's just a GET" alt="Title card reading It's just a GET above a card labelled GET /employees" >}}
The one-point estimate, visualised: one endpoint card, nothing else. Everything that follows attaches to it.
{{< /slide >}}
{{< slide src="shot-2-checks-differ.jpg" title="2. The copies differ" alt="Two code cards side by side with slightly different role check implementations and a not-equal sign between them" >}}
Two services, two role checks, visibly different. Pick one, and hope. This is where one policy becomes two.
{{< /slide >}}
{{< slide src="shot-3-review.jpg" title="3. The review question" alt="A review bubble asking why does this user see everyone's salary, beside the endpoint card and a salary table" >}}
The reviewer asks the question the row filter was supposed to answer. Revise, and ship.
{{< /slide >}}
{{< slide src="shot-4-400-calls.jpg" title="4. The agent arrives" alt="A large counter reading 398 calls ticking upward next to an AI agent chip" >}}
The modern punchline: an agent calling the shipped endpoint hundreds of times with untested filter combinations. In-film fiction; familiar anyway.
{{< /slide >}}
{{< slide src="shot-5-backlog.jpg" title="5. The backlog card" alt="A kanban board with a card reading audit middleware consistency sitting in the backlog column" >}}
"Audit middleware consistency", filed in the backlog, where it will live a long and peaceful life.
{{< /slide >}}
{{< slide src="shot-6-endpoint-exists.jpg" title="6. The other storyline" alt="A schema card flowing through a Minimal chip into an endpoint returning 200 with rows" >}}
Point Minimal at the schema and the endpoint exists — rows coming back, no route written.
{{< /slide >}}
{{< slide src="shot-7-roles.jpg" title="7. Roles, declared" alt="A roles grid on the employee table showing which roles may read and write, with writes locked" >}}
Roles declared per table, writes locked until opened. One place, not one copy per service.
{{< /slide >}}
{{< slide src="shot-8-audit.jpg" title="8. Every call recorded" alt="An audit card listing agent calls against the employee endpoint" >}}
The audit record, including the agent's calls — the backlog card that never needed to exist.
{{< /slide >}}
{{< /carousel >}}

## The honest aside

The film ends with a line we kept on purpose: *"Yes, it's our product. But the tragedy is real, and you've lived it."* This post is the same. The six stages are an argument for moving per-table policy out of handlers and into a runtime — ours or anyone's. We think ours is the right shape for the agent era because the same declaration governs REST and MCP alike; the posts in the [Agents vs Databases](../what-an-agent-passes-through/) series test that claim against real agent frameworks, caveats included.

## Caveats

- The film makes no metric or customer claims. The six stages are its own copy; the 400-calls line is in-film fiction.
- The storyline-2 frames are motion graphics, not screen recordings — for the real thing running, watch [the ClickHouse film](../minimal-on-clickhouse-cloud/) instead.
- The film is unpublished (placeholder embed above) and its narration has not yet had a human listen.

## Next

If the tragedy is the problem statement, the check order is the mechanism: [What an agent passes through before it touches your data](../what-an-agent-passes-through/). The architectural case for why the checks belong in one place is [A control plane for data access](../a-control-plane-for-data-access/).
