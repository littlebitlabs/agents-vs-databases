---
title: "A stick-figure guide to giving a Dify workflow a database"
description: "The Dify and Minimal walkthrough as an eight-panel stick-figure comic: the Docker bouncer, one token, a refusal that looks like success, and the fix."
date: 2026-11-23
draft: false
tags: ["dify", "mcp", "database access", "explainer"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Dify, Minimal and Database boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [the full Dify walkthrough](../dify-governed-database-access/). Eight panels, no code. The full post has the commands, versions and gotchas.

**The takeaway:** Without Minimal, the password sits in the app and a bad delete runs. With Minimal, the app holds a token, a locked table answers 403, and one check in the workflow catches it.

*Updated 5 December 2026 for Minimal 0.69.2.*

{{< video id="Ae6SVb6ey_s" title="Demo film: describe an app, get a governed backend" >}}

## 1. Dify wants the password

![Panel 1: a stick figure labelled Dify workflow holds a card reading DB password and says it will just paste it in, while a worried stick figure looks on.](panel-1.svg)

The quick way to give a Dify workflow a database is to paste the database password into the app. From then on, whatever that credential allows, the workflow can do.

## 2. A box with a bouncer

![Panel 2: inside a dashed Docker box, Dify asks about host.docker.internal; a stick figure with sunglasses labelled SSRF proxy says private addresses are not on the list; outside the box, a guard labelled Minimal stands in front of a database.](panel-2.svg)

Dify runs in Docker and Minimal runs on your machine at `127.0.0.1`, so Dify has to go out through `host.docker.internal`. Dify's SSRF proxy is the bouncer: it blocks private addresses with a 403 unless they are on its list.

## 3. Put the host on the list

![Panel 3: the SSRF proxy holds a guest-list clipboard and lets Dify through; Dify holds an LB-Access-Token card and an optional X-Session-Id card; the Minimal guard welcomes it and mentions 116 tools.](panel-3.svg)

One line, `SSRF_PROXY_ALLOW_PRIVATE_IPS`, allows the Docker Desktop host gateway. Dify then connects with the `LB-Access-Token` header (`X-Session-Id` is optional), and the tool list shows 116 tools.

## 4. Pick a few tools

![Panel 4: the Minimal guard stands by a wall of 116 small squares; Dify picks six of them; cards show that all 116 cost about 66k tokens and six cost about 3.6k.](panel-4.svg)

All 116 tools cost about 66k tokens of context. Six hand-picked tools cost about 3.6k (measured on the older build), which is plenty for most workflows.

## 5. Read some rows, add one

![Panel 5: Dify asks to read some rows and add one; the guard hands over a small table and a card reads rows_affected 1.](panel-5.svg)

A read returns rows from your table. An insert returns `rows_affected: 1`. Both go through Minimal, so the permissions apply.

## 6. A "no" that looks like a "yes"

![Panel 6: Dify proudly shows a green node card reading succeeded and says all green; the Minimal guard holds a red 403 sign and says the refusal is only in the text.](panel-6.svg)

When Minimal refuses a call, Dify still marks the node as **succeeded**. The 403 is only in the text of the output, so a workflow that only looks at node status will carry on as if nothing happened.

## 7. Add a check

![Panel 7: Dify says it now reads the text for a 403; an if/else diamond asking has 403 sends the workflow to a red Refused card or a green Continue card.](panel-7.svg)

Add an if/else node that checks the output text for the 403. Send that branch to your own handling, and let the other branch continue.

## 8. Bonus: let an agent build it

![Panel 8: a Dify chatflow with a hard hat proposes a plan; a stick figure labelled You holds an approve card; the guard shows a 403 sign against a direct insert into orders from a customer, who succeeds by calling orders/place instead.](panel-8.svg)

We also ran a Dify chatflow that plans a backend, pauses until you reply `approve`, then builds it on an empty Postgres database through Minimal. A check run as the `customer` role found that a direct insert into `orders` is refused, while the `orders/place` custom API works and the server sets the total.

## What the comic leaves out

- **Versions:** Dify Community Edition 1.20.0 and Minimal 0.69.2 (from [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.3.0) for panels 1 to 7. Panel 8's chatflow was run again on 0.69.2: it needed one change to its Govern prompt (unlock table read on the public tables), then the customer checks passed. The full post has [the commands to run Minimal](../dify-governed-database-access/#run-minimal-first).
- **No LLM in the basic workflow:** panels 1 to 7 use tool nodes only. Panel 8 used Claude Sonnet 5.5 agents.
- **Setup outside the chat:** the organisation, project, space and tokens came from a provisioning step that cannot be done over MCP.

Ready for the real thing? [Read the full walkthrough.](../dify-governed-database-access/)
