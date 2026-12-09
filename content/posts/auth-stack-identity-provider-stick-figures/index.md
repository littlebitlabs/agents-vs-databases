---
title: "A stick-figure guide to the identity provider"
description: "What Minimal needs from your identity provider, as a six-panel comic: the Passport office signs, the ID checker keeps a copy of its public keys, and passwords never leave the office."
date: 2026-12-07T06:56:00Z
draft: false
tags: ["minimal", "oidc", "authentication", "explainer"]
series: ["Inside the Auth Stack"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Okta, Auth0, Entra ID, Resolver and Minimal boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [The identity provider: what Minimal needs from it](../auth-stack-identity-provider/). Six panels, no code.

Prefer video? [Watch the film](https://youtu.be/U25zG1RDGqs).

The Passport office is your identity provider: Okta here, but Auth0, Clerk, Cognito, Google, Entra ID, Keycloak or Zitadel work the same way.

**The takeaway:** Minimal needs four things from the Passport office: who signs, its public keys, who the passport is for, and where the roles are. It never needs a password.

## 1. Sign in at the office, not the library

![Panel 1: the Agent says I need to prove who I am; a clerk in a yellow booth with the sign Okta, labelled Passport office, says sign in here, with us, not at the library; the Librarian stands by the books on the right.](panel-1.svg)

Sign-in happens at your identity provider. Minimal runs no login page and stores no password.

## 2. A signed passport, four things inside

![Panel 2: the Passport office booth, a yellow card reading issuer: acme.okta.com, audience: api://default, groups: minimal-viewers, signed by Okta, with the caption four things Minimal reads; the Agent says a passport, signed.](panel-2.svg)

The token says who signed it (the issuer), who it is for (the audience) and which groups the agent is in. The signature proves the rest.

## 3. The ID checker keeps a copy of the stamp

![Panel 3: the ID checker reaches toward the Passport office booth, where a key hangs, and says your public signing keys, please, I'll keep a copy.](panel-3.svg)

The resolver fetches the provider's public signing keys once and caches them. That is the only traffic between Minimal's side and your provider.

## 4. The role map

![Panel 4: the ID checker with a clipboard says my role map; a card reads minimal-viewers to viewer, minimal-editors to editor, anything else to nothing; the Agent on the right has a green check.](panel-4.svg)

Your provider's group names go on the left, Minimal's roles on the right. A group that is not on the map counts for nothing.

## 5. Office closed, door closed

![Panel 5: the Passport office booth is empty with a red sign reading CLOSED; the worried ID checker, arms up, beside a red 503 sign, says no keys cached, nothing to compare, nobody gets in; the Agent waits.](panel-5.svg)

If the provider is down, keys fetched in the last hour keep working. After that the resolver refuses with `503 verifier_unavailable`. It never guesses.

## 6. Passwords stay at the office

![Panel 6: the clerk in the Passport office says passwords stay with me; the Librarian says and I never see one; the Agent says I just carry the passport.](panel-6.svg)

Each part holds only what it needs. The password never travels past the provider.

## What the comic leaves out

- **Where each provider hides the four things:** it differs for every provider. The [Bring Your Own Identity series](../bring-your-own-identity/) has one post per provider.
- **Real-token checks:** most guides were checked against a real token. Entra ID is **not yet real-token checked**.
- **Which workspaces a provider may enter:** you must say it, by list or by tenant. See [tenancy, every combination](../workspace-tenancy/).
- **The code:** each provider's guide is in [docs/providers](https://github.com/littlebitlabs/minimal-auth-resolver/tree/main/docs/providers) of [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver).

Ready for the real thing? [Read the full post.](../auth-stack-identity-provider/)
