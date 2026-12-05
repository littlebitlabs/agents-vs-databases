---
title: "A stick-figure guide to giving a Langflow flow a database"
description: "The Langflow and Minimal walkthrough as a seven-panel comic: the SSRF guard, a hand-made session id, an array that became a dict, and a 110-line fix."
date: 2026-11-23
draft: false
tags: ["langflow", "mcp", "database access", "explainer"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
ShowToc: false
---

This is the short, drawn version of [the full Langflow walkthrough](../langflow-governed-database-access/). Seven panels, no code. The full post has the commands, versions and gotchas.

**The takeaway:** In a visual builder the flow is the app, and anyone can wire a node to the database. With Minimal the node holds a token instead of the password, and a delete on a locked table fails the node with a readable 403.

*Update, December 2026: newer Minimal needs only the token; the pasted session id in this comic is no longer required.*

## 1. The flow is the app

![Panel 1: a stick figure labelled flow editor, with a Langflow mark, holds a card reading DB password and says it wired a new node to the database, while a worried stick figure asks if anyone can drag that.](panel-1.svg)

In Langflow the canvas is the program. Anyone who can edit the flow can drag a node and point it at your database, and the quick way to do that is to paste the database password into the node.

## 2. A guard inside the box

![Panel 2: inside a dashed Docker box, a Langflow figure asks about host.docker.internal port 3046; a figure with dark glasses labelled SSRF guard says private addresses are blocked; outside the box, a guard labelled Minimal stands next to a database.](panel-2.svg)

Langflow runs in Docker and Minimal runs on your machine, so Langflow has to call out through `host.docker.internal`. Langflow's own SSRF protection blocks private addresses for MCP URLs until you allow that host with one environment variable, `LANGFLOW_SSRF_ALLOWED_HOSTS`.

## 3. Two headers, 115 tools

![Panel 3: the SSRF guard holds a clipboard and lets Langflow through; Langflow holds LB-Access-Token and X-Session-Id cards with a note that the id was made elsewhere; the Minimal guard welcomes it and mentions 115 tools.](panel-3.svg)

With the host on the list, Langflow's built-in MCP Tools node connects with two headers, `LB-Access-Token` and `X-Session-Id`, and lists 115 tools. One catch: the built-in node cannot create the session id, so you make it outside Langflow and paste it in.

## 4. The array that became a dict

![Panel 4: the Langflow built-in node offers a list of rows to insert; an arrow shows the list arriving squashed into a single dict; the Minimal guard says that's a dict, not a list, next to a card reading expects array, got dict.](panel-4.svg)

The second catch. `auto_insert_rows` takes `rows`, an array of objects. The built-in node collapses that field into one dict on the way out, and Minimal refuses it: "Parameter 'rows' expects array (list) but received dict". Reads work; writes that take lists do not.

## 5. A 110-line fix

![Panel 5: a stick figure with a hard hat labelled custom component says it opens the session itself and retries once; a wall of 115 small squares with 7 highlighted; cards show all 115 cost about 61k tokens and 7 cost about 4.9k; an agent figure says seven is plenty.](panel-5.svg)

One custom component, about 110 lines of Python, fixes both catches: it opens the Minimal session itself, opens a new one and retries once if the session is lost, and sends arrays as arrays. It also hands an Agent node a 7-tool subset, about 4.9k tokens of context instead of about 61k for all 115.

## 6. A refusal that looks like a refusal

![Panel 6: the Langflow figure points at a red card reading node FAILED and says the message explains why; the Minimal guard holds a red 403 sign and says the table is locked; the database wears a padlock.](panel-6.svg)

A delete on a locked table comes back as a 403, and Langflow **fails the node** with Minimal's own message. That is better than Dify, which [marks the refused node as succeeded](../dify-stick-figures/). The flow sees the reason and can react.

## 7. Locked stays locked

![Panel 7: a stick figure asks if anyone can still edit the flow; the Minimal guard answers that the locked tables stay locked anyway; the database has a padlock and a green check labelled untouched.](panel-7.svg)

Anyone can still edit the flow. That is the point of a visual builder. With Minimal in between, the permissions live in the runtime, so whatever the flow draws, a locked table answers 403 and the data stays put.

## What the comic leaves out

- **Versions:** Langflow 1.13.3 (Docker) and Minimal v0.62.13-2-g2b26815 (from [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.2.2). The full post links [the commands to run Minimal](../langgraph-governed-database-access/#run-minimal-first).
- **No LLM:** no model key was configured, so no Agent run. The tools were called through flow nodes and by script; panel 5's agent shows the intended wiring, not a tested run.
- **The UI was not clicked:** the same REST endpoints Langflow's UI uses were driven by script.
- **Smaller gotchas:** tokens last 7 days, Langflow caches credentials per server name, and the `/run` API needs an API key even with auto-login.

Ready for the real thing? [Read the full walkthrough.](../langflow-governed-database-access/)
