---
title: "The resolver: JWT validation, every check in order"
description: "How Minimal's auth resolver validates a JWT against the provider's JWKS: signature, issuer, expiry, audience, workspace, roles. Named 401, 403, 429 and 503 refusals that fail closed."
date: 2026-12-07T06:53:00Z
draft: false
tags: ["minimal", "jwt", "jwks", "authentication", "security"]
series: ["Inside the Auth Stack"]
author: "Littlebit Labs"
---

The resolver is the one place in the stack that judges a credential. It is one small Go binary with one job. The gateway asks it, on every request: **who is calling?**

It answers `200` with identity headers, or a refusal with a named reason. Any doubt is a refusal.

{{< video id="K--aIbU9dgQ" title="The resolver: every check, in order" >}}

[Watch on YouTube](https://youtu.be/K--aIbU9dgQ) · [All seven films, in order](https://www.youtube.com/playlist?list=PLEDuOAcb-LCg)

![The auth stack with the resolver highlighted: the gateway posts to the resolver; the resolver fetches the provider's signing keys, cached, looks up workspaces in Postgres and answers 200 with identity headers or a named refusal.](overview.svg)

## What arrives

A `POST /auth/verify` from the gateway, carrying only:

| Header | For our Acme agent |
| --- | --- |
| `X-Trial-Slug` | `acme`, set by the gateway from the host name |
| `Authorization` | `Bearer eyJ…`, the token from Acme's Okta |
| `X-Pitstop-Client-Addr` | the agent's real address, set by the gateway |

The resolver never sees the request body or the path. It does not need them.

## What is checked, in order

These are the checks in the order the code runs them, for a JWT. The first one that fails answers. Nothing after it runs.

![The resolver's twelve checks in order with their refusals: 1 client address under its limit, else 429 rate_limited; 2 the gateway named a workspace, else 400 missing_slug; 3 a credential in a header, else 401 no_credential; 4 workspace exists and is active, else 401 unknown_workspace or 403 workspace_suspended; 5 issuer trusted, else 401 unknown_issuer; 6 that provider serves this workspace, else 403 workspace_not_bound; 7 signature good, else 401 invalid_token or 503 verifier_unavailable; 8 exact issuer and not expired, else 401 invalid_token; 9 audience is your API, else 401 invalid_token; 10 tenant matches, else 403 no_role_in_workspace; 11 usable user id, else 401 invalid_token; 12 a provider role maps to a Minimal role, else 403 no_role_in_workspace. All passed: 200 with identity headers.](resolver-checks.svg)

In plain words, for our agent:

- **Is this address calling too often?** No.
- **Which workspace?** `acme`. It exists, and it is not suspended.
- **What kind of credential?** It starts with `ey`, so it is a JWT. Its issuer is Acme's Okta, which is configured.
- **May Okta's tokens enter `acme`?** Yes, `acme` is in Okta's `workspaces` list.
- **Is the signature real?** The resolver checks it with Okta's public keys. It fetched them once, through OIDC discovery, and cached them.
- **Is it Okta, exactly, and still valid?** The issuer matches character for character. The token has not expired.
- **Was it made for this API?** The audience is `api://default`.
- **Who is it, and what may they do?** The `sub` claim names the user. `groups` holds `minimal-viewers`, which maps to `viewer`.

All passed. The resolver answers `200`.

The same walk as a sequence, with the refusal branch:

![Sequence: the agent sends GET orders with a bearer token to the gateway; the gateway strips identity headers and sets the workspace and client address; it posts to the resolver; the resolver fetches signing keys the first time, then checks signature, issuer, expiry, audience, workspace and roles; if accepted it answers 200 with identity headers and the gateway forwards to the engine; if refused it answers 401, 403, 429 or 503 with a named reason and the engine is never called.](one-request.svg)

## What is handed on

Seven response headers. The gateway copies them onto the request for the engine:

```text
X-Org-ID:      <acme's org id>
X-Project-ID:  <acme's project id>
X-Space-ID:    <acme's space id>
X-Feature-ID:  <acme's feature id>
X-User-ID:     <the token's sub>
X-User-Roles:  viewer
X-User-Role:   viewer
```

The first four come from the workspace record, not from the token. The last two say the same thing. The engine reads the plural one; the singular stays for older tooling.

The resolver also writes one audit line per request: workspace, credential kind, user, and `ok` or the refusal's name. Never the token.

## How it fails

Every refusal has a name. The caller gets the status and a one-word reason. The full story stays in the resolver's log.

| Reason | Status | When |
| --- | --- | --- |
| `rate_limited` | 429 | Over the per-address limit (600 a minute by default) |
| `no_credential` | 401 | No token in a header |
| `unknown_workspace` | 401 | No workspace for this host |
| `workspace_suspended` | 403 | The workspace was suspended |
| `unknown_issuer` | 401 | No provider configured for this `iss` |
| `workspace_not_bound` | 403 | That provider does not serve this workspace |
| `invalid_token` | 401 | Bad signature, wrong audience, expired, no user id |
| `no_role_in_workspace` | 403 | Genuine token, but no mapped role, or another tenant's |
| `verifier_unavailable` | 503 | Keys could not be fetched and none were cached, or the workspace store did not answer |

### `verifier_unavailable` fails closed

What if Okta is down? Keys the resolver fetched in the last hour keep working. After that, with no keys, it cannot check a signature. So it refuses, with `503 verifier_unavailable`.

It never guesses. And the status says whose fault it is: not the caller's.

The same is true when the resolver needs outbound HTTPS to reach the provider and does not have it. No keys, no entry.

## Not only JWTs

The resolver routes each credential by its shape:

| The caller sends | Goes to |
| --- | --- |
| `LB-Access-Token: mk_…`, or `Bearer mk_…` | The workspace-token store: a hash lookup in Postgres |
| `Bearer ey…` from a configured issuer | That provider: the checks above |
| Any other `Bearer` token | The one fallback: token introspection at your provider, or your own webhook |
| Nothing | `401 no_credential` |

Opaque tokens and home-grown auth are covered in [every supported path](../adding-authentication-to-minimal/). Workspace tokens are in [the non-human callers post](../auth-stack-non-human-callers/).

## The takeaway

One small service owns every auth decision. It checks in a fixed order, it names every refusal, and when in doubt it says no.

**Next:** [the workspace store](../auth-stack-workspace-store/), the Postgres the resolver looks things up in. Before: [the gateway](../auth-stack-gateway/). Start: [the overview](../inside-the-auth-stack/). The comic: [the ID checker, in panels](../auth-stack-resolver-stick-figures/).

*Source: [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver), [internal/httpapi/verify.go](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/internal/httpapi/verify.go) and [internal/oidc/oidc.go](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/internal/oidc/oidc.go), where the check order comes from.*
