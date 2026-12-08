---
title: "A stick-figure guide to a 2,000-bot flash sale"
description: "Seven panels on how one Minimal API sold 100 seats once each, refused every cheat, and let a Dify agent write the post-mortem: no app server, no raw rows."
date: 2026-11-23
draft: false
tags: ["dify", "mcp", "database access", "explainer"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Dify, Minimal, Postgres and ClickHouse boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [the full Ticketstorm post](../dify-ticketstorm/). Seven panels, no code. The full post has the diagrams, the real screenshots, the versions and the limits.

*Updated 5 December 2026 for Minimal 0.69.2.*

**The takeaway:** Without Minimal, you write and secure the whole backend yourself. With Minimal, one Custom API and role rules sold 100 of 100 seats, none twice, in the recorded run.

{{< video id="NfBB_b23qBI" title="Demo film: 2,000 bots attack a flash-sale backend" >}}

## 1. Two buyers, one seat

![Panel 1: two stick figures, Buyer A and Buyer B, both shout that seat 42 is theirs; between them a single chair numbered 42 under a sign reading last seat left.](panel-1.svg)

A flash sale has one nightmare: two people buy the last seat. With 100 seats and thousands of buyers, it is easy to sell a seat twice if the code checks first and writes second.

## 2. One API instead of a backend

![Panel 2: a buyer points at a clipboard held by a guard labelled Minimal, who says it is the whole backend, one API and a few rules; to the right stand two databases, Postgres and ClickHouse.](panel-2.svg)

In this demo, [Minimal](https://littlebitlabs.com) is the backend. There is no app server. One Custom API, `tickets/claim`, plus role rules. Postgres holds the seats and ClickHouse holds the attack log.

## 3. One statement

![Panel 3: the Minimal guard says lock a free seat, mark it sold, price it myself; four chairs numbered 41 to 44, with 42 red and locked and the others green; a card reads price 45 dollars from the server.](panel-3.svg)

The API is one SQL statement. It locks one free seat, marks it sold, and creates the order at the price stored on the server. The buyer never sets the price.

## 4. Two at once

![Panel 4: Buyers A and B stand near the Minimal guard, who says A gets 42 and B skips the locked one and gets 43; a card reads SKIP LOCKED; two red chairs with green ticks, 42 for A and 43 for B.](panel-4.svg)

When two buyers arrive together, one gets the seat and the other skips over the locked row and takes the next free seat. In Postgres this is `FOR UPDATE SKIP LOCKED`. The orders table also forbids two orders for the same seat.

## 5. A cheat

![Panel 5: a stick figure in sunglasses labelled Cheater says I will write my own order for one cent; the Minimal guard holds up a red 403 sign and says buyers can claim a seat but not write orders; a locked Postgres database stands behind.](panel-5.svg)

Buyers can claim a seat and read the catalog. They cannot write the `orders` table or change a seat. About 8% of the simulated buyers tried anyway, and the calls were refused.

## 6. The stress test

![Panel 6: a crowd of tiny stick figures labelled 2,000 bots faces the Minimal guard, who says one line, 100 seats; a scoreboard reads seats sold 100 of 100, oversold 0, cheats blocked 155, p99 latency 110 milliseconds, one recorded run, local.](panel-6.svg)

2,000 simulated buyers, run through 200 parallel workers, went for 100 seats. On the recorded live-board run: 100 of 100 seats sold, 0 oversold, 155 cheats blocked, p99 latency 110 ms. It was one run on one machine.

## 7. The post-mortem

![Panel 7: a stick figure with a Dify mark and an antenna asks to write the post-mortem; the Minimal guard holds a clipboard next to four cards named integrity, latency, summary and cheats, labelled totals only, no raw rows; a ClickHouse database stands at the right.](panel-7.svg)

The attempts were logged to ClickHouse. A Dify agent then called four read-only totals APIs through Minimal and wrote the report. In the recording it says 100 of 100 seats were sold, nobody was sold a seat twice, and none of the 163 cheat attempts in that log got through (the 64 seat overwrites in it may have failed as bad calls; see below). The agent has no tool that reads raw rows.

## What the comic leaves out

- **Versions:** Dify Community Edition 1.20.0, Claude Sonnet 5.5 in the Dify agents, and, for the recordings, Minimal v0.62.13-2-g2b26815 from [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.2.2. The Ticketstorm recordings were made on a local stack and the exact Minimal build was not noted. The full post has [the commands to run Minimal](../langgraph-governed-database-access/#run-minimal-first).
- **Recorded runs, not a benchmark.** The 155 cheats are from the live board. The 163 are from the log in ClickHouse, a separate run. Its attack script sent the seat overwrite with the wrong argument, so we cannot show those 64 were refused by permissions.
- **Run again on 0.69.2:** 100 of 100 seats sold, 0 oversold, 158 cheats refused with a 403, after unlocking table read on the catalog. The film and panels were not redone.
- **Not 2,000 at the same instant.** The load script uses 200 parallel workers.
- **The log is loaded by a script,** after the run. Minimal does not write it on its own.
- **The post-mortem agent uses a builder-level token.** The "totals only" limit is its tool list, not a least-privilege role.
- **Setup outside the chat:** the organisation, project, ClickHouse attachment and tokens come from a provisioning step that cannot be done over MCP.
- **Not shown or not tested:** a database-side count of orders after the run, an attempt to break the claim statement, and the agent's answer when asked for raw buyer records.

Ready for the real thing? [Read the full Ticketstorm post.](../dify-ticketstorm/)
