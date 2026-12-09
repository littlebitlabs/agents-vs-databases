---
title: "Bring your own identity: one resolver, any OIDC provider"
description: "Minimal verifies tokens from Auth0, Okta, Clerk, Google, Cognito, Keycloak and CI platforms — and every guide in this series was checked against a real token."
date: 2026-12-06
draft: false
tags: ["minimal", "oidc", "authentication", "sso", "security"]
series: ["Bring Your Own Identity"]
author: "Littlebit Labs"
---

Your users already have an identity. They sign in at Auth0, or Okta, or Clerk, or Google, or whatever your company standardised on three reorgs ago. The last thing they need is one more username and password — and the last thing you need is to build the login screen that holds it.

[Minimal](https://littlebitlabs.com) takes the other path: it does not want to be your identity provider. Its auth resolver verifies the token your provider already mints — any OIDC provider that publishes signing keys — and turns it into the three identity headers the engine runs on. This series is the setup guide for seven providers and three CI platforms, and it comes with a claim most setup guides cannot make: **the guides were checked against real tokens**, minted from real free-tier accounts, on the date each post says. The fixes that reality forced are half the story, and we kept them in.

## The takeaway

| | Verify JWTs yourself | Point the resolver at your provider |
| --- | --- | --- |
| **Signature checks** | A JWT library per service, kept current | One resolver, JWKS fetched and cached |
| **Which claim holds the roles** | Hardcoded where each service guessed | One `roles_claim` line per provider |
| **Multi-tenant isolation** | A `WHERE org_id = ?` everyone remembers | A tenant claim bound per workspace |
| **A second provider** | A second code path | A second entry in one JSON file |
| **What the engine sees** | The whole token, parsed again | Identity headers; it does not check your token |
| **When something is off** | Depends which service you ask | `401/403` with a one-word reason |

## How it fits together

Whichever provider you pick, the shape is the same: your app signs in at the provider and brings a JWT; the gateway asks the resolver about every request; the resolver checks the token against the provider's published signing keys and answers with identity headers — your engine never has to check a provider token.

![Flow: your app signs in at the identity provider and gets a JWT; the app sends each request with the bearer JWT to the gateway; the gateway posts to the resolver's auth verify endpoint; the resolver fetches the provider's signing keys, cached after the first fetch, and answers with identity headers or a refusal; the gateway forwards the request to the engine with X-User-ID, X-User-Roles and X-Org-ID.](flow.svg)

One provider is one entry in `resolver.json`. Here is the Keycloak entry, exactly as its guide ships it:

```json
{
  "oidc": [
    {
      "name": "keycloak",
      "issuer": "https://sso.acme.example/realms/acme",
      "audience": "minimal-api",
      "roles_claim": "realm_access.roles",
      "role_map": {
        "minimal-editors": "editor",
        "minimal-viewers": "viewer",
        "minimal-owners": "owner"
      },
      "workspaces": ["acme"]
    }
  ]
}
```

Five decisions, and every provider post in this series is about where *that provider* hides them:

- **`issuer`** — who mints the token. Matched exactly, trailing slash included (Auth0 says hello).
- **`audience`** — who the token is for. Some providers put it in `aud`, Cognito in `client_id`, Clerk nowhere until you ask.
- **`roles_claim`** — where the roles live: `permissions`, `groups`, `cognito:groups`, `o.rol`, `realm_access.roles`… there is no standard, only locations.
- **`role_map`** — provider-side names on the left, Minimal roles on the right. Anything unmapped maps to nothing, and nothing gets in.
- **`tenant_claim` or `workspaces`** — either tokens carry an organization that each workspace is bound to, or you list the workspaces this provider may reach.

## Every request, in order

![Sequence: the app sends a request with a bearer JWT to the gateway; the gateway posts to the resolver; the resolver checks whether the issuer is known, the signature good, the audience right, the roles mapped and the tenant bound to this workspace, fetching signing keys from the provider the first time and caching them; if the token checks out the resolver answers 200 with the three identity headers and the app gets the engine's answer; if anything is off it answers 401 or 403 with a one-word reason and the app is refused.](verify-sequence.svg)

The refusal is deliberately terse — `invalid_token`, `no_role_in_workspace` — one word to the caller, the full story in the resolver's log. Several of the posts in this series are really about earning the right 403.

## "Checked against a real token" means exactly that

Each guide's config snippet is already proven by a unit test that reads the snippet out of the guide and verifies a locally signed token in the provider's *documented* claim shape through it — a guide cannot drift from what the code accepts. But documentation is where providers describe themselves at their most optimistic. So each guide was also checked against a **real token**: a real free-tier account, the guide followed click by click, and the minted token run through a one-command harness.

![The harness: the guide's own snippet is copied into a temporary config with only the issuer, audience and role-map key rewritten to the real token's values; the harness feeds that config and your real token — which never leaves your machine — to a local resolver, which does a real JWKS fetch from the provider; three checks follow: accepted with the mapped role, wrong workspace refused, tampered copy refused.](harness.svg)

The harness takes the guide's own snippet and rewrites only the tenant-specific values — issuer, audience, one role-map key — to your token's. Claim *locations* are checked, not assumed. Then three checks, every provider, every time:

1. The real token is **accepted with the mapped role**.
2. The same token against the **wrong workspace is refused**.
3. A **tampered copy is refused**.

The token never leaves your machine and is never kept.

## What reality fixed

This is the part we would read first. Every row below is a place where a real token or a real dashboard disagreed with what the documentation led us to write — and the guide now says what reality says.

| Provider | What reality said |
| --- | --- |
| **Okta** | A fresh org's default authorization server ships with **no access policy** — every token request fails with `access_denied` until you add a policy and a rule. Not a config error. A missing screen. |
| **Clerk** | A JWT template that only sets `aud` mints tokens with **no organization claims at all**, even with an organization active. And the `{{org.role}}` shortcode renders the *prefixed* `org:admin`, not the `rol` a session token carries. |
| **Cognito** | Access tokens carry **no `aud` claim** — the app client id sits top-level in `client_id`. Measured against a real token, not read in a FAQ. |
| **Auth0** | A tenant-level role assignment leaves `permissions` **empty** on an organization login. The role must be assigned on the organization's own Members tab. |
| **GitHub Actions** | The token's `sub` embeds the owner's and repository's **numeric ids** (`repo:octo-org@123456/…`) — and GitHub masks the minted token in job logs, so the test run handed it over as a short-lived artifact instead. |
| **GitLab CI** | A fresh free account cannot run shared-runner pipelines **at all** until identity verification (phone or credit card). Every pipeline fails instantly, and it looks exactly like a config error. It is not. |

None of these are bugs. They are the gap between a provider's documentation and a provider's Tuesday afternoon — the gap a setup guide exists to close.

## The scoreboard

Ten guides, honestly labelled:

| Provider | Checked against a real token? |
| --- | --- |
| Auth0 | **Yes** — organization login on a free tenant (2026-12-06) |
| Okta | **Yes** — free Integrator org, default authorization server (2026-12-06) |
| Clerk | **Yes** — JWT template on a free dev instance (2026-12-06) |
| Google | **Yes** — checked against a real Google token (2026-12-06) |
| Cognito | **Yes** — throwaway Lite-tier pool (2026-12-06) |
| Keycloak | **Yes** — an end-to-end run stands up a real Keycloak in Docker and proves the snippet against it |
| Kubernetes | **Yes** — a real throwaway k3s cluster mints the token |
| GitHub Actions | **Yes** — one-run throwaway public repo (2026-12-06) |
| Entra ID | **Not yet** — claim shape from Microsoft's docs, honestly marked |
| GitLab CI | **Not yet** — gitlab.com's identity-verification wall stopped the pipeline; claim shape from GitLab's docs |

## The two that are not getting their own post

**Keycloak** is the self-hosted answer, and the snippet above is its whole configuration. Two things to know: client roles do not live in `realm_access.roles` — they sit under `resource_access.<client>.roles`, so point `roles_claim` there if you use them — and `aud` only says `minimal-api` after you add an audience mapper to the client scope. Without it, every token is refused.

**Entra ID** (Azure AD) is the one guide not yet walked through against a real tenant, so expect to double-check each screen. The snippet, as the guide ships it:

```json
{
  "oidc": [
    {
      "name": "entra",
      "issuer": "https://login.microsoftonline.com/11111111-2222-3333-4444-555555555555/v2.0",
      "audience": "33333333-4444-5555-6666-777777777777",
      "user_claim": "oid",
      "roles_claim": "roles",
      "role_map": {
        "Minimal.Editor": "editor",
        "Minimal.Viewer": "viewer"
      },
      "tenant_claim": "tid"
    }
  ]
}
```

Bind each workspace to its tenant:

```jsonc
{ "slugs": { "acme": { "…": "…",
                       "tenants": { "entra": "11111111-2222-3333-4444-555555555555" } } } }
```

The issuer differs per tenant — the GUID is in the URL — so serving several tenants means several entries, never a wildcard. And make sure your app requests **v2.0** tokens (`accessTokenAcceptedVersion: 2`): v1.0 tokens use a different issuer *and* a different audience form.

## Next

One post per verified provider, screenshots from the real setups included: [Auth0](../oidc-auth0/), [Okta](../oidc-okta/), [Clerk](../oidc-clerk/), [Google](../oidc-google/) and [Cognito](../oidc-cognito/). Then [the workload-identity post](../workload-identity-ci/): GitHub Actions, GitLab CI and Kubernetes jobs that prove who they are with no stored secret at all.

To have something for these tokens to reach, [run Minimal yourself](../minimal-setup-quick-start/) — three containers, five commands, about ten minutes.

*Source: [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver). The provider guides are in [docs/providers](https://github.com/littlebitlabs/minimal-auth-resolver/tree/main/docs/providers), and the real-token harness is [scripts/check-real-token.sh](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/scripts/check-real-token.sh).*
