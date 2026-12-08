---
title: "Auth0 to Minimal: RBAC, organizations and one JSON entry"
description: "Set up Auth0 for Minimal: an API with RBAC, permissions in the access token, Organizations for multi-tenancy. Checked against a real token, with screenshots."
date: 2026-12-06
draft: false
tags: ["minimal", "oidc", "auth0", "authentication", "sso"]
series: ["Bring Your Own Identity"]
author: "Littlebit Labs"
---

Auth0 is where many teams already keep their logins, which makes it the natural first stop in this series: point [Minimal](https://littlebitlabs.com)'s resolver at your tenant and the tokens you already mint become the identity your database API runs on. The setup below was done click for click on a free tenant (2026-12-06), and the token it mints passed the real-token check from [the series opener](../bring-your-own-identity/) — accepted with the mapped role, wrong workspace refused, tampered copy refused.

## Where Auth0 keeps the five decisions

| The resolver needs | Auth0 keeps it |
| --- | --- |
| `issuer` | `https://<tenant>/` — **with the trailing slash** |
| `audience` | The *identifier* of the API you create (Applications → APIs) |
| `roles_claim` | `permissions` — once RBAC is on and permissions go into the token |
| `role_map` keys | The permission values you define on that API |
| `tenant_claim` | `org_id`, if you use Auth0 Organizations |

## resolver.json

```json
{
  "oidc": [
    {
      "name": "auth0",
      "issuer": "https://acme.eu.auth0.com/",
      "audience": "https://minimal.acme.example/api",
      "roles_claim": "permissions",
      "role_map": {
        "minimal:edit": "editor",
        "minimal:view": "viewer"
      },
      "tenant_claim": "org_id"
    }
  ]
}
```

Bind each workspace to its Auth0 organization in the workspace file:

```jsonc
{ "slugs": { "acme": { "org_id": "…", "project_id": "…", "space_id": "…", "feature_id": "…",
                       "tenants": { "auth0": "org_a1B2c3D4e5F6g7H8" } } } }
```

Single tenant (no Organizations)? Drop `tenant_claim` and list the workspaces: `"workspaces": ["acme"]`.

A custom roles claim added by an Action works the same way as `permissions` — point `roles_claim` at its full, URL-shaped name.

## Watch out

- **The issuer ends with a slash.** Auth0's `iss` is `https://<tenant>/` — copy it exactly or every token is refused with `invalid_token`. This is the cheapest mistake in the whole series to make and the cheapest to fix.
- A token requested **without `audience=` set** is an *opaque* token for the userinfo endpoint, not a JWT for your API. The resolver refuses it; request the audience.
- A claim name that is a URL (custom claims must be) is matched by its exact name, dots included.
- With `scope=openid` the token's `aud` is an **array** — your API identifier plus the tenant's `/userinfo`. The resolver matches `audience` against any element, so the snippet needs no change.
- **Organizations needs the New Universal Login** experience (a tenant-wide switch), and the role must be assigned on the organization's **Members** tab — a tenant-level role assignment alone leaves `permissions` empty for an organization login. A real token taught us that one.

## Step by step

1. **Create the API** — Applications → APIs → Create API. The *identifier* you choose is the snippet's `audience`; apps must request tokens with `audience=` set to it.

   ![Auth0's Create API dialog, where the identifier chosen becomes the resolver's audience](01-create-api.png)

2. **Turn on RBAC** — the API's Settings tab, RBAC Settings: switch on both **Enable RBAC** and **Add Permissions in the Access Token**. The second switch is the one that puts `permissions` where the resolver looks.

   ![The API's RBAC settings with Enable RBAC and Add Permissions in the Access Token switched on](02-rbac-settings.png)

3. **Define the permissions** — the API's Permissions tab: add the values the snippet maps (`minimal:edit`, `minimal:view`).

   ![The API's Permissions tab listing minimal:edit and minimal:view](03-permissions.png)

4. **Create a role that carries them** — User Management → Roles → Create role, then its Permissions tab → Add Permissions, picked off this API.

   ![A role's Permissions tab with the API's permissions attached](04-role.png)

5. **Multi-tenant only: create the organization** — Organizations → Create. Its Organization ID (`org_…`) is what the workspace file binds. Organizations needs the **New Universal Login** (Branding → Universal Login), a tenant-wide switch.

   ![The organization's page showing the org_ Organization ID the workspace file binds](05-organization.png)

6. **Check the app's grant types** — the application's Settings → Advanced Settings → Grant Types. Apps used by organization members may only use Implicit, Authorization Code, Refresh Token, Client Credentials, Passkey and MFA.

   ![The application's Grant Types panel under Advanced Settings](06-app-grant-types.png)

7. **Add the member and the role inside the organization** — the organization's **Members** tab: add the user, then assign the role right there. A tenant-level role assignment alone leaves `permissions` empty on an organization login.

   ![Assigning the role on the organization's Members tab, where it actually counts](08-org-member-role.png)

8. **Log in through the organization** — the authorize request carries `organization=org_…` and `audience=` your API identifier; Auth0 shows the organization's login page, and the token comes back with `org_id` and `permissions` where the snippet expects them.

   ![The organization's login page shown for an authorize request that names the organization](07-authorize-login.png)

## Checked against a real token

The snippet above is proven two ways. A unit test reads it out of the guide and verifies a locally signed token in Auth0's documented claim shape through it, so the guide cannot drift from what the code accepts. And on 2026-12-06 a real token — an organization login on a free tenant, minted by exactly the steps above — went through the real resolver: accepted with the mapped role, refused for the wrong workspace, refused as a tampered copy. The real claims sat exactly where this post says: a `permissions` list, a top-level `org_id`, and that slash-ended issuer.

## Next

The same drill for [Okta](../oidc-okta/), [Clerk](../oidc-clerk/), [Google](../oidc-google/) and [Cognito](../oidc-cognito/) — or [the series opener](../bring-your-own-identity/) for how the resolver and the real-token harness work. Nothing to point the token at yet? [Run Minimal yourself](../minimal-setup-quick-start/) in about ten minutes.

*Source: the [Auth0 guide](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/docs/providers/auth0.md) in [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver).*
