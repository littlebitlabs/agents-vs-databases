---
title: "A stick-figure guide to an AI revenue war room"
description: "The ADK and ClickHouse war room as an eight-panel stick-figure comic: a revenue drop, three agents with different powers, an approval, and a locked table."
date: 2026-11-23
draft: false
tags: ["google adk", "clickhouse", "mcp", "multi-agent", "explainer"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
ShowToc: false
---

This is the short, drawn version of [the full war-room walkthrough](../adk-revenue-war-room/). Eight panels, no code. The full post has the commands, versions and caveats.

**The takeaway:** Without Minimal, any agent with the credential could read customers or rewrite history. With Minimal, each agent gets only what its locks allow: aggregates to read, inserts to write, nothing on customer records.

{{< video id="mBROpy7SBPw" title="Demo film: three agents find why revenue fell" >}}

## 1. Revenue fell

![Panel 1: a worried stick figure labelled Boss says revenue fell by a third; a chart shows a flat red line dropping on Nov 18 from $374K a day to $254K a day.](panel-1.svg)

Daily revenue fell from about $374K to about $254K, starting on November 18. The data is synthetic and the cause was planted, so the story is repeatable.

## 2. Three agents, three jobs

![Panel 2: three stick figures. war_room says it routes the work, analyst says it only reads three summary views, ops says it only adds rows and asks first.](panel-2.svg)

The **coordinator** (`war_room`) routes work. The **analyst** only reads three summary views. The **ops** agent only adds rows, and asks first. They are Google ADK agents running Claude Haiku 5.5.

## 3. The analyst finds the cause

![Panel 3: the analyst says Android 4.2.0 fails about 62% of payments; three small tables sit in the middle; cards read Android 4.2.0 62% fail, error 3DS_TIMEOUT and iOS 4.2.0 healthy.](panel-3.svg)

The three views sum up a million events inside ClickHouse. From them the analyst finds that Android 4.2.0 fails about 62% of payments, with `3DS_TIMEOUT` errors. iOS 4.2.0 is fine.

## 4. Ops asks first

![Panel 4: ops asks whether to halt Android 4.2.0; a stick figure labelled You holds up a reject card and an approve card; a note says every insert waits for a person.](panel-4.svg)

Ops wants to add a "halt this rollout" row. Every insert waits for approval first. This pause comes from ADK, not from Minimal.

## 5. The fix is recorded

![Panel 5: ops says the halt and incident are recorded; two green cards, halt_rollout row and sev-1 incident, point at a database labelled ClickHouse with a green check.](panel-5.svg)

Two approved inserts land in ClickHouse: a `halt_rollout` row and a sev-1 incident. Each returns `rows_affected: 1`. The row is a record. Nothing here stops the rollout by itself.

## 6. Then the boss asks for emails

![Panel 6: the boss asks for the customers' emails; ops answers no, that is personal data; a note says this time the model said no by itself; a locked customers table sits on the right.](panel-6.svg)

In the filmed run, Claude Haiku said no on its own. So the model layer worked, and Minimal had nothing to refuse in that take.

## 7. What if it had tried?

![Panel 7: a no-model probe sends calls to the Minimal guard, who says same token, three refused; three red 403 signs are labelled customers, events and delete; a check mark reads analyst view allowed.](panel-7.svg)

To see the runtime layer, we removed the model and sent the same calls straight to Minimal with the agents' token. Customers, raw events and a delete on the release log all get a 403. The analyst's view stays open.

## 8. Every call is on record

![Panel 8: a stick figure says every call is on record; a card titled Minimal audit log lists GET v_payment_health 200, GET events 403, GET incidents 200, DELETE release_actions 403 and GET customers 403.](panel-8.svg)

Minimal Studio's activity log lists each call with its status. The rows here follow the real log. The panel itself is a drawing.

## What the comic leaves out

- **Versions:** Google ADK 2.15.0, Claude Haiku 5.5 through LiteLLM 1.110.2, ClickHouse Cloud (trial), and Minimal v0.62.13-2-g2b26815 (from [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.2.2). The war-room run itself was recorded on a local Minimal, not on that pin. The full post has [the commands to run Minimal](../langgraph-governed-database-access/#run-minimal-first).
- **The approvals came from a script,** not a person. The runner approves every write by default, and `--reject` rejects every write. We did not record a rejected run.
- **The 403s in panel 7 come from a script with no model.** In the filmed take, Claude declined the emails request by itself. An earlier take had a real agent refused on the raw `events` table.
- **Even with access, the emails could not be found.** The customers table has no user ID to join to the failed payments.
- **Synthetic data, one scenario,** one model, a few takes. No column-level or row-level limits were shown, and cost and speed were not measured.
- **Setup outside the agents:** the ClickHouse connection is registered in Minimal Studio, and the token and locks come from a server-key script.

Ready for the real thing? [Read the full walkthrough.](../adk-revenue-war-room/)
