---
title: "A stick-figure guide to the governed path"
description: "Why people build rogue CSV extracts, and why they stop when the sanctioned path is instant: a seven-panel comic about security that comes from convenience."
date: 2026-11-23
draft: false
tags: ["minimal", "security", "governance", "explainer"]
series: ["Ripple Effects"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "One decision, Minimal and Database boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [the full essay](../governed-path-easiest-path/). Seven panels, no code.

**The takeaway:** When the official path takes a sprint, data leaks out of a window with no audit trail. When the governed path is instant, the window goes unused — and every call writes an audit row.

## 1. The queue and the window

![Panel 1: a closed door labelled Official door with a card reading "ticket, sprint..."; three stick figures queue in front of it, one saying they are still waiting for the endpoint; at the right, a cheerful figure climbs toward an open window holding a CSV card, saying they will just export it.](panel-1.svg)

Exposing a table through a conventional stack is an engineering project: a ticket, a backlog, a sprint. While the queue waits at the door, whoever needs the data finds a window.

## 2. The rogue path, fully grown

![Panel 2: an analyst says "It's just a copy" next to cards reading "CSV on a laptop" and "cron to spreadsheet"; a clipboard crossed out in red is labelled "no audit trail"; a worried figure labelled You asks "Who else has this?"](panel-2.svg)

The window has no queue. It also has no permissions, no audit trail, and no offboarding — a departed employee's cron job keeps copying the table every night.

## 3. The governed door opens instantly

![Panel 3: an analyst asks "May I read orders?"; the Minimal guard with a clipboard answers "Allowed. Here you go." next to a green card reading "a decision, not a project"; above the database, the window is sealed with planks and labelled unused.](panel-3.svg)

With one governed layer, exposing data is a permission decision, not a project. When the sanctioned path is faster than building the extract, the window loses its point. Nobody polices it shut; it just goes unused.

## 4. Who touched this record?

![Panel 4: an auditor asks "Who touched this record?"; the Minimal guard holds an audit book and answers "One query." next to a green card reading "one row per call", with the database behind.](panel-4.svg)

Every call through the governed layer writes an audit row. "Who touched this person's data" stops being an evidence hunt across teams and becomes a query on one record.

## 5. The missing check

![Panel 5: a column of hand-written endpoint cards, /users and /orders with auth checks and /table-61 marked "no check!" under the label "one forgot"; the Minimal guard with a green check says "Same check, every table."](panel-5.svg)

Hand-written endpoints re-implement the same checks over and over, and one of them eventually forgets. One engine checks every table the same way, structurally — there is no handler left to forget it in.

## 6. The security questionnaire

![Panel 6: a reviewer with a clipboard asks "How is data access controlled?"; a figure labelled You answers "One layer. Per-table rules. An audit row per call." while the Minimal guard stands by with a green check.](panel-6.svg)

The hardest row of every security questionnaire gets a one-sentence answer instead of an inventory exercise across services.

## 7. The honest caveat

![Panel 7: the Minimal guard, holding three padlocks, warns "One wrong template covers many tables."; cards read "review the rules" and "keep approvals fast"; a figure labelled You studies a clipboard, saying "The new critical skill."](panel-7.svg)

One permission template now covers many tables, so a wrong one fails in bulk — reviewing the rules becomes the critical skill. And the approval queue must stay fast, or the old backlog returns in a new costume.

## What the comic leaves out

- **Evidence status:** this comic draws the reasoning of an essay, not a measured run. The one verified number behind it is **about 90% less code** for the same data surface; the security and shadow-IT effects are what should follow on that model, and none of them are benchmarked yet.
- **The other caveats:** an engine upgrade touches everything at once (fewer, bigger risks), and a misconfigured template has a wide blast radius. The full essay's [honest limits](../governed-path-easiest-path/#the-honest-limits) section spells them out.
- **The enforcement actually running:** [the injection gauntlet](../adk-injection-gauntlet/) shows a locked table refusing attacks, with versions and commands.

Ready for the full argument? [Read the essay.](../governed-path-easiest-path/)
