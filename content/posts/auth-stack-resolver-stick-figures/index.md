---
title: "A stick-figure guide to the resolver"
description: "How Minimal's resolver checks a token, as a six-panel comic: same checks in the same order, a signature that matches the provider's keys, and a name for every no."
date: 2026-12-07T06:52:00Z
draft: false
tags: ["minimal", "jwt", "authentication", "explainer"]
series: ["Inside the Auth Stack"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Token, Resolver and Minimal boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [The resolver: every check, in order](../auth-stack-resolver/). Six panels, no code.

Prefer video? [Watch the film](https://youtu.be/K--aIbU9dgQ).

The ID checker is `minimal-auth-resolver`: one small service that judges every credential.

**The takeaway:** Same checks, same order, every time. Every refusal has a name. In doubt, the answer is no.

## 1. A fixed list

![Panel 1: the ID checker with dark glasses and a clipboard says same checks, same order, every time; a card lists 1 too many calls from here? 2 which workspace? 3 whose stamp is this? 4 signature real? 5 expired? made for us? 6 which role?](panel-1.svg)

The resolver runs its checks in a fixed order. The first one that fails answers. The real list has twelve steps; this is the short version.

## 2. The signature

![Panel 2: the ID checker holds a passport and asks does the stamp match Okta's public keys? A key, an equals sign, a card reading signature and a green check follow.](panel-2.svg)

The token's signature must match the provider's public signing keys. The resolver fetched them once and cached them.

## 3. Exact, fresh, made for us

![Panel 3: the ID checker says exact, fresh, made for us; three cards with green checks read issuer exactly Acme's Okta, not expired, audience: api://default.](panel-3.svg)

The issuer must match character for character. The token must not be expired. Its audience must be your API.

## 4. Look it up in the Ledger

![Panel 4: the ID checker asks is acme in the book? A database labelled Ledger, with a green card reading acme · active, and the note workspace ids come from here, not the token.](panel-4.svg)

The workspace must exist and be active. Its ids come from the resolver's own Postgres, never from the token.

## 5. Map the role, say yes

![Panel 5: the ID checker holds a green card reading 200 · viewer and says minimal-viewers maps to viewer; the Doorman says then in it goes.](panel-5.svg)

The group `minimal-viewers` maps to the Minimal role `viewer`. The resolver answers `200` with identity headers, and the gateway passes the request on.

## 6. Every no has a name

![Panel 6: the ID checker, arms up, says every no has a name; red signs read 401 invalid_token, 403 no_role_in_workspace, 429 rate_limited and 503 verifier_unavailable; the caption reads in doubt? The answer is no.](panel-6.svg)

The caller gets a status and a one-word reason. `503 verifier_unavailable` means the resolver could not check, so it refused. It fails closed.

## What the comic leaves out

- **All twelve checks:** the full order and every refusal are in [the resolver post](../auth-stack-resolver/).
- **Other credentials:** `mk_` workspace tokens, opaque tokens and webhooks take other routes. See [every supported path](../adding-authentication-to-minimal/).
- **The code:** the checks live in [internal/httpapi/verify.go](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/internal/httpapi/verify.go) of [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver).

Ready for the real thing? [Read the full post.](../auth-stack-resolver/)
