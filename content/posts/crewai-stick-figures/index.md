---
title: "A stick-figure guide to giving a CrewAI crew a database"
description: "The CrewAI and Minimal walkthrough as a seven-panel comic: one token, seven tools, a write that waits for a yes, and a reviewer who checks for real."
date: 2026-11-23
draft: false
tags: ["crewai", "mcp", "database access", "explainer"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "CrewAI, Minimal and Database boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [the full CrewAI walkthrough](../crewai-governed-database-access/). Seven panels, no code. The full post has the commands, versions and gotchas.

**The takeaway:** Without Minimal, the crew holds the password and a bad write runs. With Minimal, the crew holds a token, your hook pauses every write, a locked table answers 403 even after a yes, and the reviewer's read-back catches false claims.

*Updated 5 December 2026 for Minimal 0.69.2.*

## 1. The crew wants the password

![Panel 1: two stick figures labelled Analyst and Reviewer, each with a small CrewAI mark; the analyst holds a card reading DB password and says they will just take the database password, while a worried figure labelled You asks if each of them gets one.](panel-1.svg)

A CrewAI crew is several agents working one after another. The quick way to give them a database is to share the password. Then every agent in the crew can do whatever that credential allows.

## 2. A token instead

![Panel 2: the analyst holds two cards, LB-Access-Token and an optional X-Session-Id; a guard labelled Minimal with a clipboard says the token checks out; a database stands to the right.](panel-2.svg)

With Minimal in between, the crew gets an access token (it expires after 7 days), not a password. A session id is optional. Minimal checks the token on every call before anything reaches the database.

## 3. Pick a few tools

![Panel 3: the Minimal guard stands by a wall of 116 small squares with 7 highlighted; cards show all of them cost about 61k tokens, measured on the older list, and 7 cost about 5.8k; the analyst says seven will do.](panel-3.svg)

Minimal offers 116 tools. The older 115-tool list cost about 61k tokens of model context. The crew filters down to the 7 it needs, about 5.8k.

## 4. A write waits for a yes

![Panel 4: the analyst asks to insert the new hire; inside a dashed box labelled before_tool_call, a figure labelled You stands between block and approve cards; an arrow leads to the Minimal guard and a card reading rows_affected 1, with a database behind.](panel-4.svg)

CrewAI has a hook that runs before every tool call. Point it at the write tools and it pauses the crew until a person says yes or no. After a yes, Minimal reports `rows_affected: 1`.

## 5. The reviewer checks for real

![Panel 5: the analyst says row added; the reviewer, wearing dark glasses, says it will read the row back itself; the Minimal guard holds a small table and a green card reads PRESENT.](panel-5.svg)

The second agent trusts nothing. It reads the row back through Minimal with a read-only call. The row is there, so the verdict is `PRESENT` — based on a real read, not the analyst's word.

## 6. A no means nothing happened

![Panel 6: You holds a block card; the worried analyst stands under a card reading Tool execution blocked by hook; the reviewer holds an empty-brackets card and says the read-back is empty, ABSENT.](panel-6.svg)

When the person blocks the write, the agent sees "Tool execution blocked by hook" and nothing reaches the database. The reviewer's read comes back empty: `ABSENT`. A weak model could still claim it wrote the row; the read-back is what catches it.

## 7. Locked means locked

![Panel 7: the analyst shouts delete the old Sales rows; You says approved; the Minimal guard holds a red 403 sign and says the table is locked even after a yes; the database wears a padlock and a green check reads untouched.](panel-7.svg)

The hook is your rule; the table permissions are Minimal's. A delete on a locked table is refused with a 403 even when the approval said yes. The refusal comes back as text the agent can read, and the crew carries on.

## What the comic leaves out

- **Versions:** CrewAI 1.15.44 (with crewai-tools[mcp] 1.15.44, mcpadapt 0.1.20, mcp 1.30.0, Python 3.12.12) and Minimal 0.69.2 (from [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.3.0). The LangGraph post has [the commands to run Minimal](../langgraph-governed-database-access/#run-minimal-first).
- **This story is the scripted run.** A real model (Claude Haiku 5.5) could not insert or filter with CrewAI 1.15.44's tool schemas; [details](../crewai-governed-database-access/#what-we-did-not-test-and-the-limits).
- **Optional step:** for its own audit record, open a session with one plain `start_ai_session` call (about 6 lines of glue) before the crew starts.

Ready for the real thing? [Read the full walkthrough.](../crewai-governed-database-access/)
