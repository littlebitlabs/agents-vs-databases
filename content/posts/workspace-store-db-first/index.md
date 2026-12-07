---
title: "Workspaces move to Postgres: DB-first, file as fallback"
description: "Minimal's resolver now keeps workspaces in its own Postgres: add, bind and suspend with a CLI, no restarts; the JSON file retires to seed and outage fallback."
date: 2026-12-06
draft: false
tags: ["minimal", "oidc", "postgres", "operations", "authentication"]
series: ["Bring Your Own Identity"]
author: "Littlebit Labs"
---

A workspace used to be a line in `workspaces.json`, and changing one meant editing a file and restarting the resolver — fine for three workspaces, a ritual by thirty. Now the resolver's own Postgres is the **primary workspace store**: a workspace is a row, created and changed with a CLI, serveable the moment the command returns. The JSON file is not dead; it has retired to two honest jobs — a one-shot seed, and an optional answer-while-Postgres-is-down fallback.

## The takeaway

| | File-only | DB-first |
| --- | --- | --- |
| **Onboard a customer** | Edit the file, restart | `workspace add`, `workspace bind` — no restart |
| **Suspend a customer** | Edit the file, restart, hope nobody re-adds the line | `workspace suspend`; survives seeds, imports and restarts |
| **Who may change it** | Whoever can write the file | Whoever can run the CLI against the DB |
| **Postgres down** | Not involved | `503 verifier_unavailable` — or the file fallback answers |
| **Schema upgrades** | n/a | Numbered, embedded SQL files; an upgrade is a new file |

## The three modes

![Three store modes: file-only, where workspaces.json feeds the resolver and every change is an edit plus a restart; DB-only, where the resolver runs on its own Postgres, workspace add needs no restart, and a Postgres outage answers 503 verifier_unavailable; and file-seeds-DB, where the file seeds Postgres at start, Postgres stays primary, and the file answers only while Postgres is down and cannot resurrect a suspension.](store-modes.svg)

The mode is declared by two environment variables, and the rules are strict enough to recite:

- **`WORKSPACES_FILE` only** — file-only, exactly as before.
- **`DATABASE_URL` only** (file unset, or set to `none`) — Postgres alone: no file, no restart. A file that is *named* but missing or empty stops the start — a half-configured fallback is a misconfiguration, not a mode.
- **Both** — the file seeds Postgres at start and answers only while Postgres is down. Postgres stays primary.

Starting DB-first, with no workspace file at all:

```bash
DATABASE_URL=postgres://… RESOLVER_CONFIG=./resolver.json ./resolver
```

```bash
./resolver workspace add --slug acme --org-id 01ORG --project-id 01PROJ --space-id 01SPACE --feature-id 01FEAT
```

## The CLI

![Terminal: resolver workspace add creates the workspace, resolver workspace bind binds it to its provider tenant, and resolver workspace list shows one line per workspace with slug, status and providers — serveable the moment add returns, no restart. An illustration built from the resolver's documented commands.](cli-run.svg)

```bash
resolver workspace add --slug acme --org-id 01ORG --project-id 01PROJ --space-id 01SPACE --feature-id 01FEAT
```

```bash
resolver workspace bind --slug acme --provider entra --tenant <acme's tenant id>
```

```bash
resolver workspace suspend --slug acme
```

```bash
resolver workspace list
```

The semantics reward a careful read:

- **`add` upserts** the identity coordinates (`--zitadel-org-id` pins Zitadel sign-in). It never touches `status` — but it *does* set the bindings to exactly what the flags say, so `bind` again after re-adding a bound workspace.
- **`bind`** is the CLI spelling of the workspace file's `tenants` binding: which tenant a provider's tokens must carry for this workspace. [The tenancy post](../workspace-tenancy/) walks every scoping combination.
- **`suspend`** makes every verify refuse `workspace_suspended` until `resume`. A suspension is never lifted by a seed, an import, a re-add or a restart — and a suspended workspace refuses `bind` too: resume it first. The grumpy bit of state is the durable one, which is exactly the way round you want it.
- In a compose install, prefix with `docker compose run --rm --no-deps resolver`.

## Migrating off workspaces.json

Three steps, and the third is a choice:

1. Point `DATABASE_URL` at the resolver's Postgres and either start once with `WORKSPACES_FILE` still set (the file seeds Postgres) or run `resolver workspace import ./workspaces.json` once.
2. Drop `WORKSPACES_FILE` (or set it to `none`) and restart: the resolver now runs DB-only, and the file never has to be mounted again.
3. Or keep the file mounted as an outage fallback: with both set, Postgres stays primary and the file answers only while Postgres is down — it can neither resurrect a suspended workspace nor serve a slug Postgres refused.

## Failing closed, and saying so

Without the file fallback, a Postgres outage refuses every verify with **`503 verifier_unavailable`** — never a `401`. The distinction matters more than it looks: a `401` tells the caller their credential is bad, sends a human to reset a password that was fine, and sends an agent into a re-auth loop. A `503` says *we* are the problem, retry later. Fail closed, and the status says whose fault it is.

The whole DB-only path is proven end to end: an automated gateway run stands up APISIX, the resolver, a stub engine and Postgres with **no workspace file mounted at all**, provisions the workspaces at runtime with `workspace add` exactly as an operator would, and passes the same checks as the file-based run — including that there is no restart between `add` and serve.

## Next

Which tokens get into which of those workspaces: [the tenancy post](../workspace-tenancy/) walks every combination, and [the series opener](../bring-your-own-identity/) covers how each provider's tokens are verified at all. For a stack to run it against, [run Minimal yourself](../minimal-setup-quick-start/).

*Source: the [Workspaces section](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/README.md#workspaces) of the [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver) README.*
