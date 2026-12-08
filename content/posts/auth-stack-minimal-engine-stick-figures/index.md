---
title: "A stick-figure guide to the Minimal engine"
description: "Why the Minimal engine has no sign-in code, as a six-panel comic: the Librarian trusts the Doorman's slip, has no side door, and applies the role."
date: 2026-12-07T06:48:00Z
draft: false
tags: ["minimal", "rbac", "rest api", "explainer"]
series: ["Inside the Auth Stack"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Gateway, Minimal and Database boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [The Minimal engine: no sign-in code, on purpose](../auth-stack-minimal-engine/). Six panels, no code.

Prefer video? [Watch the film](https://youtu.be/9uNsCwQVOlY).

The Librarian is the Minimal engine. It serves the REST API and MCP tools from your database.

**The takeaway:** The Librarian checks roles, not passports. That is safe because the only way to reach it is through the Doorman.

## 1. No passport checks, ever

![Panel 1: the Librarian, arms out, next to a row of books, says I don't check passports, never have; a card reads no passwords, no sign-in code, just roles and rules.](panel-1.svg)

The engine has no sign-in code. It does not check your provider's token; the ID checker does.

## 2. A slip from the Doorman

![Panel 2: the Doorman holds a green card reading X-Org-ID: acme, X-User-ID: 00u…, X-User-Roles: viewer; the Librarian says a slip from the Doorman, that I trust.](panel-2.svg)

It trusts the identity headers the gateway passes on, and only those. The gateway copied them from the resolver's answer.

## 3. No side door

![Panel 3: the Agent asks is there a side door? A dark door marked private has a padlock; the Librarian says no, only the front door reaches me.](panel-3.svg)

Trusting headers is only safe because the engine sits on a private network. Anyone who could reach it directly could claim to be anyone.

## 4. Viewers may read

![Panel 4: the Librarian holds out a small table and says viewers may read orders, here they are; the Agent has a green check above it.](panel-4.svg)

The table's permission template meets the caller's role. `viewer` may read `orders`.

## 5. Viewers may not delete

![Panel 5: the surprised Agent asks delete an order? The Librarian, holding a red 403 sign, says not for a viewer.](panel-5.svg)

A role that may not do something gets a `403` from the engine. Identity was settled earlier; this is about permission.

## 6. Development versus production

![Panel 6: a stick figure labelled Developer holds a yellow card reading curl -H X-User-Roles, captioned development; the Librarian says dev: you write the slip, production: only the checker does; the ID checker stands on the right.](panel-6.svg)

In development you can call the engine directly and set the headers yourself. In production only the resolver writes them, and the engine is reachable through the gateway alone.

## What the comic leaves out

- **Locks and row rules:** tables have per-operation, per-channel locks, and rows can be bound to the caller. See [what an agent passes through](../what-an-agent-passes-through/).
- **The full header set:** the slip also carries the workspace's project, space and feature ids.
- **The code:** to run the engine behind a gateway, see [minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop); on a laptop, [minimal-setup](https://github.com/littlebitlabs/minimal-setup).

Ready for the real thing? [Read the full post.](../auth-stack-minimal-engine/)
