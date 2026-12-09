---
title: "Who gets into which workspace? Tenancy, every combination"
description: "Every way to scope an identity provider to Minimal workspaces: lists, tenant claims, both at once, several providers — and the exact refusal per mismatch."
date: 2026-12-06
draft: false
tags: ["minimal", "oidc", "multi-tenancy", "authentication", "security"]
series: ["Bring Your Own Identity"]
author: "Littlebit Labs"
---

The provider posts in this series answer "is this token genuine?". This post answers the question that comes one breath later and causes most of the 3 a.m. pages: **genuine for *which* workspace?** A perfectly valid token from your biggest customer should still bounce off every workspace that is not theirs — and [Minimal](https://littlebitlabs.com)'s resolver makes you say so explicitly, because "every workspace, any tenant" is not a configuration it accepts.

Two independent choices shape a deployment, and any combination of them works:

1. **How each provider's trust is scoped** — per `oidc` entry in `resolver.json`: a `workspaces` list, a `tenant_claim`, or both.
2. **Where workspaces live** — a JSON file, the resolver's own Postgres, or both. That second choice has [its own post](../workspace-store-db-first/).

This one walks every combination of the first choice, each binding shown in both spellings: the workspace-file fragment and the one-line CLI. The fragments are illustrative; the tested, copy-ready snippets live in the provider posts ([Auth0](../oidc-auth0/), [Okta](../oidc-okta/), [Clerk](../oidc-clerk/), [Google](../oidc-google/), [Cognito](../oidc-cognito/)).

## The scoping rules, exactly

For every verify, the provider configured for the token's issuer checks:

- **`workspaces`** (when set): the request's slug must be in the list, or the list is `["*"]`.
- **`tenant_claim`** (when set): the workspace must carry a binding for this provider, **and** the token's claim must equal that binding exactly. A token without the claim never matches.
- **At least one of the two must be set.** When both are set, both must hold.

![Decision flow: a request with a bearer JWT arrives for a workspace slug; no entry claiming the token's issuer answers 401 unknown_issuer; a slug missing from a configured workspaces list answers 403 workspace_not_bound; a workspace with no binding for a provider whose entry sets tenant_claim answers 403 workspace_not_bound; a token whose tenant claim does not equal the binding answers 403 no_role_in_workspace; otherwise the roles are mapped and the identity headers go through.](tenancy-flow.svg)

Fail closed, with the reason named:

| Misconfiguration or mismatch | Refusal |
| --- | --- |
| Slug not in the provider's `workspaces` list | `403 workspace_not_bound` |
| `tenant_claim` set, workspace has no binding for this provider | `403 workspace_not_bound` |
| Workspace bound, but the token carries another tenant's id | `403 no_role_in_workspace` (genuine token, not yours) |
| Token from an issuer no entry claims | `401 unknown_issuer` |

Note the third row: another tenant's token is *not* told "this workspace is not bound". It is told it has no role here — true, and all it needs to know.

## 1. One provider, named workspaces (single tenant)

One company, its own identity provider. List the workspaces; no tenant binding anywhere.

```jsonc
{ "oidc": [ { "name": "keycloak", "issuer": "https://sso.acme.example/realms/acme",
              "audience": "minimal-api", "roles_claim": "realm_access.roles",
              "role_map": { "minimal-editors": "editor" },
              "workspaces": ["acme", "acme-staging"] } ] }
```

The workspaces themselves need no provider field at all:

```bash
resolver workspace add --slug acme --org-id 01ORG --project-id 01PROJ --space-id 01SPACE --feature-id 01FEAT
```

Adding a workspace to the provider's list is a config edit and a restart; adding the workspace itself is not.

## 2. One provider, every workspace

The same, for an internal deployment where the provider *is* the company and every workspace trusts it:

```jsonc
{ "oidc": [ { "name": "okta", "issuer": "https://acme.okta.example",
              "audience": "minimal-api", "roles_claim": "groups",
              "role_map": { "minimal-editors": "editor" },
              "workspaces": ["*"] } ] }
```

New workspaces are servable the moment `resolver workspace add` returns — nothing to edit, nothing to restart. The role map is still the gate: a signed-in user with no mapped group gets `403 no_role_in_workspace`.

## 3. One provider shared by many customers (multi-tenant)

Many customers sign in through the same provider (Entra ID, Auth0 Organizations, Clerk, …). The token says which tenant it belongs to; each workspace is bound to its tenant, and only that tenant's tokens enter it.

```jsonc
{ "oidc": [ { "name": "entra", "issuer": "https://login.microsoftonline.com/common/v2.0",
              "audience": "api://minimal", "roles_claim": "roles",
              "role_map": { "Minimal.Editor": "editor" },
              "tenant_claim": "tid" } ] }
```

Bind each workspace — DB-first:

```bash
resolver workspace bind --slug acme --provider entra --tenant 11111111-2222-3333-4444-555555555555
```

or in the workspace file:

```jsonc
{ "slugs": { "acme": { "org_id": "…", "project_id": "…", "space_id": "…", "feature_id": "…",
                       "tenants": { "entra": "11111111-2222-3333-4444-555555555555" } } } }
```

Onboarding a customer is two commands (`workspace add`, `workspace bind`) and zero restarts. An unbound workspace refuses that provider's tokens (`workspace_not_bound`); another tenant's token is refused with `no_role_in_workspace` — a mismatch is never softened into a lookup somewhere else.

## 4. List and tenant together (belt and braces)

`workspaces` and `tenant_claim` on the same entry mean **both** checks apply: the slug must be listed and the tenant must match. Use it when a multi-tenant provider should only ever reach a known subset of workspaces:

```jsonc
{ "oidc": [ { "name": "auth0", "issuer": "https://acme.auth0.example/",
              "audience": "https://api.minimal.example", "roles_claim": "permissions",
              "role_map": { "minimal:edit": "editor" },
              "workspaces": ["acme", "beta"], "tenant_claim": "org_id" } ] }
```

A workspace outside the list refuses even with a correct binding.

## 5. One workspace, several providers

Trust several providers at once — employees through the company IdP, customers through a multi-tenant one. Each token routes to the entry matching its `iss`; two entries can never share an issuer or a name.

```jsonc
{ "oidc": [
  { "name": "okta",  "issuer": "https://corp.okta.example",  "audience": "minimal-api",
    "roles_claim": "groups", "role_map": { "minimal-ops": "owner" }, "workspaces": ["*"] },
  { "name": "entra", "issuer": "https://login.microsoftonline.com/common/v2.0", "audience": "api://minimal",
    "roles_claim": "roles", "role_map": { "Minimal.Editor": "editor" }, "tenant_claim": "tid" }
] }
```

A workspace's `tenants` map holds one entry per tenant-matched provider, so bind each one separately:

```bash
resolver workspace bind --slug acme --provider entra --tenant 11111111-2222-3333-4444-555555555555
```

```bash
resolver workspace bind --slug acme --provider auth0 --tenant org_a1B2c3D4e5F6g7H8
```

`resolver workspace list` shows the result in one line per workspace. Mind that user ids from different providers share one space in the engine — pick `user_claim`s that cannot collide.

## 6–8. The other three rungs, briefly

**Zitadel** is its own rung with its own binding: the workspace's `zitadel_org_id` (set with `--zitadel-org-id` on `workspace add`) pins which org's role grants count. Empty means the Zitadel rung refuses that workspace (`workspace_not_bound`); other credential types are unaffected.

**Workspace tokens** — minted `mk_` tokens for scripts and agent frameworks — are per workspace and ignore tenancy entirely. A workspace that uses only tokens needs no provider binding at all; every JWT rung then refuses it, and that is the point.

**Opaque tokens and the webhook** (introspection on one provider, or your own endpoint) judge bearer tokens that are not JWTs — only one of them may be the fallback; two candidates refuse to start. Their workspace scoping is the same `workspaces`/`tenant_claim` of the entry, so every combination above applies unchanged.

## Picking a combination

| Your situation | Combination |
| --- | --- |
| One company, one IdP | 1 (or 2 for every workspace) |
| SaaS: many customers, one shared IdP | 3 |
| Shared IdP but only some workspaces may use it | 4 |
| Employees and customers sign in differently | 5 |
| Zitadel for humans, tokens for machines | 6 + 7 |
| Legacy or home-grown auth | 8 |

Every combination works file-only, DB-only, or file-seeding-DB — the binding data is the same record either way, and an import carries it from the file into Postgres unchanged. [The store post](../workspace-store-db-first/) walks that half of the choice.

## Next

Where the workspaces themselves live: [the workspace store goes DB-first](../workspace-store-db-first/). How each provider's tokens are verified in the first place: [the series opener](../bring-your-own-identity/). And to have workspaces worth scoping, [run Minimal yourself](../minimal-setup-quick-start/).

*Source: [docs/tenancy.md](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/docs/tenancy.md) in [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver).*
