---
title: "The workspace store: what the resolver keeps in Postgres"
description: "The resolver's Postgres holds two things: workspaces and the hashes of minted tokens. No passwords, no raw tokens. What arrives, what is checked, how it fails."
date: 2026-12-07T06:51:00Z
draft: false
tags: ["minimal", "postgres", "multi-tenancy", "authentication"]
series: ["Inside the Auth Stack"]
author: "Littlebit Labs"
---

The resolver keeps a small Postgres of its own. It is not your data, and it is not the engine's database. It answers two questions: **which workspaces exist**, and **which minted tokens are live.**

This post is short, because two posts already cover the details: [tenancy, every combination](../workspace-tenancy/) and [workspaces move to Postgres](../workspace-store-db-first/).

{{< video id="0RSbPad9838" title="The workspace store: what Postgres keeps" >}}

[Watch on YouTube](https://youtu.be/0RSbPad9838) · [All seven films, in order](https://www.youtube.com/playlist?list=PLEDuOAcb-LCg)

![The auth stack with Postgres highlighted: the resolver looks up workspaces and token hashes in its own Postgres, on the private network.](overview.svg)

## What is in it

Two tables.

| Table | One row is | Key columns |
| --- | --- | --- |
| `workspaces` | One workspace, such as `acme` | `slug`, the four ids (`org_id`, `project_id`, `space_id`, `feature_id`), `status`, `tenants` |
| `access_tokens` | One minted `mk_` token | `slug`, `token_hash`, `roles`, `minted_by`, `expires_at`, `revoked_at` |

What is **not** in it: passwords, provider secrets, raw tokens. A minted token is printed once. Only its sha256 hash is stored.

## What arrives

A lookup by slug. For our Acme agent, the resolver asks for `acme`.

## What is checked

- **Does `acme` exist?** If not: `401 unknown_workspace`.
- **Is it active?** If it was suspended: `403 workspace_suspended`. A suspension holds until someone resumes it; no restart, seed or import lifts it.
- **Which tenant is it bound to?** Only matters when a provider uses `tenant_claim`. Acme's Okta uses a `workspaces` list instead, so there is nothing to compare.

For a minted `mk_` token, the resolver also hashes the token and looks for the hash: never issued, revoked and expired each have their own `401`.

## What is handed on

The four workspace ids. They become `X-Org-ID`, `X-Project-ID`, `X-Space-ID` and `X-Feature-ID` on the request. They come from this row, never from the token. That is why a genuine token from another tenant cannot land in Acme's data.

## How it fails

| What goes wrong | What the caller gets |
| --- | --- |
| Postgres does not answer | `503 verifier_unavailable` (workspace lookup) or `503 token_store_unavailable` (minted tokens) |
| Workspace missing | `401 unknown_workspace` |
| Workspace suspended | `403 workspace_suspended` |

A down store refuses. It does not fall back to "let everyone in". You can keep a workspace file mounted as an outage fallback. It answers only while Postgres is down, and it cannot bring back a suspended workspace.

## Day-to-day

Workspaces are rows, managed with the resolver's CLI. No SQL, no restart:

```bash
resolver workspace add --slug acme --org-id 01ORG --project-id 01PROJ --space-id 01SPACE --feature-id 01FEAT
```

Back it up like any small Postgres. Keep it on the private network: only the resolver talks to it.

## The takeaway

The store is the resolver's memory: which workspaces exist, and which minted tokens are live. It holds no secret that would help an attacker sign in.

**Next:** [the Minimal engine](../auth-stack-minimal-engine/), where the request finally does work. Before: [the resolver](../auth-stack-resolver/). Start: [the overview](../inside-the-auth-stack/). The comic: [the ledger, in panels](../auth-stack-workspace-store-stick-figures/).

*Source: [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver), [internal/pgstore/sql](https://github.com/littlebitlabs/minimal-auth-resolver/tree/main/internal/pgstore/sql) for the two tables and the [Workspaces section](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/README.md#workspaces) of the README.*
