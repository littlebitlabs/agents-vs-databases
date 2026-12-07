---
title: "From an empty folder to a backend with sign-in"
description: "Deploy Minimal with Docker, put your identity provider in front of it, and build a governed backend with ten Claude Code skills. Which of four public repositories does what, and the order that works."
date: 2026-12-07T13:00:00Z
draft: false
tags: ["minimal", "tutorial", "docker", "authentication", "oidc", "keycloak", "mcp", "claude code"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Poster for the how-to film: deploy Minimal, add sign-in, build a backend"
  relative: true
---

You have an idea for an app and no backend. This post takes a small one, a lending library, from an empty folder to a backend that knows who is calling: members borrow books, librarians run their branch, and an AI agent records reminders.

{{< video id="xpdzIkTlMcU" title="Deploy Minimal, add sign-in, build a backend" >}}

[Watch on YouTube](https://youtu.be/xpdzIkTlMcU)

Four public repositories do the work, each with one job:

| Repository | Job |
|---|---|
| [minimal-setup](https://github.com/littlebitlabs/minimal-setup) | runs Minimal, its license relay and Postgres |
| [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver) | answers "who is calling?" in front of Minimal |
| [minimal-skill-chain](https://github.com/littlebitlabs/minimal-skill-chain) | builds the backend from one paragraph |
| [minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop) | Minimal with sign-in (Zitadel) and a gateway already wired |

You need the first. You need the second, or something like it, before real users arrive. The third is a way of building. The fourth is the shortcut to seeing it all.

You need Docker with Compose, a Minimal license (two files from the [license portal](https://license.littlebitlabs.com)) and, for step 3, Claude Code. Add your machine's public address under **Relay access** in the portal first, or the relay will refuse to start.

## 1. Deploy

```bash
mkdir ~/my-library && cd ~/my-library
git clone https://github.com/littlebitlabs/minimal-setup.git
cd minimal-setup/compose
./setup.sh <slug> minimal-license-<slug>.json minimal-license-secret-<slug>.json
./fetch-binaries.sh
docker compose up -d --build
curl http://127.0.0.1:3045/minimal/proof/v1/ping
# {"code":200,"status":"OK","message":"pong"}
```

Three containers come up. Only Minimal is published, and only on 127.0.0.1.

## 2. Put sign-in in front

Minimal does not sign your users in. It trusts the headers that say who is calling. On your laptop that is handy: you can be anyone with one flag. Facing users it is the opposite of what you want, so three things go in front:

- your **identity provider** (any OpenID Connect provider; we used a local Keycloak),
- a **gateway**, the only port anyone can reach, which drops identity headers the caller wrote,
- the **resolver**, which checks the token and writes the real ones.

Clone `https://github.com/littlebitlabs/minimal-auth-resolver` into `~/minimal-auth-resolver`, and in its `deploy/` folder set a real database password in `secrets/`. Those two files are tracked by git, so do not commit them. Point `gateway/apisix/apisix.yaml` at `"minimal:3045"`, describe your provider in `deploy/resolver.json`, and add an override so the gateway can reach Minimal:

```json
{ "oidc": [ {
    "name": "keycloak",
    "issuer": "http://keycloak:8080/realms/library",
    "audience": "minimal-api",
    "roles_claim": "realm_access.roles",
    "role_map": { "library-members": "member", "library-librarians": "librarian" },
    "user_claim": "preferred_username",
    "workspaces": ["library"]
} ] }
```

```yaml
# deploy/docker-compose.override.yml
services:
  resolver:
    environment: { RESOLVER_CONFIG: /etc/resolver/resolver.json }
    volumes: ["./resolver.json:/etc/resolver/resolver.json:ro"]
  gateway:
    networks: [public, private, engine]
networks:
  engine: { external: true, name: minimal-setup_default }
```

`user_claim` is the claim that must match the user ids in your tables. We used the username so the demo reads well; in production, store your provider's stable subject (`sub`) instead.

Run `docker compose up --build -d`. The door already works, in the sense that it says no:

```text
no token                     401 {"error":"no_credential"}
a signed-in member's token   401 {"error":"unknown_workspace"}
```

The second one is correct. There is no workspace yet, because there is no backend yet.

## 3. Build the backend

```bash
cd ~/my-library
git clone https://github.com/littlebitlabs/minimal-skill-chain ~/minimal-skill-chain
mkdir -p .claude && cp -r ~/minimal-skill-chain/.claude/skills .claude/
claude
```

Tell it that Minimal is already running in `./minimal-setup` (by default the chain starts its own), and describe your app:

> A library-lending backend. Members borrow copies and no copy is lent twice at once. Librarians see only their own branch. Members see their own loans. An AI reminder agent records one reminder per overdue loan, and can do nothing else.

The first skill writes `backend-plan.yaml` and stops. Nothing is created until you read it and say go. Read it as a contract. In our run it added a `return` call we had not asked for, and said so. Check that its role names and user ids are the ones your sign-in sends.

Then it builds: model, serve, govern, logic, agent, go-live, verify. Each step checks itself, and nothing moves past a failed check. In our run some steps failed first, and the agent fixed the step and ran it again. What you get at the end is a `VERIFICATION.md`; ours listed 87 claims, all passing.

Two of them matter more than the rest. Three members tried to borrow the same copy at once, for 20 rounds: one winner every time. With the guard switched off, all three won every time. The second result is what makes the first worth something.

Check the agent's role. Since skill chain v0.7.2, the reminder agent gets its project's **read** role only. On Minimal 0.69.2 that is enough for its job, and the database login behind its action has row security too. The **write** role is for an agent you trust to configure things. When our run used an earlier version that gave the agent write, it could register a query of its own and read every loan. The older event-tickets example still gives its agent write; don't copy that on newer versions.

## 4. Connect the two

One command teaches the door your workspace, with the ids the plan used:

```bash
cd ~/minimal-auth-resolver/deploy
docker compose run --rm --no-deps resolver workspace add --slug library \
  --org-id library --project-id lending --space-id dev --feature-id app
# workspace library saved — it serves immediately, no restart
```

Now Mia signs in at your provider and calls with her token:

```bash
curl -H "Host: library.api.localhost" -H "Authorization: Bearer $MIA" \
  "http://127.0.0.1:9080/minimal/api/rest/auto/v1/lib/lend/pg/library/my_loans?ps=20&pg=0&fc=id,member_id"
# [{"id":1,"member_id":"mia"},{"id":3,"member_id":"mia"}]
```

She borrows copy 1 (`201`). Max tries the same copy and gets `424`, "that copy is not available". Lena, a librarian, sees her branch's loans. When Mia adds `X-User-ID: lena` to her own request, she still gets Mia's rows, and asking for the branch view with a forged role gets `403`. A signed-in user with no role here gets `403 no_role_in_workspace`.

Go around the gateway, straight to port 3045, with the same forged headers and no token, and Minimal believes them. That is the whole reason for the gateway: keep Minimal private.

**The agent needs its own route.** It calls over MCP with a Minimal token, which the resolver does not know and refuses (`401 token_never_issued`). Add a second route to `apisix.yaml`, above the `#END` line:

```yaml
  - id: mcp
    priority: 10
    hosts: ["*.api.localhost"]
    uri: /minimal/mcp/*
    plugins:
      serverless-pre-function:
        phase: rewrite
        functions:
          - |
            return function(conf, ctx)
              local core = require("apisix.core")
              for _, name in ipairs({"X-Org-ID", "X-Project-ID", "X-Space-ID", "X-Feature-ID",
                                     "X-User-ID", "X-User-Role", "X-User-Roles", "X-Server-Key"}) do
                core.request.set_header(ctx, name, nil)
              end
            end
    upstream:
      type: roundrobin
      nodes:
        "minimal:3046": 1
```

It drops the identity headers like the first route, asks nobody, and passes the token to Minimal's MCP port, which checks it.

## Or start with the box

[minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop) is one compose file with sign-in bundled: Zitadel comes configured, so auth works out of the box, along with a gateway, a sample dataset and a sample app. Add your license, `docker compose up -d --wait`, then `docker compose run --rm tour`. When it prints `Done.`, an editor has read salaries and a viewer has been refused them. The local mode is plain HTTP; TLS comes when you put it on your network or a domain. It is a good way to see the pattern before you assemble it yourself.

## Before real users

- Publish the gateway only. The sample compose publishes port 9080 on every interface, so put TLS in front.
- Keep the license files, `secrets/` and the chain's `.state/` out of git.
- Check the agent's role is read only.

What is left after this is your app's screens.

**Try Minimal, available in GitHub:** [github.com/littlebitlabs/minimal-setup](https://github.com/littlebitlabs/minimal-setup)
