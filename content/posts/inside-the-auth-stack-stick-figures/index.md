---
title: "A stick-figure guide to the auth stack: one request, end to end"
description: "Bring your own identity provider, as a six-panel comic: an AI agent gets a passport from Okta, the Doorman strips a fake badge, the ID checker says yes, and the Librarian applies the role."
date: 2026-12-07T06:58:00Z
draft: false
tags: ["minimal", "oidc", "authentication", "explainer"]
series: ["Inside the Auth Stack"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Agent, Gateway, Minimal and Database boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [Inside the auth stack: one request, end to end](../inside-the-auth-stack/). Six panels, no code.

Prefer video? [Watch the film](https://youtu.be/mGSEYeJsZgA).

The cast, in every comic of this series: the **Passport office** (your identity provider), the **Doorman** (the gateway), the **ID checker** (the resolver), the **Ledger** (Postgres), the **Librarian** (the Minimal engine) and the **Agent** (the caller).

**The takeaway:** The Agent never shows a password to anyone but the Passport office. The Librarian never checks a passport. Everyone in between has one job.

## 1. The agent wants the orders

![Panel 1: a stick figure with an antenna labelled Agent says it would like Acme's orders, please; on the right a stick figure with a hair bun labelled Librarian, next to a row of books, says lovely, who's asking? Prove it first.](panel-1.svg)

An AI agent at Acme wants to read the orders. The Librarian, the Minimal engine, will only help once someone has said who the agent is.

## 2. The passport comes from Okta

![Panel 2: the Agent says who am I? Ask Okta, and points to a yellow booth with the sign Okta labelled Passport office; a yellow card between them reads passport: viewer.](panel-2.svg)

The agent signs in at Acme's identity provider, Okta. It gets a signed token back: its passport. Okta put it in the viewers group.

## 3. Home-made badges stay outside

![Panel 3: the Agent holds a red card reading X-User-Roles: owner, crossed out, and says I wrote myself a badge! A stick figure in a red cap labelled Doorman stands by an open door and says badges you wrote yourself stay outside.](panel-3.svg)

The Doorman, the gateway, is the only way in. It removes any identity header the caller wrote itself. A role you gave yourself is worth nothing.

## 4. The ID checker looks closely

![Panel 4: the Doorman holds the passport and asks is this one real? A stick figure with dark glasses and a clipboard labelled ID checker says Okta's stamp, not expired, Acme is in the book, role: viewer. A database labelled Ledger stands on the right.](panel-4.svg)

The Doorman asks the ID checker, the resolver. It checks Okta's signature, the expiry and the audience. It looks Acme up in the Ledger, its Postgres. The viewers group maps to the role `viewer`.

## 5. The Librarian applies the role

![Panel 5: the Doorman holds a green card reading acme · viewer and says checked and stamped; the Librarian holds out a small table and says viewers may read orders, here you go; the Agent, on the right, has a green check above it.](panel-5.svg)

The Doorman passes the request on with a stamped slip: workspace `acme`, role `viewer`. The Librarian has no sign-in code. It reads the slip and checks the role against the table. Viewers may read orders.

## 6. An expired passport never reaches the library

![Panel 6: a sad Agent holds a yellow card reading expired; the ID checker holds a red 401 sign and says expired, that's a 401, invalid_token; the Librarian, by the books, says I never even heard about it.](panel-6.svg)

If anything is off, the ID checker refuses with a named reason. The Doorman sends that back. The Librarian never sees the request.

## What the comic leaves out

- **The real names:** the Doorman is any gateway that can ask first (APISIX is the tested one). The ID checker is `minimal-auth-resolver`. The slip is a set of headers: `X-Org-ID`, `X-User-ID`, `X-User-Roles` and a few more.
- **Every check and refusal:** there are twelve checks, in a fixed order. [The resolver post](../auth-stack-resolver/) lists them.
- **Setup steps:** each provider's setup is in the [Bring Your Own Identity series](../bring-your-own-identity/).
- **The code:** the ID checker is [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver). A full self-hosted stack with every character is [minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop).

Ready for the real thing? [Read the full post.](../inside-the-auth-stack/)
