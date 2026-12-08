---
title: "The gateway: the only public door, with forward auth"
description: "Why the gateway in front of Minimal strips caller-sent identity headers and asks the resolver first. Forward auth with APISIX, nginx, Traefik, Envoy, Caddy or Kong."
date: 2026-12-07T06:55:00Z
draft: false
tags: ["minimal", "api gateway", "forward auth", "apisix", "security"]
series: ["Inside the Auth Stack"]
author: "Littlebit Labs"
---

The gateway is the only part of the stack the internet can reach. It does not judge tokens. It makes sure **nobody else can pretend to have judged them.**

That sounds small. It is the part that holds the whole design together.

{{< video id="Q8ft3n7wY0g" title="The gateway: the only public door" >}}

[Watch on YouTube](https://youtu.be/Q8ft3n7wY0g) · [All seven films, in order](https://www.youtube.com/playlist?list=PLEDuOAcb-LCg)

![The auth stack with the gateway highlighted: the caller sends the request and token to the gateway, the only public port; the gateway asks the resolver and, on 200, forwards the request with identity headers to the engine.](overview.svg)

## Why the gateway matters

The Minimal engine has no sign-in code. It trusts identity headers such as `X-User-Roles`. So whoever can put those headers on a request can be anyone.

The gateway's job is simple to state: **only the resolver gets to write those headers.**

## What arrives

Our Acme agent sends:

```http
GET /orders HTTP/1.1
Host: acme.api.example.com
Authorization: Bearer eyJ…
```

A careless or hostile caller might also send `X-User-Roles: owner`. The gateway expects that.

## What is checked

The tested reference is Apache APISIX. Its config ships in [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver/tree/main/gateway/apisix). On every request it does these, in order:

1. **Refuse credentials in the URL** (`?access_token=` and friends) and the old `X-Power-Token` header.
2. **Strip** the caller's own `X-Org-ID`, `X-Project-ID`, `X-Space-ID`, `X-Feature-ID`, `X-User-ID`, `X-User-Role` and `X-User-Roles`. Also spelled with underscores.
3. **Set the workspace from the host name.** `acme.api.example.com` becomes `X-Trial-Slug: acme`. Never from a header the caller sent.
4. **Overwrite the client address** with the real connection address. The caller's own `X-Forwarded-For` is dropped.
5. **Ask the resolver**: `POST /auth/verify`, passing only `Authorization`, `LB-Access-Token`, the workspace and the address.
6. **On `200`**, copy the resolver's identity headers onto the request, and only those, then call the engine.

The gateway never reads the token. It does not need to.

### Who does the rate limiting?

The resolver counts verifies per client address: 600 a minute by default, then `429 rate_limited`. It can only count honestly if the address is real. That is why step 4 exists. A caller who could choose its own address could dodge the limit, or spend someone else's. (The Pitstop stack's APISIX also rate-limits at the door.)

## What is handed on

To the resolver: the credential, the workspace and the real address. Nothing else.

To the engine: the original request, minus anything the caller tried to forge, plus the identity headers the resolver wrote.

This is the self-hosted [Pitstop](../minimal-pitstop-self-hosted/) version of the same walk. Steps 3 and 5 are the gateway's:

![One API call in six steps: you send a request with a bearer token; Caddy ends TLS; the gateway drops forged identity headers and clears credentials from the URL, refusing callers over their limit; the resolver verifies the token and looks up the workspace and roles, refusing with 401 or 403; the gateway stamps the verified identity headers from the resolver's answer only; Minimal Core applies your role and refuses with a 403 if it may not; on success your data comes back.](pitstop-request-flow.png)

## How it fails

| What goes wrong | Result |
| --- | --- |
| Caller sends `X-User-Roles: owner` | Removed. The engine never sees it |
| Token in the URL | Refused at the gateway |
| Resolver says `401` or `403` | Same status and reason go back. The engine is not called |
| Resolver does not answer | Refused. A resolver that is down must never mean "let it through" |
| Engine reachable without the gateway | Anyone can claim to be anyone. Keep it on a private network |

The last row is a deployment rule, not a feature. The resolver, the engine and Postgres must not be reachable from outside. Only the gateway port is published.

## Bring your own gateway

Any proxy that can ask an auth endpoint before forwarding can do this job:

| Gateway | Its forward-auth feature | Tested here? |
| --- | --- | --- |
| Apache APISIX | `forward-auth` plugin | **Yes**, a real APISIX in an end-to-end test |
| nginx | `auth_request` | You translate the APISIX config |
| Traefik | `forwardAuth` middleware | You translate |
| Envoy | `ext_authz` filter | You translate |
| Caddy | `forward_auth` | You translate |
| Kong | an auth plugin | You translate |

Whichever you pick, run this checklist before you trust it: strip the seven headers, set the workspace yourself, overwrite the client address, refuse credentials in the URL, keep the resolver and engine private. The APISIX end-to-end test proves forged headers never reach the engine, even spelled with underscores. Do the same check on yours.

## The takeaway

The gateway does not decide who you are. It guarantees that only the resolver does.

**Next:** [the resolver](../auth-stack-resolver/), where the token is actually judged. Before: [the identity provider](../auth-stack-identity-provider/). Start: [the overview](../inside-the-auth-stack/). The comic: [the doorman, in panels](../auth-stack-gateway-stick-figures/).

*Sources: [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver) ([gateway/apisix](https://github.com/littlebitlabs/minimal-auth-resolver/tree/main/gateway/apisix), [docs/deploy.md](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/docs/deploy.md)) and [minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop) ([guides/architecture.md](https://github.com/littlebitlabs/minimal-pitstop/blob/main/guides/architecture.md), for the request-flow diagram).*
