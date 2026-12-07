---
title: "Adding authentication to Minimal: every supported path"
description: "What authentication Minimal supports and how to add yours: OIDC JWTs from any provider, workspace tokens, introspection, webhooks — routing, refusals, setup."
date: 2026-12-06
draft: false
tags: ["minimal", "authentication", "oidc", "security", "architecture"]
author: "Littlebit Labs"
---

[Minimal](https://littlebitlabs.com) does not have a password table, and that is a feature. Authentication is delegated to one small component — the **auth resolver** — that sits behind your API gateway and answers a single question for every request: *who is this, and what may they do in this workspace?* On a yes, the engine receives identity headers (`X-User-ID`, `X-User-Roles`, `X-Org-ID` and friends) and never sees a credential. On a no, the caller gets a named reason.

This post is the map: every kind of credential the resolver accepts, how each request is routed to its verifier, and what adding your own authentication actually takes. The deep dives live elsewhere — [the Bring Your Own Identity series](../bring-your-own-identity/) walks the OIDC providers one by one — but everything the resolver can do is on this page.

## One door, five keys

![Five credential types all enter through the one resolver: a workspace token is verified by a sha256 lookup in the resolver's Postgres; a JWT from any OIDC provider by signature, issuer, audience and expiry against the provider's published keys; a Zitadel access token by the roles granted in the workspace's org; an opaque access token by asking the provider through token introspection; and anything your own system issues by asking your endpoint through a webhook. Every path ends the same way: 200 with identity headers, or a named refusal.](credential-menu.svg)

| Credential | How it is sent | Verified by |
| --- | --- | --- |
| **Workspace token** (`mk_…`) | `LB-Access-Token: mk_…` or `Authorization: Bearer mk_…` | sha256 lookup in the resolver's Postgres |
| **JWT from any OIDC provider** | `Authorization: Bearer ey…` | signature (RS256, ES256 or EdDSA), issuer, expiry, audience, tenant, mapped roles |
| **Zitadel access token** | `Authorization: Bearer ey…` | signature, issuer, audience, and the roles granted in the workspace's org |
| **Opaque access token** (not a JWT) | `Authorization: Bearer …` | asking the provider — RFC 7662 token introspection |
| **Anything your own system issues** | `Authorization: Bearer …` | asking your own endpoint — a webhook, your rules |

Three rules hold across all five:

- **Header only.** A credential in a query string is refused before anyone looks at it — URLs end up in logs, and logs end up everywhere.
- **Fail closed.** No roles, unknown workspace, any doubt: refused. There is no permissive mode to forget to turn off.
- **Several at once.** You can trust many identity providers simultaneously; each token is judged by the entry configured for its issuer.

## How a request finds its verifier

![Routing decision flow: a credential arrives at the verify endpoint. An LB-Access-Token header or a bearer token starting with mk underscore goes to the workspace-token rung. A JWT whose issuer matches a configured provider goes to that provider's entry for the signature check. Any other bearer token goes to the fallback: the webhook, or the one provider with an introspection URL. No credential at all answers 401 no_credential.](routing.svg)

The routing is mechanical, which is the point — nothing about it depends on the caller being honest:

1. `LB-Access-Token`, or a bearer token starting `mk_` → the **workspace-token** rung.
2. A **JWT** whose `iss` matches a configured provider → that provider's entry, signature first.
3. Any other bearer token → the **fallback**: your webhook, or the one provider with an `introspection_url`. Only one fallback may exist — a webhook and an introspection provider together refuse to start, because an opaque token carries nothing that says where it came from.
4. Nothing at all → `401 no_credential`.

And when a check fails, the refusal says why — to you, not to the attacker:

| Refusal | Status | When |
| --- | --- | --- |
| `unknown_issuer` | 401 | No provider is configured for the token's `iss` |
| `invalid_token` | 401 | Bad signature, wrong audience, expired, no usable user id |
| `workspace_not_bound` | 403 | The provider does not serve this workspace |
| `no_role_in_workspace` | 403 | Genuine token, but no mapped role — or another tenant's token |
| `workspace_suspended` | 403 | The workspace is suspended |
| `verifier_unavailable` | 503 | The provider or your endpoint did not answer — our problem, not the caller's |

## Adding a provider is configuration, not code

If your identity provider speaks OpenID Connect and issues signed JWTs — and nearly all of them do — adding it is one entry in `resolver.json`:

```json
{
  "oidc": [
    {
      "name": "keycloak",
      "issuer": "https://sso.example.com/realms/acme",
      "audience": "minimal-api",
      "roles_claim": "realm_access.roles",
      "role_map": { "minimal-editors": "editor", "minimal-viewers": "viewer" },
      "workspaces": ["acme"]
    }
  ]
}
```

That entry is five decisions, and they are the same five for every provider:

1. **`issuer`** — who signs the tokens. Must equal the token's `iss` byte for byte.
2. **`audience`** — who the tokens are for: your API's identifier at the provider.
3. **`roles_claim` + `role_map`** — where the provider keeps roles, and which of them mean anything to Minimal. Only mapped roles count.
4. **Workspace scoping** — a `workspaces` list, a `tenant_claim`, or both. Never implied; [every combination has its own walkthrough](../workspace-tenancy/).
5. **`user_claim`** — which claim becomes `X-User-ID`. Defaults to `sub`.

Then make the workspace exist — one CLI command against the resolver's Postgres, or a line in the workspace file ([that choice has its own post too](../workspace-store-db-first/)) — and you are done. No redeploy of the engine, no SDK in your app, no code.

Code enters only at the far end of the spectrum: a genuinely new *kind* of credential is one small Go interface with a single `Verify` method — workspace and raw credential in, user id and roles out. The four verifiers that ship today are implementations of exactly that interface.

## What we support today

| Identity | Where to start | Status |
| --- | --- | --- |
| **Auth0** | [its post](../oidc-auth0/) | checked against a real token |
| **Okta** | [its post](../oidc-okta/) | checked against a real token |
| **Clerk** | [its post](../oidc-clerk/) | checked against a real token |
| **Google** | [its post](../oidc-google/) | checked against a real token |
| **Amazon Cognito** | [its post](../oidc-cognito/) | checked against a real token |
| **Keycloak** | [the series opener](../bring-your-own-identity/) | proven end to end against a real Keycloak |
| **Microsoft Entra ID** | [the series opener](../bring-your-own-identity/) | not yet real-token checked — claim shape from Microsoft's docs; expected to work |
| **Zitadel** | built in — its own rung, two environment variables | proven end to end |
| **GitHub Actions** | [the workload-identity post](../workload-identity-ci/) | checked against a real token |
| **GitLab CI** | [the workload-identity post](../workload-identity-ci/) | not yet — gitlab.com's identity-verification wall; expected to work |
| **Kubernetes service accounts** | [the workload-identity post](../workload-identity-ci/) | proven against a real throwaway cluster |
| **Opaque tokens** (introspection) | one more field on the provider's entry | tested against a stand-in endpoint |
| **Your own auth** (webhook) | the request/response contract is five lines | your endpoint, your rules |

"Any OIDC provider" is the design; the table is what has actually been held to it. A provider not listed is expected to work from the same five decisions — that is what the per-provider checks keep proving.

## The posture, in five bullets

- **The engine never sees a credential.** It trusts identity headers, which the gateway strips from every inbound request and only the resolver writes.
- **The audit log names the outcome, never the secret.** One JSON line per verify — workspace, credential kind, user, reason. Never the token, not even a hash of it.
- **Minted tokens are stored as hashes.** A workspace token (`mk_…`) is printed once at mint; only its sha256 lives in Postgres.
- **Rate limits are on by default** — per client address and per workspace — and the client address can't be forged past a trusted-proxy check.
- **A refusal is never generic.** Every no has a name, so your 3 a.m. self knows whether the problem is the token, the workspace, the binding or the provider being down.

## Next

Pick your door: a human signing in through [Auth0](../oidc-auth0/), [Okta](../oidc-okta/), [Clerk](../oidc-clerk/), [Google](../oidc-google/) or [Cognito](../oidc-cognito/); a CI job or cluster workload [with no stored secret at all](../workload-identity-ci/); or scope who gets into which workspace with [the tenancy guide](../workspace-tenancy/). And if you'd rather kick the tires first, [run Minimal yourself](../minimal-setup-quick-start/).

*Source: the [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver) [README](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/README.md), which lists every credential type, route and refusal.*
