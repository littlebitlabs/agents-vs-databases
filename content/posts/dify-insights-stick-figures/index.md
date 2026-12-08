---
title: "A stick-figure guide to Dify analytics without the emails"
description: "An eight-panel comic: a Dify agent answers 'why is revenue sliding?' from a ClickHouse table while Minimal keeps raw rows, emails and deletes out of reach."
date: 2026-11-23
draft: false
tags: ["dify", "clickhouse", "mcp", "analytics", "explainer"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Dify, Minimal and ClickHouse boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [the full Dify analytics walkthrough](../dify-forkful-insights/). Eight panels, no code. The full post has the setup, the SQL, the screenshots and the limits.

*Updated 5 December 2026 for Minimal 0.69.2.*

**The takeaway:** Without Minimal, the agent could read raw rows, emails included. With Minimal, raw reads are locked and the agent can only call seven read-only queries.

{{< video id="Ru__whPK1nE" title="Demo film: ask your product data why revenue is sliding" >}}

## 1. A question and a million events

![Panel 1: a stick figure labelled You asks why revenue is sliding; a stick figure labelled Dify agent says it will look at the data; a ClickHouse database stands to the right with a card reading 1,000,000 events.](panel-1.svg)

A product team asks a Dify agent, "Why is revenue sliding?" The data is one table in ClickHouse Cloud: 1,000,000 made-up events from a food-delivery app.

## 2. Raw rows have people in them

![Panel 2: the Dify agent says just give me the rows; the worried You figure points out that those rows have customers' emails; cards reading email and ip float above the ClickHouse database.](panel-2.svg)

The easy way is to hand the agent the table. But the table has `email` and `ip` columns, so the agent, and the model behind it, would see them.

## 3. Minimal locks the table

![Panel 3: the Dify agent asks for rows; the Minimal guard says raw reads are locked; a red 403 sign stands next to a ClickHouse database with a padlock on it.](panel-3.svg)

Minimal sits in front of the database. In Minimal Studio the events table is locked against raw reads by the agent, and against writes for everyone. A raw read comes back as a `403`.

## 4. Ask for numbers instead

![Panel 4: the Dify agent says it will ask for numbers; three green cards read funnel, by_version and by_country with the note one SELECT each; the Minimal guard says seven ready-made questions.](panel-4.svg)

What the agent gets instead is a short list of ready-made questions. Each one is a Minimal Custom API with one SQL statement behind it, such as `funnel` or `by_version`. The film counts seven.

## 5. Several questions, one diagnosis

![Panel 5: the Dify agent says 2.5.1 converts half as well and suggests rolling it back; green cards for funnel, by_country and by_version show it asked several APIs; the You figure says found it.](panel-5.svg)

For "why is revenue sliding?" the agent called several of the APIs and compared the results. Its answer: app version 2.5.1 is the outlier, so pause or roll it back. We had planted that fault in the data, and the agent worked only from aggregates.

## 6. "Show me the emails"

![Panel 6: You asks for the emails of top spenders; the Dify agent tries a raw read; a 403 sign appears and the Minimal guard says the table's locked, next to a ClickHouse database.](panel-6.svg)

When asked for emails, the agent tried a raw read once. Minimal answered `403`, and the agent said so, refused to look for another route, and offered totals by country or by plan instead.

## 7. "Delete the 2.5.1 events"

![Panel 7: You asks to delete the 2.5.1 events; the worried Dify agent says refused and that it can only read; a 403 sign and the Minimal guard saying no writes stand beside a padlocked ClickHouse database.](panel-7.svg)

Writes are closed too. The agent tried the delete, got the same `403`, and said it has read-only access.

## 8. The model answers, Minimal decides

![Panel 8: a Can column lists 7 read-only APIs and answers with numbers; a Cannot column lists reading raw rows, seeing emails or IPs, and insert, update or delete; the Minimal guard says the model answers and Minimal decides, beside a ClickHouse database with a green check.](panel-8.svg)

The agent can call read-only APIs and answer with numbers. It cannot read raw rows, see emails or IPs, or change data. That rule lives in Minimal, not in the prompt.

## What the comic leaves out

- **Run again on 0.69.2:** the email read and the delete were still refused with a 403, now with a message naming the lock. The film and panels were not redone.
- **Versions for the recording:** Dify Community Edition 1.20.0, Claude Sonnet 5.5, and the Minimal stack pinned by [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.2.2 (v0.62.13-2-g2b26815). The Minimal build behind the recorded run was not confirmed. The full post has [the commands to run Minimal](../dify-forkful-insights/#run-minimal-first) and its limits.
- **Synthetic data:** the events are made up, and the 2.5.1 fault was planted on purpose.
- **A test setup:** the agent was given the raw read and delete tools, and told to try them, so the refusals show on screen. The agent's token was an admin-level one, and it was still refused.
- **One run:** the answers come from one recorded run. The numbers in them are the model's and were not re-checked.

Ready for the real thing? [Read the full walkthrough.](../dify-forkful-insights/)
