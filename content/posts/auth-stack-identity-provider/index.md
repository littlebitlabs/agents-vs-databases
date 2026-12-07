---
title: "The identity provider: what Minimal needs from Okta, Auth0 or Entra ID"
description: "Minimal needs four things from any OIDC identity provider: issuer, signing keys (JWKS), audience and a roles claim. Auth0, Okta, Clerk, Cognito, Google, Entra ID, Keycloak, Zitadel."
date: 2026-12-07T06:57:00Z
draft: false
tags: ["minimal", "oidc", "authentication", "jwks", "sso"]
series: ["Inside the Auth Stack"]
author: "Littlebit Labs"
---

The identity provider is where the caller signs in. Minimal does not replace it and does not talk to your users. It only reads the token your provider signs.

This post answers one question: **what does Minimal need from your provider?** The answer is four things.

{{< video id="U25zG1RDGqs" title="The identity provider: what Minimal needs from it" >}}

[Watch on YouTube](https://youtu.be/U25zG1RDGqs) · [All seven films, in order](https://www.youtube.com/playlist?list=PLEDuOAcb-LCg)

![The auth stack with the identity provider highlighted: the caller signs in at the identity provider and gets a token; the resolver later fetches the provider's signing keys, cached.](overview.svg)

## What arrives

Nothing arrives at the provider from Minimal. The provider is **outside** the request path.

Our Acme agent signs in at Acme's Okta before it calls anything. How it signs in (a person's session, a machine client) is between the agent and Okta. Okta hands back an access token: a signed JWT.

Later, the resolver makes one kind of call to the provider: it fetches the **public signing keys** (the JWKS). It caches them. That is the only traffic between Minimal's side and your provider.

## The four things Minimal needs

| Need | What it is | Acme's Okta value |
| --- | --- | --- |
| **Issuer** | Who signed the token. Must equal the token's `iss` exactly | `https://acme.okta.com/oauth2/default` |
| **Signing keys** | The public keys (JWKS), found through OIDC discovery at the issuer | fetched, then cached |
| **Audience** | Who the token is for: your API's identifier at the provider | `api://default` |
| **Roles claim** | Where the provider puts the user's roles or groups | `groups` |

Plus one decision that is yours, not the provider's: **which workspaces this provider may enter.** You must say it, by list or by tenant. "Every workspace, any tenant" is not a configuration the resolver accepts. [The tenancy post](../workspace-tenancy/) walks every combination.

Here is Acme's whole entry, from the [Okta guide](../oidc-okta/):

```json
{
  "name": "okta",
  "issuer": "https://acme.okta.com/oauth2/default",
  "audience": "api://default",
  "roles_claim": "groups",
  "role_map": {
    "minimal-editors": "editor",
    "minimal-viewers": "viewer"
  },
  "workspaces": ["acme"]
}
```

The `role_map` is the bridge. Okta's group names are on the left. Minimal's roles are on the right. A group that is not in the map counts for nothing.

## Where each provider hides them

No two providers put these in the same place. The [Bring Your Own Identity series](../bring-your-own-identity/) has one post per provider, with every click.

| Provider | Roles live in | Real token checked? | Guide |
| --- | --- | --- | --- |
| Okta | `groups` | Yes | [Okta](../oidc-okta/) |
| Auth0 | `permissions` | Yes | [Auth0](../oidc-auth0/) |
| Clerk | `o.rol`, the organization role | Yes | [Clerk](../oidc-clerk/) |
| Amazon Cognito | `cognito:groups`; audience in `client_id` | Yes | [Cognito](../oidc-cognito/) |
| Google | no roles: the role map is an email allow-list | Yes | [Google](../oidc-google/) |
| Keycloak | `realm_access.roles` | Yes, end to end | [overview](../bring-your-own-identity/) |
| Microsoft Entra ID | `roles` | **Not yet real-token checked** | [overview](../bring-your-own-identity/) |
| Zitadel | built in: two settings | It is the sign-in [Pitstop](../minimal-pitstop-self-hosted/) ships | [overview](../adding-authentication-to-minimal/) |

"Real token checked" means a real free-tier account minted a real token, and the guide's own snippet accepted it. Entra ID's guide is built from Microsoft's documented claim shape only. We mark it until a real token has passed.

Any other OIDC provider that signs JWTs with RS256, ES256 or EdDSA fits the same shape. A provider whose access tokens are not JWTs can still work, through token introspection. See [every supported path](../adding-authentication-to-minimal/).

## What is handed on

The provider hands a signed token to the caller. Nothing else.

It never hands Minimal a password. It never needs a network route into your private network. The resolver reaches out to it, over HTTPS, for keys.

## How it fails

| What goes wrong | What the caller gets |
| --- | --- |
| The token's `iss` is not a configured issuer | `401 unknown_issuer` |
| The issuer matches but is not exact (a missing trailing slash) | `401 invalid_token` |
| The audience is wrong, or missing | `401 invalid_token` |
| The roles claim is empty, or no group is in `role_map` | `403 no_role_in_workspace` |
| The provider is down and no keys are cached | `503 verifier_unavailable` |

A provider outage does not open the door. Keys fetched in the last hour keep verifying. After that, the resolver refuses with `503` and says whose fault it is.

## The takeaway

Your provider keeps doing what it already does: sign people and machines in. Minimal needs an issuer, its public keys, an audience and a place to find roles. That is configuration, not code.

**Next:** [the gateway](../auth-stack-gateway/), where the token first touches your network. Or start from [the overview](../inside-the-auth-stack/). The comic: [the passport office, in panels](../auth-stack-identity-provider-stick-figures/).

*Source: [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver), [docs/providers](https://github.com/littlebitlabs/minimal-auth-resolver/tree/main/docs/providers) and the [OIDC section of the README](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/README.md#bring-your-own-identity-provider-oidc).*
