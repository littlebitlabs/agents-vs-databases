---
title: "Clerk to Minimal: the JWT template that actually works"
description: "Set up Clerk for Minimal: a B2B app, a JWT template with the org claims a token won't inherit, and 60-second tokens. Checked against a real token."
date: 2026-12-06
draft: false
tags: ["minimal", "oidc", "clerk", "authentication", "sso"]
series: ["Bring Your Own Identity"]
author: "Littlebit Labs"
---

Clerk is the pleasant one in this series — until the JWT template. Clerk session tokens carry no audience by default, so you create a template that sets one; and a template token does **not** inherit the session token's organization claims, so a template that only sets `aud` mints tokens with no organization at all. That second sentence cost a real afternoon, which is why this post exists. Done click for click on a free dev instance (2026-12-06); the token passed the real-token check from [the series opener](../bring-your-own-identity/).

## Where Clerk keeps the five decisions

| The resolver needs | Clerk keeps it |
| --- | --- |
| `issuer` | Your instance's **Frontend API URL** (custom domain, or `https://<slug>.clerk.accounts.dev`) |
| `audience` | Nowhere, until a **JWT template** sets `aud` (here `minimal-api`) |
| `roles_claim` | `o.rol` — the template's organization role claim |
| `role_map` keys | The *prefixed* form the template emits: `org:admin`, `org:member` |
| `tenant_claim` | `o.id` — the organization id |

The template must add the organization claims itself:

```jsonc
{ "aud": "minimal-api",
  "o": { "id": "{{org.id}}", "rol": "{{org.role}}", "slg": "{{org.slug}}" } }
```

One subtlety worth reading twice: with Organizations on, version 2 *session* tokens carry the member's role in `o.rol` **without** the `org:` prefix — but the `{{org.role}}` template shortcode renders the **prefixed** form (`org:admin`). The snippet below maps the prefixed form, matching what the template emits.

## resolver.json

```json
{
  "oidc": [
    {
      "name": "clerk",
      "issuer": "https://clerk.acme.example",
      "audience": "minimal-api",
      "roles_claim": "o.rol",
      "role_map": {
        "org:admin": "owner",
        "org:member": "editor"
      },
      "tenant_claim": "o.id"
    }
  ]
}
```

Bind each workspace to its Clerk organization:

```jsonc
{ "slugs": { "acme": { "…": "…",
                       "tenants": { "clerk": "org_2w9IfBrPmcpi0IeBVaKtA7R94W" } } } }
```

## Watch out

- **Token version matters**: version 1 session tokens keep the role in `org_role` (with an `org:` prefix) and the org in `org_id`. Check a real token and point `roles_claim`/`tenant_claim` at what it actually carries.
- Without a JWT template there is no `aud`, and the resolver refuses the token (`invalid_token`).
- A template without the `o` claims above mints tokens that carry **no organization at all** (`403 no_role_in_workspace`), even when an organization is active in the session.
- `role_map` keys must match what *your* token carries: `org:admin` from a template's `{{org.role}}`, bare `admin` from a v2 session token's `o.rol`.
- Template tokens live **60 seconds** by default — mint, use, re-mint; don't store them. Anything you built around saving a token somewhere is now a bug with a one-minute fuse.

## Step by step

1. **Create the application** — pick type **B2B**: that alone switches Organizations on, no separate configuration step.

   ![Clerk's create-application screen with the B2B type selected](01-create-application.png)

   ![The wizard confirming Organizations are enabled for the new application](02-enable-organizations.png)

2. **Create the JWT template** — Developer → JWT templates → New template (here `minimal`). The form shows your issuer (the Frontend API URL) and the JWKS endpoint; default lifetime is 60 seconds. An `aud`-only template is **not enough** — it mints tokens with no organization claims at all:

   ![A JWT template that only sets aud — the one that mints tokens without org claims](04-jwt-template.png)

   Set the claims to the full shape instead (the working configuration):

   ![The JWT template with the o claims block — the working configuration](06-jwt-template-org-claims.png)

3. **Organizations** — you can create one in the dashboard (Organizations → Create organization) and assign a creator…

   ![Clerk's Create organization dialog](03-create-org.png)

   …but note the Account Portal's B2B onboarding walks each first user through creating **their own** organization and makes them its `org:admin`; a dashboard-made org they are not in stays unused.

4. **App users sign up at the Account Portal** (`https://<slug>.accounts.dev/sign-up` on a dev instance):

   ![The Account Portal's sign-up page on a dev instance](05-account-portal-signup.png)

5. **Mint a token** from a signed-in session with `session.getToken({ template: "minimal" })` — and re-mint rather than store it: it lives 60 seconds.

## Checked against a real token

The snippet is proven by a unit test that reads it out of the guide and verifies a locally signed token in Clerk's documented v2 claim shape through it. And on 2026-12-06 a real token, minted from a JWT template on a free dev instance, went through the real resolver: accepted with the mapped role, refused for the wrong workspace, refused as a tampered copy. Reality fixed this guide twice — the missing-`o`-claims trap and the prefixed `{{org.role}}` — and the template JSON and `role_map` keys above come from that check.

## Next

The same drill for [Auth0](../oidc-auth0/), [Okta](../oidc-okta/), [Google](../oidc-google/) and [Cognito](../oidc-cognito/) — or [the series opener](../bring-your-own-identity/) for the resolver and the harness. To have something to call, [run Minimal yourself](../minimal-setup-quick-start/).

*Source: the [Clerk guide](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/docs/providers/clerk.md) in [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver).*
