---
title: "A control plane for data access"
description: "Networking solved this twenty years ago: declare policy centrally, enforce it on the path. Data access in the agent era is still pre-SDN — policy smeared across middleware, ORM callbacks, gateways and prompts."
date: 2026-11-23
draft: false
tags: ["architecture", "database access", "agents", "policy"]
series: ["Why Minimal"]
author: "Littlebit Labs"
---

Before software-defined networking, the rules of a network lived inside its boxes. Every switch carried its own config, hand-maintained, drifting from its neighbours — policy lived everywhere, and nowhere. The fix was not better box-by-box discipline. It was a separation: a **control plane** where policy is declared once, and a **data plane** that enforces it on every packet's path.

Database access today looks like the network before that separation — and agents are making the drift expensive. The film below makes that argument in 84 seconds; this post makes it with more room to push back.

{{< video id="TODO" title="Declare once. Enforce on the path." >}}

## The takeaway

| | Pre-SDN networking | Data access today | Data access with a control plane |
| --- | --- | --- | --- |
| **Where policy lives** | In each box's config | In middleware, ORM callbacks, API gateways, agent prompts | Declared once, per table and per caller channel |
| **How it is enforced** | Box by box, drifting | Handler by handler, drifting | On the path, every call, every channel |
| **How you observe it** | Per-box logs | Per-app logging, where someone added it | Audit off the path, not from the apps |
| **Changing a rule** | Touch many boxes | Redeploy services | Declare; the next call follows it |

## Where your access policy actually is

Make the inventory for one table — say `orders`. Who may read it, who may write it, which rows, and how do you know? For most systems the honest answer is spread across four places:

- **Middleware** — an auth check in the service that owns the table. It encodes someone's understanding of the policy, as of the sprint it was written.
- **ORM callbacks** — a scope or hook that filters rows, in the services that remembered to add it. The services that forgot don't announce themselves.
- **The API gateway** — a coarse route rule that knows which paths exist but nothing about rows.
- **Agent prompts** — a paragraph asking the model nicely not to read what it should not. New since last year, and not a control at all: a prompt is a request to the caller, and the caller is a language model holding whatever token you gave it.

Each is a partial copy of the same intent. None of them is the policy. When a security review asks "who can delete orders?", the answer is an archaeology project across four codebases and a prompt file — and the film's sharpest line lands here: *every service is a hand-configured switch.*

## The control-plane move

