---
title: "A stick-figure guide to the gateway"
description: "The gateway in front of Minimal, as a six-panel comic: one door, no home-made badges, the Doorman writes the address himself, and when the ID checker is out, the door stays shut."
date: 2026-12-07T06:54:00Z
draft: false
tags: ["minimal", "api gateway", "forward auth", "explainer"]
series: ["Inside the Auth Stack"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Agent, Gateway and Minimal boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [The gateway: the only public door](../auth-stack-gateway/). Six panels, no code.

Prefer video? [Watch the film](https://youtu.be/Q8ft3n7wY0g).

The Doorman is your gateway: APISIX in our tests, or nginx, Traefik, Envoy, Caddy or Kong.

**The takeaway:** The Doorman does not decide who you are. He makes sure only the ID checker does.

## 1. One door

![Panel 1: a stick figure in a red cap labelled Doorman stands by an open door and says one door, everyone comes through me; text beside it reads behind the door: ID checker, Ledger, Librarian. No other way in.](panel-1.svg)

The gateway is the only part the internet can reach. The resolver, its Postgres and the engine sit on a private network behind it.

## 2. No home-made badges

![Panel 2: the surprised Agent holds a red card reading X-User-Roles: owner, struck through, and says but I'm owner! It says so. The Doorman says you wrote that yourself, it stays here.](panel-2.svg)

The gateway strips every identity header the caller sent, such as `X-User-Roles`. Even spelled with underscores.

## 3. The Doorman writes these himself

![Panel 3: the Doorman holds two green cards reading workspace: acme (from the address) and client address: the real one, and says I write these, not you; the Agent watches.](panel-3.svg)

The workspace comes from the host name, never from a header. The client address is the real connection address, so the resolver's rate limit counts honestly.

## 4. Ask before letting anyone in

![Panel 4: the Agent holds out a passport; the Doorman asks checker, is this passport real? The ID checker with a clipboard says checking, same rules for everyone.](panel-4.svg)

On every request, the gateway asks the resolver first: `POST /auth/verify`.

## 5. A refusal goes straight back

![Panel 5: a sad Agent holds a card reading expired; the Doorman holds a red 401 sign and says refused: invalid_token, the Librarian never hears about you; the door is shut.](panel-5.svg)

The gateway sends the resolver's status and reason back to the caller. The engine is never called.

## 6. No answer means no

![Panel 6: the worried Doorman, arms up, says no answer from the checker? Then the door stays shut; an empty grey stand is marked checker: out; the door is shut.](panel-6.svg)

If the resolver does not answer, the gateway refuses. A resolver that is down must never mean "let it through".

## What the comic leaves out

- **The full checklist:** refuse credentials in the URL, strip seven headers, set the workspace, overwrite the client address, keep the resolver and engine private.
- **Only APISIX is tested:** its config ships with the resolver and an end-to-end test proves forged headers never reach the engine. Other gateways you translate yourself.
- **The code:** the tested APISIX config is in [gateway/apisix](https://github.com/littlebitlabs/minimal-auth-resolver/tree/main/gateway/apisix) of [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver).

Ready for the real thing? [Read the full post.](../auth-stack-gateway/)
