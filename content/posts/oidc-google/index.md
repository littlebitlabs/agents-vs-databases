---
title: "Google sign-in for Minimal: an allow-list, not roles"
description: "Google ID tokens prove who someone is but carry no roles, so the role map becomes an allow-list by email. Setup, limits, and a real-token check."
date: 2026-12-06
draft: false
tags: ["minimal", "oidc", "google", "authentication", "sso"]
series: ["Bring Your Own Identity"]
author: "Littlebit Labs"
---

Google is the provider most people already have and the one that does the least for you. Its ID tokens prove *who* someone is, but carry **no roles or groups** — so when [Minimal](https://littlebitlabs.com)'s resolver maps roles, the map becomes an allow-list by email: only the people you name get in. Fine for a small team; for group-based access put Google behind Keycloak or another IdP instead. This post is the honest version of that trade, checked against a real Google token (2026-12-06).

## Where Google keeps the five decisions

| The resolver needs | Google keeps it |
| --- | --- |
| `issuer` | `https://accounts.google.com` — usually with the scheme, but check (below) |
| `audience` | Your OAuth client's id (Cloud console → Credentials) |
| `roles_claim` | There isn't one — point it at `email` and map people |
| `role_map` keys | The email addresses you allow |
| Tenancy | `workspaces` — listed |

## resolver.json

```json
{
  "oidc": [
    {
      "name": "google",
      "issuer": "https://accounts.google.com",
      "audience": "123456789012-abcdefghij.apps.googleusercontent.com",
      "user_claim": "email",
      "roles_claim": "email",
      "role_map": {
        "ops@acme.example": "owner",
        "dev@acme.example": "editor"
      },
      "workspaces": ["acme"]
    }
  ]
}
```

## Watch out

- **Every allowed person is one `role_map` line.** Removing access = removing the line and restarting the resolver. This is a feature at five people and a liability at fifty — know which team you are.
- Verify **ID tokens**: Google's access tokens are opaque and carry no claims to map.
- The web authorization-code flow mints `iss` **with** the scheme (`https://accounts.google.com`), as the snippet has it. Some other flows — notably older Android/iOS sign-in libraries — use the scheme-less `accounts.google.com`; the resolver matches exactly, so check a real token's `iss` first.
- The resolver does not check `email_verified`: the allow-list is only as strong as Google's verification of those addresses.

## Step by step: see a real token in two minutes

The OAuth 2.0 Playground mints a real Google ID token with no setup (it was what the 2026-12-06 check used). For production, create your own OAuth client and use its id as `audience`.

1. Open <https://developers.google.com/oauthplayground>. In **Step 1**, type `openid email profile` into *Input your own scopes* and click **Authorize APIs**; sign in and allow.

   ![The OAuth Playground's Step 1 with the scopes entered and the Authorize APIs button](01-scopes-authorize.png)

2. Back from the redirect, **Step 2** opens — click **Exchange authorization code for tokens**.

   ![The Playground's Step 2 panel after the redirect](02-exchange-step.png)

   ![The Exchange authorization code for tokens button](03-exchange-button.png)

3. The JSON response holds `id_token` — the thing the resolver verifies (the access token is opaque). Afterwards, revoke the Playground's access at myaccount.google.com → Security → Third-party access.

## Checked against a real token

The snippet is proven by a unit test that reads it out of the guide and verifies a locally signed token in Google's documented claim shape through it. And on 2026-12-06 it was checked against a real Google token through the real resolver: accepted with the mapped role, refused for the wrong workspace, refused as a tampered copy. The snippet was right as written — the only provider in this series that needed no correction, which feels fitting for the one that also offers the least.

## Next

The same drill for [Auth0](../oidc-auth0/), [Okta](../oidc-okta/), [Clerk](../oidc-clerk/) and [Cognito](../oidc-cognito/) — or [the series opener](../bring-your-own-identity/) for the resolver and the harness. To stand up something to sign in to, [run Minimal yourself](../minimal-setup-quick-start/).

*Source: the [Google guide](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/docs/providers/google.md) in [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver).*
