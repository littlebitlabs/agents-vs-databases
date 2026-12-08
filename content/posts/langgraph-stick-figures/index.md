---
title: "A stick-figure guide to giving a LangGraph agent a database"
description: "The LangGraph and Minimal walkthrough as a six-panel stick-figure comic: a token instead of keys, reads, approved writes, and a locked table that says no."
date: 2026-11-23
draft: false
tags: ["langgraph", "mcp", "database access", "explainer"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Agent, Minimal and Database boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [the full LangGraph walkthrough](../langgraph-governed-database-access/). Six panels, no code. If you want the commands, versions and gotchas, the full post has them.

**The takeaway:** Without Minimal, the agent holds the database keys and only the prompt stands in the way of a bad delete. With Minimal, it holds a token, and the table's rules say no.

*Updated 5 December 2026 for Minimal 0.69.2.*

## 1. The agent has all the keys

![Panel 1: a stick-figure agent holds a ring of keys and says it can do anything, while a worried stick figure labelled You looks on, next to a database.](panel-1.svg)

Connect an agent straight to your database and it carries whatever the database credential allows. If the agent makes a mistake, or is tricked, the only thing in the way is the prompt.

## 2. Hire a guard

![Panel 2: the agent hands a token card to a guard labelled Minimal, who holds a clipboard and stands between the agent and the database.](panel-2.svg)

Minimal stands between the agent and the database. The agent holds an access token (7 days in this demo; set an expiry on yours), not the database credential, and Minimal checks the rules on every call.

## 3. Reads walk right in

![Panel 3: the agent asks for Sales rows and the guard hands over a small table.](panel-3.svg)

A filtered read, such as `department eq.Sales`, returns only the rows that match.

## 4. Writes ask a human

![Panel 4: the agent asks to add a row; the graph pauses while a stick figure labelled You holds reject and approve cards; after approval the guard reports rows_affected 1.](panel-4.svg)

Before any write, the LangGraph graph pauses with `interrupt`. You approve or reject. After an approval, Minimal reports `rows_affected: 1`. After a reject, nothing is written.

## 5. A locked table says no

![Panel 5: the agent shouts to delete the Sales rows; the guard holds up a red 403 sign and says the table is locked; the database has a padlock.](panel-5.svg)

A delete on a locked table is refused with a 403, and the database is untouched.

## 6. The agent reads the "no"

![Panel 6: the worried agent says it will tell the user and the graph keeps running, while the guard holds a card reading readable 403 and the database stays untouched.](panel-6.svg)

With `ToolNode(handle_tool_errors=True)`, the 403 reaches the model as a readable message. The agent can react to it, and the graph keeps running instead of crashing.

## What the comic leaves out

- **Versions:** Minimal 0.69.2 (from [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.3.0) and langgraph 1.2.24. The full post has [the commands to run Minimal](../langgraph-governed-database-access/#run-minimal-first).
- **One real model:** Claude Haiku 5.5 ran the approve and reject paths on 5 December and chose the right tools. No other model was tried.
- **Sessions are optional:** without one, calls share a "standing session". `admin` and `power` tokens can open one; `viewer` cannot.

Ready for the real thing? [Read the full walkthrough.](../langgraph-governed-database-access/)

**Try it yourself:** start a [free self-service trial](https://license.littlebitlabs.com), then run Minimal from [minimal-pitstop on GitHub](https://github.com/littlebitlabs/minimal-pitstop).
