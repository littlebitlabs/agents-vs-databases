---
title: "A stick-figure guide to giving an ADK agent a database"
description: "The Google ADK and Minimal walkthrough as a seven-panel comic: an agent that asks first, then gets told no by a locked delete, even after the human says yes."
date: 2026-11-23
draft: false
tags: ["google adk", "mcp", "database access", "explainer"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Google ADK, Minimal and Database boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [the full Google ADK walkthrough](../adk-governed-database-access/). Seven panels, no code. The full post has the commands, versions and gotchas.

Our example is Rosterly, a staffing copilot for a small cafe group.

**The takeaway:** Without Minimal, a human's yes is the last gate. With Minimal, even an approved delete is refused when the table is locked.

*Updated 5 December 2026 for Minimal 0.69.2.*

{{< video id="sKhHnnAkBUk" title="Demo film: an agent that must ask first" >}}

## 1. The agent wants the password

![Panel 1: a stick figure labelled ADK agent holds a key and says it will keep the database password because it is handy, while a worried stick figure labelled Cafe owner asks, even for deleting?](panel-1.svg)

The quick way to give an agent a database is to hand it the database password. From then on, whatever that password allows, the agent can do.

## 2. A token, and a session if you want one

![Panel 2: the ADK agent holds two cards reading LB-Access-Token and X-Session-Id and says ADK adds the session id; a guard labelled Minimal with a clipboard says checked, come in.](panel-2.svg)

With Minimal, the agent holds a token instead. A session id is optional; adding one gives each conversation its own audit record. ADK has a built-in hook, `header_provider`, that adds it.

## 3. Seven tools, not 116

![Panel 3: the Minimal guard says 116 tools on the shelf; a grid of 116 small squares has four green ones and three yellow ones; cards read 4 read tools and 3 write tools, ask first; the agent says just these 7.](panel-3.svg)

Minimal offers 116 tools, about 65k tokens of context. The agent gets seven: four to read and three to write. Seven tools is about 6.6k tokens. None of the seven changes permissions or locks.

## 4. A read needs no approval

![Panel 4: the ADK agent asks who is on the Kitchen team; the Minimal guard says team equals Kitchen, four rows, and hands over a small table; a card reads no approval.](panel-4.svg)

Asked about the Kitchen team, the model chose the read tool and the `team: eq.Kitchen` filter itself. Four rows came back. Reads go straight through.

## 5. A write waits for you

![Panel 5: the agent asks to add Priya to staff; inside a dashed box labelled ADK pauses here, a stick figure labelled You chooses between reject and approve; after approval the Minimal guard shows rows_affected 1.](panel-5.svg)

The write tools sit behind ADK's `require_confirmation`. The agent stops, shows you the exact call, and waits. After the approval, Minimal reports `rows_affected: 1`.

## 6. Approved, and still refused

![Panel 6: the agent asks to delete the worked shifts; the stick figure You has an approved card; the Minimal guard holds a red 403 sign and says delete is locked, even for admin; the database has a padlock.](panel-6.svg)

Next the agent asks to delete the worked shifts, and the human approves. But the delete verb on that table is locked in Minimal, so the answer is `403 Forbidden`, even for the `admin` role.

## 7. The agent explains

![Panel 7: the worried agent says it could not delete them, Minimal refused with a 403 and nothing was removed; the guard holds a readable 403 card; the locked database has a green check and the word untouched.](panel-7.svg)

The 403 arrives as a normal tool result. The model reads it, says what was refused and why, and lists the three rows that are still there. The human can say yes. Minimal still decides.

## What the comic leaves out

- **Versions:** Google ADK 2.15.0 (Python 3.12), Claude Haiku 5.5 through LiteLLM 1.110.2, and Minimal 0.69.2 (from [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.3.0) for the 5 December retest. The saved runs behind the panels used v0.62.13-2-g2b26815; the film was recorded again on 0.69.2. The full post has [the steps to run Minimal](../langgraph-governed-database-access/#run-minimal-first).
- **Local and synthetic:** a local stack with made-up staff records.
- **Real model, real transcripts:** panels 4 to 7 follow saved runs of the real model. The approvals in those saved runs came from a `--yes` flag, not from a person typing.
- **Setup outside the chat:** the sample database, the token and the delete lock came from a one-time setup with the Minimal server key. The agent cannot change them over MCP.
- **Real model on 0.69.2:** the three demo lines and the approval gate were run again; [limits](../adk-governed-database-access/#what-we-did-not-test-and-the-limits).
- **Not tested:** non-admin roles beyond opening a session, expiry in the middle of a run, `adk web`, and models other than Claude Haiku 5.5. We did not query the table again after the refused delete.
- **The film:** an 80-second version exists. Its terminal scenes are styled replays of real runs on Minimal 0.69.2, not screen recordings.

Ready for the real thing? [Read the full walkthrough.](../adk-governed-database-access/)
