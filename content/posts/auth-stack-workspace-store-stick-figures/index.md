---
title: "A stick-figure guide to the workspace store"
description: "What the resolver keeps in Postgres, as a five-panel comic: workspaces and token hashes, never passwords or raw tokens, and a Ledger that says no when it is down."
date: 2026-12-07T06:50:00Z
draft: false
tags: ["minimal", "postgres", "authentication", "explainer"]
series: ["Inside the Auth Stack"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Gateway, Resolver and Postgres boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [The workspace store: what Postgres keeps](../auth-stack-workspace-store/). Five panels, no code.

Prefer video? [Watch the film](https://youtu.be/0RSbPad9838).

The Ledger is the resolver's own Postgres. It is not your data and not the engine's database.

**The takeaway:** The Ledger knows which workspaces exist and which minted tokens are live. It holds nothing that would help anyone sign in.

## 1. Is acme in the book?

![Panel 1: the ID checker asks is acme in the book? A database labelled Ledger, and a card reading acme active, globex suspended.](panel-1.svg)

On every request, the resolver looks up the workspace the gateway named.

## 2. What it keeps, and what it never keeps

![Panel 2: the Ledger, two blue cards reading workspaces and token hashes, two red cards reading passwords and raw tokens struck through, and the caption what the Ledger keeps, and what it never keeps.](panel-2.svg)

Two tables: workspaces, and the hashes of minted tokens. No passwords. No raw tokens.

## 3. Shown once

![Panel 3: a stick figure labelled Admin holds a yellow card reading mk_7f2c… viewer and says shown once, copy it now; an arrow points to the Ledger, which holds a blue card reading sha256: a3f9….](panel-3.svg)

A minted `mk_` token is printed once. The Ledger keeps only its sha256 hash.

## 4. Suspended means suspended

![Panel 4: an agent labelled Globex agent holds a passport; the ID checker holds a red 403 sign and says globex is suspended, workspace_suspended; the Ledger stands on the right.](panel-4.svg)

A suspended workspace refuses every request with `403 workspace_suspended`, until someone resumes it.

## 5. A sleeping Ledger means no

![Panel 5: the worried ID checker, arms up, beside a red 503 sign, says the Ledger isn't answering, so: no; the Ledger has z z z above it.](panel-5.svg)

If Postgres does not answer, the resolver refuses with `503`. It never falls back to "let everyone in".

## What the comic leaves out

- **The CLI:** workspaces are rows, added and bound with `resolver workspace`, no restart. See [workspaces move to Postgres](../workspace-store-db-first/).
- **Tenant bindings:** a workspace can be bound to a tenant at a provider. See [tenancy, every combination](../workspace-tenancy/).
- **An outage fallback:** a workspace file can answer while Postgres is down, but it cannot bring back a suspended workspace.
- **The code:** the two tables are in [internal/pgstore/sql](https://github.com/littlebitlabs/minimal-auth-resolver/tree/main/internal/pgstore/sql) of [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver).

Ready for the real thing? [Read the full post.](../auth-stack-workspace-store/)
