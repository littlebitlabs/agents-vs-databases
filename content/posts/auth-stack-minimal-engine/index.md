---
title: "The Minimal engine: a REST API with no sign-in code, on purpose"
description: "The Minimal engine has no sign-in code. It trusts the identity headers the gateway sets (X-Org-ID, X-User-ID, X-User-Roles) and applies the role: zero-trust edges, RBAC inside."
date: 2026-12-07T06:49:00Z
draft: false
tags: ["minimal", "rbac", "rest api", "zero trust", "security"]
series: ["Inside the Auth Stack"]
author: "Littlebit Labs"
---

The Minimal engine serves your REST API and MCP tools from your database schema. It has **no sign-in code.** It never sees a password, and it does not check your provider's token: the resolver does. It does check its own access tokens.

That is not a gap. It is the design. Auth is easy to get subtly wrong, so all of it lives in one small, tested place: the resolver. The engine's job starts after that.

{{< video id="9uNsCwQVOlY" title="The Minimal engine: no sign-in code, on purpose" >}}

[Watch on YouTube](https://youtu.be/9uNsCwQVOlY) · [All seven films, in order](https://www.youtube.com/playlist?list=PLEDuOAcb-LCg)

![The auth stack with the Minimal engine highlighted: the gateway forwards the request with identity headers to the engine, which sits on the private network and has no sign-in code.](overview.svg)

## What arrives

Our Acme agent's request, after the gateway has cleaned it and the resolver has said yes:

```http
GET /orders HTTP/1.1
X-Org-ID: <acme's org id>
X-Project-ID: <acme's project id>
X-Space-ID: <acme's space id>
X-Feature-ID: <acme's feature id>
X-User-ID: <the token's sub>
X-User-Roles: viewer
```

No `Authorization` header matters here. The engine reads these headers and only these.

## Why trusting headers is safe here

Trusting a header sounds dangerous. It is safe only because of two rules the rest of the stack keeps:

1. **The gateway strips** any identity header the caller sent, then copies on only the resolver's.
2. **The engine is reachable only through the gateway.** It sits on a private network. No public port.

Break either rule and anyone can be anyone. That is why the [gateway post](../auth-stack-gateway/) is the longest checklist in this series.

## What is checked

Now the engine knows **who** is calling. It decides **what they may do**. Three gates, in order (the [What an agent passes through](../what-an-agent-passes-through/) post covers them in depth):

1. **The lock.** Each table has a per-operation, per-channel switch: open to your app over REST, say, and locked to agents over MCP. The lock is checked before the role.
2. **The role.** The table's permission template meets the caller's roles. For Acme: `viewer` may read `orders`. It may not write.
3. **The rows.** A column can be bound to the caller's identity, so two callers with the same role see different rows.

The workspace ids (`X-Org-ID` and friends) say whose data this is: organization, project, space. They came from the resolver's workspace record, not from the token.

## What is handed on

The answer: Acme's orders, the rows a `viewer` may read. And one audit record, under the caller's identity.

Here is where the engine sits in the self-hosted [Pitstop](../minimal-pitstop-self-hosted/) stack. Core is reached only through the gateway:

![Pitstop on your own machine: browser, API tools, AI assistants and Minimal Studio reach Caddy over HTTPS, then the APISIX gateway, which drops forged identity headers, checks every call and rate-limits; the gateway asks the resolver and Zitadel sign-in, then calls Minimal Core, which serves the REST data API and MCP, trusts only what the gateway says and knows your role so it can allow or refuse; four Postgres databases sit on a private network, never exposed.](pitstop-architecture.png)

## How it fails

| What goes wrong | What the caller gets |
| --- | --- |
| The table is locked for this operation | `403` |
| The role may not do this on this table | `403`, naming the role it judged |
| The table is hidden from this role | Looks the same as a table that does not exist |
| No identity headers at all | The resolver already refused; the engine never got the request |

The engine's refusals are about **permission**, not identity. Identity refusals happened earlier, at the resolver.

## Development versus production

| | Who writes the identity headers |
| --- | --- |
| **Development** (engine direct) | You do, with a `curl -H` flag. That is how you test your rules quickly |
| **Production** | Only the resolver, and the engine is reachable through the gateway alone |

Same engine, same rules. In production you just cannot write the headers yourself any more.

## The takeaway

The engine applies roles. It does not check passwords or tokens, because it never gets either. Swap your identity provider and the engine does not change.

**Next:** [non-human callers](../auth-stack-non-human-callers/): AI agents over MCP, CI jobs and workspace tokens. Before: [the workspace store](../auth-stack-workspace-store/). Start: [the overview](../inside-the-auth-stack/). The comic: [the librarian, in panels](../auth-stack-minimal-engine-stick-figures/).

*Sources: [minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop) ([guides/architecture.md](https://github.com/littlebitlabs/minimal-pitstop/blob/main/guides/architecture.md), for the stack diagram) and [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver) ([identity headers](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/README.md#identity-headers-written-on-success)).*
