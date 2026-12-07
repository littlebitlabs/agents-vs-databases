---
title: "Non-human callers: AI agents over MCP, CI jobs and workspace tokens"
description: "How AI agents, MCP clients, CI jobs (GitHub Actions, GitLab CI) and Kubernetes pods authenticate to Minimal: provider tokens, workload identity and mk_ workspace tokens."
date: 2026-12-07T06:47:00Z
draft: false
tags: ["minimal", "mcp", "ai agents", "workload identity", "authentication"]
series: ["Inside the Auth Stack"]
author: "Littlebit Labs"
---

Most callers of a data API are not people any more. They are AI agents, CI jobs, cron scripts and services in a cluster. None of them can type a password or click "Sign in with Okta".

This post zooms in on the caller itself. It answers: **what can a non-human caller hold, so it never holds a database password?**

{{< video id="yASYk3h3Mf0" title="Non-human callers: AI agents, MCP and CI" >}}

[Watch on YouTube](https://youtu.be/yASYk3h3Mf0) · [All seven films, in order](https://www.youtube.com/playlist?list=PLEDuOAcb-LCg)

![The auth stack with the caller highlighted: the caller, an AI agent at Acme, gets a token from the identity provider and sends it with each request to the gateway.](overview.svg)

## Three kinds of credential

| Caller | What it holds | Checked by | Stored secret? |
| --- | --- | --- | --- |
| An agent or service that can get a token from your provider | A JWT from your identity provider | The resolver, against the provider's keys | Whatever your provider needs |
| A CI job or a pod | The platform's own short-lived OIDC token | The resolver, against the platform's keys | **None** |
| A script or agent that can only send a fixed header | A minted workspace token, `mk_…` | The resolver, by its hash in Postgres | Yes: the `mk_` token itself |

All three take the same path: gateway, resolver, engine. All three end as the same identity headers. The engine cannot tell them apart, and does not need to.

## 1. Our Acme agent: a provider token

This is the request the series has followed. The agent holds an access token from Acme's Okta, in the `minimal-viewers` group. The resolver checks it like any other JWT and the engine sees `X-User-Roles: viewer`.

The benefit: the agent is a normal identity at your provider. You disable it there, and the next token it gets is refused.

## 2. CI jobs and pods: workload identity

GitHub Actions, GitLab CI and Kubernetes can each mint a short-lived OIDC token for a job or a pod. No secret is stored anywhere. The token names the repository, project or service account it was minted for.

The resolver treats the platform as one more identity provider. The `role_map` turns **exactly your repository** into a role; any other repository maps to nothing and gets `403 no_role_in_workspace`. `X-User-ID` then names the repository and ref (or service account) that acted.

| Platform | Real token checked? |
| --- | --- |
| GitHub Actions | Yes, a real workflow token |
| Kubernetes | Yes, a real cluster (k3s) in an end-to-end test |
| GitLab CI | **Not yet real-token checked**: built from GitLab's documented claim shape |

The setup for each is in [CI without secrets](../workload-identity-ci/).

## 3. Scripts and agents with a fixed header: `mk_` tokens

Some agent frameworks can only send a static header. For them, the resolver mints workspace tokens:

```bash
resolver token mint --slug acme --roles viewer --expires 90d
```

The rules:

- The raw token is printed **once**. Postgres keeps only its sha256 hash.
- It carries **exactly** the roles given at mint. Never owner by default.
- It expires after 90 days unless you say otherwise.
- The caller sends it as `LB-Access-Token: mk_…`.
- Each workspace's token traffic is rate-limited (600 a minute by default).

There is also an admin API for an "API keys" screen. A signed-in user with the admin role mints tokens there, and a token acts as the user who minted it. **A workspace token can never mint or revoke tokens.**

## Agents over MCP

An MCP client, such as Claude or Cursor, sends a token in a header on every call. An optional `X-Session-Id` groups the calls into one audited session.

On a laptop install ([minimal-setup](../minimal-setup-quick-start/)), there is no gateway. Minimal's MCP listener checks the token itself, and is bound to `127.0.0.1`:

![One AI agent call on minimal-setup in five steps: the agent sends a JSON-RPC call to the MCP port with its access token in a header; the token is checked and must exist and not be expired, otherwise 401; MCP must be switched on for the space, and a call from another machine is refused because MCP is bound to 127.0.0.1; the tool runs with exactly the permissions of the token's role, otherwise 403 insufficient permissions; Minimal reads or writes the rows in Postgres and records the call under the agent's session.](minimal-setup-mcp-call.png)

![Minimal setup on your own machine: curl or your code, Minimal Studio and AI agents reach the minimal container, which serves the REST API on port 3045 and MCP on port 3046, both bound to 127.0.0.1; it reads and writes postgres inside the compose network and asks relay for a license check.](minimal-setup-architecture.png)

In a production stack such as [Pitstop](../minimal-pitstop-self-hosted/), MCP calls enter through the same gateway as every REST call, and get the same checks. Who the agent is comes from its token alone; no header it sends can override that.

Either way, the shape is the same: **the agent holds a token, never a database password**, and the token's role decides what each tool may do.

## How it fails

| What goes wrong | What the caller gets |
| --- | --- |
| CI token from another repository | `403 no_role_in_workspace` |
| `mk_` token revoked | `401 token_revoked` |
| `mk_` token expired | `401 token_expired` |
| `mk_` token never issued for this workspace | `401 token_never_issued` |
| Workspace token traffic over its limit | `429 rate_limited` |
| Workspace token tries to mint a token | `403 tokens_cannot_manage_tokens` |
| Agent's role may not write this table | `403` from the engine |

## Which to choose

- If the caller can get a token from your identity provider, use that. You manage it where you manage everyone else.
- If it is a CI job or a pod, use workload identity. Nothing to leak, nothing to rotate.
- If it can only hold a fixed header, mint an `mk_` token with the smallest role, and let it expire.

## The takeaway

No caller, human or not, ever holds a database password. Each holds a token. The resolver judges it, the engine applies its role, and every call is recorded under who made it.

**Before:** [the Minimal engine](../auth-stack-minimal-engine/). **Start of the series:** [one request, end to end](../inside-the-auth-stack/). The comic: [the agent, in panels](../auth-stack-non-human-callers-stick-figures/).

*Sources: [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver) ([docs/workload](https://github.com/littlebitlabs/minimal-auth-resolver/tree/main/docs/workload), [workspace tokens](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/README.md#workspace-tokens)), [minimal-setup](https://github.com/littlebitlabs/minimal-setup) ([guides/mcp.md](https://github.com/littlebitlabs/minimal-setup/blob/main/guides/mcp.md) and [docs/architecture](https://github.com/littlebitlabs/minimal-setup/tree/main/docs/architecture), for both diagrams) and [minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop) ([MCP developer guide](https://github.com/littlebitlabs/minimal-pitstop/blob/main/guides/mcp-developer-guide.md)).*
