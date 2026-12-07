---
title: "Cognito to Minimal: no aud claim, one CloudShell paste"
description: "Set up Amazon Cognito for Minimal: a Lite-tier pool, groups in cognito:groups, the audience that isn't in aud — and a free-tier CloudShell setup to paste."
date: 2026-12-06
draft: false
tags: ["minimal", "oidc", "cognito", "aws", "authentication"]
series: ["Bring Your Own Identity"]
author: "Littlebit Labs"
---

Cognito is AWS's identity provider, and it comes with two surprises the documentation does not lead with: its access tokens carry **no `aud` claim at all**, and a new user pool quietly defaults to a **billed** tier. Both are handled below. The whole setup runs as paste-ready commands in CloudShell — no console clicking — and it is the exact free-tier setup the 2026-12-06 real-token check used; the token passed the check from [the series opener](../bring-your-own-identity/).

## Where Cognito keeps the five decisions

| The resolver needs | Cognito keeps it |
| --- | --- |
| `issuer` | `https://cognito-idp.<region>.amazonaws.com/<pool-id>` |
| `audience` | The app client's id — in the top-level `client_id` claim, **not** `aud` |
| `roles_claim` | `cognito:groups` — put users in groups |
| `role_map` keys | Your group names |
| Tenancy | `workspaces` — one pool, one issuer, listed workspaces |

## resolver.json

```json
{
  "oidc": [
    {
      "name": "cognito",
      "issuer": "https://cognito-idp.eu-west-1.amazonaws.com/eu-west-1_a1B2c3D4e",
      "audience": "7q9lmn012abcdefghij345klm",
      "audience_claim": "client_id",
      "roles_claim": "cognito:groups",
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

- **Access tokens carry no `aud` claim** — measured against a real token, not just Cognito's docs: the app client id sits top-level in `client_id`, hence `audience_claim` above. (ID tokens do carry `aud`, but they authorize the app, not your API — verify access tokens.)
- One user pool = one issuer; a second pool is a second entry.
- **Pricing trap**: new user pools default to the billed **Essentials** tier; the free tier is **Lite** (`--user-pool-tier LITE`, or Settings → User pool tier), and machine-to-machine app clients are billed per client. A public client with `ALLOW_USER_PASSWORD_AUTH` (off by default — enable it explicitly) mints test tokens for free.
- A user in **no groups** gets a token without `cognito:groups` at all; the resolver then refuses with `403 no_role_in_workspace` — the right failure, but worth knowing when a fresh user "mysteriously" gets no access.
- `sub` (the default `user_claim`) is an opaque UUID; access tokens also carry `username` top-level if you want readable user ids in `X-User-ID`.

## Step by step (CloudShell, no console clicking)

Paste-ready in **CloudShell** (the terminal icon in the AWS console header, which carries your console session's credentials):

![A CloudShell session running the pool, client, group and user setup commands](01-cloudshell-setup.png)

1. Create the pool (Lite tier), a public app client, a group and a user:

   ```bash
   POOL=$(aws cognito-idp create-user-pool --pool-name minimal-check-pool \
       --user-pool-tier LITE --query UserPool.Id --output text) \
   && CLIENT=$(aws cognito-idp create-user-pool-client --user-pool-id "$POOL" \
       --client-name minimal-check-app --no-generate-secret \
       --explicit-auth-flows ALLOW_USER_PASSWORD_AUTH ALLOW_REFRESH_TOKEN_AUTH \
       --query UserPoolClient.ClientId --output text) \
   && aws cognito-idp create-group --user-pool-id "$POOL" --group-name minimal-editors >/dev/null \
   && aws cognito-idp admin-create-user --user-pool-id "$POOL" \
       --username minimal-check-user --message-action SUPPRESS >/dev/null \
   && aws cognito-idp admin-add-user-to-group --user-pool-id "$POOL" \
       --username minimal-check-user --group-name minimal-editors \
   && echo "POOL=$POOL  CLIENT=$CLIENT  REGION=$AWS_REGION"
   ```

2. Set the user's password, typed invisibly (CloudShell is bash):

   ```bash
   read -s -p 'password: ' PW && echo && aws cognito-idp admin-set-user-password \
     --user-pool-id "$POOL" --username minimal-check-user --password "$PW" --permanent && unset PW
   ```

3. Sign in through the **unauthenticated** `InitiateAuth` API — this step needs no AWS credentials, so it can run anywhere:

   ```bash
   read -s -p 'password: ' PW && echo && curl -sS "https://cognito-idp.$AWS_REGION.amazonaws.com/" \
     -H 'X-Amz-Target: AWSCognitoIdentityProviderService.InitiateAuth' \
     -H 'Content-Type: application/x-amz-json-1.1' \
     -d "$(jq -n --arg c "$CLIENT" --arg p "$PW" \
       '{AuthFlow:"USER_PASSWORD_AUTH",ClientId:$c,AuthParameters:{USERNAME:"minimal-check-user",PASSWORD:$p}}')" \
     | jq -r .AuthenticationResult.AccessToken > token.txt; unset PW
   ```

   `token.txt` now holds the access token the resolver verifies.

4. Tear it all down with one command (takes the client, group and user with it). To confirm it is gone, repeat step 3 and expect `ResourceNotFoundException` — the pool's JWKS URL is cached for 24 hours and proves nothing:

   ```bash
   aws cognito-idp delete-user-pool --user-pool-id "$POOL"
   ```

## Checked against a real token

The snippet is proven by a unit test that reads it out of the guide and verifies a locally signed token in Cognito's documented claim shape through it. And on 2026-12-06 a real access token, minted from a throwaway Lite-tier pool via `InitiateAuth` by the steps above, went through the real resolver: accepted with the mapped role, refused for the wrong workspace, refused as a tampered copy. The real claims sat exactly where this post says — no `aud`, `client_id` and `cognito:groups` top-level, issuer without a trailing slash.

## Next

The same drill for [Auth0](../oidc-auth0/), [Okta](../oidc-okta/), [Clerk](../oidc-clerk/) and [Google](../oidc-google/) — or [the series opener](../bring-your-own-identity/) for the resolver and the harness. For a stack to point the token at, [run Minimal yourself](../minimal-setup-quick-start/).

*Source: the [Cognito guide](https://github.com/littlebitlabs/minimal-auth-resolver/blob/main/docs/providers/cognito.md) in [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver).*
