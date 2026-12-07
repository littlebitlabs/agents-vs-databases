---
title: "Inside the auth stack: one request, end to end"
description: "Bring your own identity provider to Minimal: follow one AI agent's request from Okta, Auth0, Clerk or Cognito through the gateway and resolver to the engine."
date: 2026-12-07T06:59:00Z
draft: false
tags: ["minimal", "oidc", "authentication", "architecture", "security"]
series: ["Inside the Auth Stack"]
author: "Littlebit Labs"
---

A platform or security engineer usually asks one question first: **can I plug in my company's sign-in without Minimal ever seeing a password?**

Yes. Minimal never runs a login page and never holds a password. Your identity provider does the sign-in. Minimal only checks the token that comes back.

This series shows how. It follows **one request** through every part of the stack. The [Bring Your Own Identity series](../bring-your-own-identity/) has the setup steps for each provider. This series explains the design behind them.

{{< video id="mGSEYeJsZgA" title="Inside the auth stack: one request, end to end" >}}

[Watch on YouTube](https://youtu.be/mGSEYeJsZgA) · [All seven films, in order](https://www.youtube.com/playlist?list=PLEDuOAcb-LCg)

## The request we follow

Acme runs Minimal in front of its orders database. Acme signs in with Okta.

An AI agent at Acme wants to read the orders. It holds an access token from Acme's Okta. In Okta, it is in the group `minimal-viewers`.

That is all the agent has: a token. Six parts of the stack will look at it.

## Six parts, six steps

![Overview: the caller, an AI agent at Acme, signs in at the identity provider and gets a token; it sends the request with the token to the gateway, the only public port; the gateway posts to the resolver; the resolver fetches the provider's signing keys, cached, and looks up workspaces in Postgres; it answers 200 with identity headers or a named refusal; on 200 the gateway forwards the request with the headers to the Minimal engine. The resolver, Postgres and the engine sit on a private network.](overview.svg)

1. **The agent signs in at the identity provider** and gets a token. Minimal is not part of this step.
2. **The agent calls the gateway**, with the token in the `Authorization` header. The gateway is the only part the internet can reach.
3. **The gateway asks the resolver**: `POST /auth/verify`. It first removes any identity headers the caller tried to send.
4. **The resolver checks the token.** It uses the provider's public signing keys, fetched once and cached. It looks up the workspace in Postgres.
5. **The resolver answers.** Either `200` with identity headers, or a refusal with a named reason.
6. **On `200`, the gateway forwards the request** to the Minimal engine, with those headers. On a refusal, the engine never sees the request.

## The same request, in order

![Sequence: the agent sends GET orders with a bearer token to the gateway; the gateway strips identity headers and sets the workspace and client address; it posts to the resolver; the resolver fetches signing keys the first time, then checks signature, issuer, expiry, audience, workspace and roles; if accepted it answers 200 with X-Org-ID, X-User-ID and X-User-Roles and the gateway forwards to the engine, which returns the orders if the viewer role may read them; if refused it answers 401, 403, 429 or 503 with a named reason and the engine is never called.](one-request.svg)

For our agent, the happy path ends like this. The resolver finds `minimal-viewers` in the token's `groups` claim. Acme's config maps that group to the Minimal role `viewer`. The engine gets three headers that matter here:

```text
X-Org-ID: <Acme's org id>
X-User-ID: <the token's sub>
X-User-Roles: viewer
```

The engine checks that `viewer` may read `orders`, and answers.

## Who holds what

| Part | Holds | Never holds |
| --- | --- | --- |
| Identity provider | Users, passwords, groups | Anything about Minimal's data |
| Gateway | Routes, TLS | Tokens beyond the request it is passing |
| Resolver | Provider config, signing-key cache | Passwords |
| Postgres (resolver's) | Workspaces, hashes of minted tokens | Raw tokens |
| Minimal engine | Tables, roles, rules | Any credential at all |

So the answer to the opening question is yes. Passwords stay at the provider. The engine does not even see the token.

## The production picture

![The production stack: callers (people and apps with a JWT from your identity provider, scripts and CI with a minted mk_ workspace token, AI agents over MCP) reach the gateway, which strips client-sent identity headers, asks the resolver about every request and forwards only the resolver's headers; the resolver talks to the identity provider for keys or introspection and answers 200 with identity headers; Minimal Core trusts the six identity headers and talks SQL to Postgres.](production-stack.svg)

In a real install there are more boxes, but the same order. The self-hosted [Pitstop stack](../minimal-pitstop-self-hosted/) shows them tier by tier:

![Pitstop tier by tier: people and tools outside the stack reach the edge tier (Caddy for HTTPS, the APISIX gateway); the gateway asks the control tier (resolver and Zitadel) who is calling, then passes the call to the application tier (Minimal Core, apps, relay); the data tier is four private Postgres databases, never reachable from outside.](pitstop-architecture-tiers.png)

## Every part can fail. Each failure is named.

| Where | What goes wrong | What the caller gets |
| --- | --- | --- |
| Gateway | Caller sends its own `X-User-Roles` | Header is removed; it never arrives |
| Resolver | Token expired, bad signature, wrong audience | `401 invalid_token` |
| Resolver | Token is genuine, but no mapped role | `403 no_role_in_workspace` |
| Resolver | Too many verifies from one address | `429 rate_limited` |
| Resolver | Provider's keys cannot be fetched, none cached | `503 verifier_unavailable` |
| Engine | Role may not do this on this table | `403` from the engine |

Nothing fails open. A resolver that does not answer means the gateway refuses.

## The series

Each post zooms into one part. Each answers four questions: what arrives, what is checked, what is handed on, how it fails.

1. **One request, end to end** (this post)
2. [The identity provider](../auth-stack-identity-provider/): what Minimal needs from it
3. [The gateway](../auth-stack-gateway/): the only public door
4. [The resolver](../auth-stack-resolver/): every check, in order
5. [The workspace store](../auth-stack-workspace-store/): what Postgres keeps
6. [The Minimal engine](../auth-stack-minimal-engine/): no auth code, on purpose
7. [Non-human callers](../auth-stack-non-human-callers/): AI agents, MCP and CI

Prefer pictures? [The stick-figure version](../inside-the-auth-stack-stick-figures/) tells the same story in six panels.

*Sources: [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver) ([docs/architecture.md](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/docs/architecture.md), [internal/httpapi/verify.go](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/internal/httpapi/verify.go)) and [minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop) ([guides/architecture.md](https://github.com/littlebitlabs/minimal-pitstop/blob/main/guides/architecture.md), for the tier diagram).*