![Architecture: today, policy fragments sit inside the app's middleware, the ORM, the gateway and the agent prompt, each slightly different. The control-plane move: policy is declared once per table and caller channel in Minimal, which enforces it on the path for human apps, MCP agents and machine-to-machine callers, with audit coming off the path.](architecture.svg)

The move is the same one networking made:

- **Declare centrally.** Per table and per caller channel, you declare three things: the **lock** (which operations are open at all), the **role template** (who may do what) and the **row binding** (which rows follow which caller).
- **Enforce on the path.** The runtime sits where the calls already go, so enforcement is not a convention each service opts into. A human app over REST, an MCP agent, a machine-to-machine caller — every call passes the same checks, in one order: lock, role, rows.
- **Observe off the path.** Audit comes from the enforcement point, not from app code. You do not ask every service to log; the path logs.

The payoff is the one SDN found: **the policy you can read is the policy that runs.** Change a declaration and the next call follows it — no redeploy, no hunting for the other copies.

## The film, frame by frame

{{< carousel label="The argument, frame by frame" ratio="1920 / 1080" >}}
{{< slide src="shot-1-switches.jpg" title="1. Every switch, its own config" alt="A grid of eight switch boxes, each with its own slightly different config lines" >}}
The pre-SDN network: policy lived in every box, hand-maintained, drifting. Everywhere, and nowhere.
{{< /slide >}}
{{< slide src="shot-2-sdn.jpg" title="2. The SDN separation" alt="A control plane box holding the policy above a data plane of switches it programs, captioned declare policy centrally, enforce it on the path" >}}
The fix was a separation of planes: declare policy centrally, enforce it on the path. The film tags this "the insight behind Nicira" — the idea, no one named.
{{< /slide >}}
{{< slide src="shot-3-smear.jpg" title="3. Data access today" alt="The same switch grid relabelled middleware, ORM callbacks, API gateways and agent prompts, captioned every service is a hand-configured switch" >}}
Database access in the agent era, drawn as the pre-SDN network: policy smeared across middleware, ORM callbacks, API gateways and agent prompts.
{{< /slide >}}
{{< slide src="shot-4-declare.jpg" title="4. Declare three things" alt="A table card with three declared items — the lock, the role template, the row binding — per table and caller channel" >}}
The declaration, per table and per caller channel: the lock, the role template, the row binding. This is the whole control plane.
{{< /slide >}}
{{< slide src="shot-5-path.jpg" title="5. Enforce on every path" alt="Human app, MCP agent and machine-to-machine callers passing through lock, role and rows columns to the table, with an audit box off the path" >}}
Every call, in one order — lock, role, rows — on every channel, with audit coming off the path, not from the apps.
{{< /slide >}}
{{< slide src="shot-6-close.jpg" title="6. The close" alt="Title card reading Declare once. Enforce on the path. It worked for packets. It's overdue for rows." >}}
"It worked for packets. It's overdue for rows." The film's whole argument in two lines.
{{< /slide >}}
{{< /carousel >}}

## Fair pushback

- **"Another box on the path."** True, and the trade is the same one every gateway makes: a hop for an enforcement point. The film claims no latency numbers and neither does this post. (The ClickHouse film's single-take observations — 57 ms and 64 ms round trips through Minimal to a cloud database — are the only timing data in this batch, and they are observations, not benchmarks.)
- **"My ORM scopes work."** They do — inside that one app. The moment a second caller type arrives (a dashboard, an agent, a partner integration), the scope is a copy, and copies drift. The agent era is precisely the arrival of new caller types at speed.
- **"Prompts plus a careful tool list get you far."** The tool list is a real control; the prompt is not. The [Injection Gauntlet](../adk-injection-gauntlet/) tested both layers: the model refused every planted attack on its own — and a deliberately obedient agent that skipped model judgment entirely was still refused by the runtime, five for five.
- **"Centralizing policy centralizes failure."** Yes — which is why the order matters. The lock is checked first and fails closed; a misdeclared role cannot open what the lock keeps shut. And unlike the smeared version, a central mistake is at least *visible*: it is one declaration you can read, not four copies you have to diff.

## Where the analogy breaks

Analogies earn trust by admitting their edges. SDN centralizes *forwarding* decisions for infrastructure you own end to end; Minimal centralizes *access* decisions and leaves your database's own engine, indexes and query planner alone. SDN's controller programs devices below it; Minimal is itself on the data path, which is why "enforce on the path" is literal here. And networking's control plane took years of operational practice to trust — the honest version of this post's claim is that data access should start that journey, not that it has finished it.

## Caveats

- The film is an argument, not a demo: no metrics, no customers, nobody named (the "insight behind Nicira" tag appears on screen only, crediting the idea, not claiming the people).
- The six stages of policy drift it compresses are better experienced as the story in [the endpoint tragedy](../adding-one-endpoint-a-brief-tragedy/); the enforcement mechanism it gestures at is spelled out in [the check order post](../what-an-agent-passes-through/).
- The film is unpublished (placeholder embed above) and its narration has not yet had a human listen.

## Next

The mechanism behind "enforce on the path": [What an agent passes through before it touches your data](../what-an-agent-passes-through/). The pain of the smeared-policy world, told as a story: [Adding one endpoint: a brief tragedy](../adding-one-endpoint-a-brief-tragedy/). The declaration working against a real cloud database: [Lock a ClickHouse table, watch the 403](../minimal-on-clickhouse-cloud/).
