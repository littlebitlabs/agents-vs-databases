---
title: "A stick-figure guide to non-human callers"
description: "AI agents, CI jobs and scripts calling Minimal, as a seven-panel comic: a provider token, a per-run CI token, a minted mk_ token, and over MCP the same door and the same checks."
date: 2026-12-07T06:46:00Z
draft: false
tags: ["minimal", "mcp", "workload identity", "explainer"]
series: ["Inside the Auth Stack"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Agents, CI, scripts, Gateway and Minimal boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [Non-human callers: AI agents, MCP and CI](../auth-stack-non-human-callers/). Seven panels, no code.

Prefer video? [Watch the film](https://youtu.be/yASYk3h3Mf0).

**The takeaway:** No caller holds a database password. Each holds a token, and the token's role decides.

## 1. Nobody here can type a password

![Panel 1: three stick figures, the Agent with an antenna, a CI job in a yellow hard hat and a Script, stand in a row; the CI job says none of us can type a password.](panel-1.svg)

Most callers are not people: AI agents, CI jobs, scripts. Each needs a credential it can hold safely.

## 2. The agent's passport comes from Okta

![Panel 2: the Agent holds a passport and says mine comes from Acme's Okta; the Passport office booth has a green check.](panel-2.svg)

If the caller can get a token from your identity provider, use that. You manage it where you manage everyone else.

## 3. A CI job gets a fresh token each run

![Panel 3: the CI job holds a yellow card reading repo: acme/orders and says my platform mints a token each run, nothing stored; the ID checker says your repo maps to editor, in.](panel-3.svg)

GitHub Actions, GitLab CI and Kubernetes mint a short-lived token per job or pod. The role map turns exactly your repository into a role.

## 4. Another repository gets nothing

![Panel 4: a surprised stick figure labelled Other CI job holds a red card reading repo: someone/else; the ID checker holds a red 403 sign and says not your repo, no_role_in_workspace.](panel-4.svg)

A token from any other repository maps to no role, so it is refused with `403`.

## 5. A script with a fixed header

![Panel 5: the Admin holds a yellow card reading mk_… viewer · 90 days; the Script says one fixed header, smallest role; the Ledger holds a blue card reading hash only.](panel-5.svg)

For callers that can only send a fixed header, mint an `mk_` workspace token: smallest role, with an expiry. The Ledger keeps only its hash.

## 6. Over MCP: same door, same checks

![Panel 6: the Agent asks over MCP too? Dashed arrows lead from the Agent to the Doorman, the ID checker and the Librarian in a row, under the caption same door, same checks.](panel-6.svg)

In a production stack, an agent's MCP calls enter through the same gateway as every REST call, and get the same checks. The token decides who the agent is.

## 7. Tokens, never passwords

![Panel 7: a green banner reads each holds a token, never a DB password, above the Agent, the CI job and the Script; a database on the right has a padlock.](panel-7.svg)

Three kinds of caller, three kinds of token, one path. The database password stays locked away.

## What the comic leaves out

- **Real-token status:** GitHub Actions and Kubernetes were checked against real tokens. GitLab CI is **not yet real-token checked**. Setup: [CI without secrets](../workload-identity-ci/).
- **The laptop install:** on [minimal-setup](../minimal-setup-quick-start/) there is no gateway; Minimal's MCP listener checks the token itself and listens on `127.0.0.1` only.
- **Token rules:** `mk_` tokens carry exactly the roles given at mint, expire after 90 days by default, and can never mint other tokens.
- **The code:** workload guides in [docs/workload](https://github.com/littlebitlabs/minimal-auth-resolver/tree/main/docs/workload) of [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver); MCP on a laptop in [minimal-setup](https://github.com/littlebitlabs/minimal-setup).

Ready for the real thing? [Read the full post.](../auth-stack-non-human-callers/)
