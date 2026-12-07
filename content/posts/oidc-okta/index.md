---
title: "Okta to Minimal: the groups claim and the missing policy"
description: "Set up Okta for Minimal: a groups claim on the default authorization server, the access policy a fresh org lacks, and a real-token check. With screenshots."
date: 2026-12-06
draft: false
tags: ["minimal", "oidc", "okta", "authentication", "sso"]
series: ["Bring Your Own Identity"]
author: "Littlebit Labs"
---

Okta's setup for [Minimal](https://littlebitlabs.com) is short — a group, a claim, a policy, an app — but two of those four steps fail silently if you skip them, and one of them is missing from a fresh org entirely. This post is the click-for-click version, done on a free Integrator org (2026-12-06); the token it mints passed the real-token check from [the series opener](../bring-your-own-identity/).

## Where Okta keeps the five decisions

| The resolver needs | Okta keeps it |
| --- | --- |
| `issuer` | The **authorization server's** URL (`https://<org>.okta.com/oauth2/default`) — not the org URL |
| `audience` | The authorization server's *audience* setting (default: `api://default`) |
| `roles_claim` | `groups` — but only after you add the claim yourself |
| `role_map` keys | Your group names |
| Tenancy | `workspaces` — one org, listed workspaces |

## resolver.json

```json
{
  "oidc": [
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
  ]
}
```

## Watch out

- **No groups claim in the token = no roles = `403 no_role_in_workspace`**, even for a perfectly good login. Okta does not include groups unless you configure the claim at Okta. This is the step most tutorials wave at and most readers skip.
- The org URL (`https://acme.okta.com`) and the authorization server URL differ; the `issuer` is the authorization server's.
- **A fresh org's default authorization server has no access policy**: every token request fails with `access_denied` until you add a policy and a rule (Security → API → default → Access Policies). The error blames your request. The cause is a screen that ships empty.
- A `Matches regex .*` group filter also puts the built-in `Everyone` group into the claim — harmless (unmapped groups are ignored), but never map `Everyone` in `role_map`. Everyone being an editor is a policy, just not one you meant to write.

## Step by step

1. **Create the group** — Directory → Groups → Add group (here `minimal-editors`), then open it and add your user.

   ![Okta's Add group dialog creating minimal-editors](01-create-group.png)

2. **Add the groups claim** — Security → API → default → Claims → Add claim: name `groups`, include in **Access** tokens, value type **Groups**, filter `Matches regex` `.*`. Without this step no token carries groups at all.

   ![The Add claim form on the default authorization server, configuring a groups claim for access tokens](02-groups-claim.png)

3. **Add an access policy** — same screen, Access Policies tab: Add New Access Policy, then Add rule. A fresh org ships with none, and until a policy and rule exist every token request fails with `access_denied`.

   ![The Access Policies tab with the new policy and rule a fresh org is missing](03-access-policy.png)

4. **Create an app to request tokens with** — Applications → Create App Integration (a SPA here). Leave **Proof of possession (DPoP)** unchecked — the wizard pre-checks it, and with it on, a plain bearer request is refused.

   ![The SPA app's general settings, with the pre-checked DPoP checkbox unticked](04-spa-app.png)

5. **Set the sign-in redirect URI** to wherever your app receives the callback.

   ![The app's sign-in redirect URI setting](05-spa-app-redirect-uri.png)

6. **Request the token** from the authorization server (issuer `https://<org>.okta.com/oauth2/default`, default audience `api://default`): the access token carries the top-level `groups` the snippet maps.

## Checked against a real token

The snippet is proven by a unit test that reads it out of the guide and verifies a locally signed token in Okta's documented claim shape through it. And on 2026-12-06 a real token, minted from a free Integrator org's default authorization server by the steps above, went through the real resolver: accepted with the mapped role, refused for the wrong workspace, refused as a tampered copy. The real claims sat exactly where this post says — top-level `groups`, a string `aud` of `api://default`, and the authorization-server issuer.

## Next

The same drill for [Auth0](../oidc-auth0/), [Clerk](../oidc-clerk/), [Google](../oidc-google/) and [Cognito](../oidc-cognito/) — or [the series opener](../bring-your-own-identity/) for the resolver and the harness. To stand up something for the token to reach, [run Minimal yourself](../minimal-setup-quick-start/).

*Source: the [Okta guide](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/docs/providers/okta.md) in [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver).*
