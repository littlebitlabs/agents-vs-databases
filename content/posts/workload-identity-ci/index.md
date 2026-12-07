---
title: "CI without secrets: GitHub, GitLab and Kubernetes OIDC"
description: "CI jobs and pods prove who they are with the OIDC token their platform mints — no stored secret. GitHub Actions, GitLab CI and Kubernetes setups for Minimal."
date: 2026-12-06
draft: false
tags: ["minimal", "oidc", "ci", "github actions", "kubernetes", "security"]
series: ["Bring Your Own Identity"]
author: "Littlebit Labs"
---

Every secret you store in CI is a secret you will one day rotate at speed, for a reason you will not enjoy. The alternative has been sitting in your platform all along: CI jobs and in-cluster services can prove who they are with the short-lived OIDC token their platform mints — no stored secret to leak or rotate. [Minimal](https://littlebitlabs.com)'s resolver treats GitHub Actions, GitLab CI and Kubernetes like any other identity provider: the claim that scopes the token (the repository, project or service account) maps to a role, and a token from anywhere else maps to nothing and refuses with `403 no_role_in_workspace`.

![Flow: a CI job or pod mints an OIDC token from its platform's token service with no stored secret; the platform answers with a short-lived JWT scoped to the repository, project or service account; the job sends requests with the bearer JWT to the gateway; the gateway posts to the resolver; the resolver checks the token against the platform's public JWKS; the engine receives the request with an X-User-ID naming the repository, ref or service account that acted.](workload-flow.svg)

## The takeaway

| | A stored CI secret | Workload identity |
| --- | --- | --- |
| **What leaks if the job log leaks** | The secret, valid until rotated | A token that died minutes ago |
| **Rotation** | A calendar entry nobody owns | The platform's problem, continuous |
| **Who acted, in the audit trail** | "the CI user" | The exact repo, ref or service account |
| **A fork's pull request** | Same secret, same powers | Different claim, maps to nothing, refused |
| **Setup** | Create, store, distribute, rotate | A `role_map` line per repo / project / SA |

## GitHub Actions

A workflow asks GitHub for an OIDC token and sends it as the bearer. The token names the repository and ref it was minted for; the `role_map` turns exactly your repository into a role — any other repository maps to nothing.

In the workflow:

```yaml
permissions:
  id-token: write
steps:
  - name: call minimal
    run: |
      TOKEN=$(curl -sS -H "Authorization: Bearer $ACTIONS_ID_TOKEN_REQUEST_TOKEN" \
        "$ACTIONS_ID_TOKEN_REQUEST_URL&audience=minimal-api" | jq -r .value)
      curl -H "Authorization: Bearer $TOKEN" https://api.acme.example/…
```

And the resolver side:

```json
{
  "oidc": [
    {
      "name": "github-actions",
      "issuer": "https://token.actions.githubusercontent.com",
      "audience": "minimal-api",
      "roles_claim": "repository",
      "role_map": {
        "octo-org/api": "editor"
      },
      "workspaces": ["acme"]
    }
  ]
}
```

Signing keys come from GitHub's public discovery document; no `jwks_url`. `X-User-ID` is the token's `sub` — for example `repo:octo-org@123456/api@7890123:ref:refs/heads/main` — so the engine's records say which repository and ref acted. Those `@123456` numeric ids were the first thing a real token taught us: GitHub embeds the owner's and repository's ids in `sub`, which no amount of reading the docs had us expecting.

**Pin a branch, not just a repository** — map the `sub` claim instead; it carries repository and ref in one string. Copy the value out of a real token rather than building it from names: the embedded numeric ids pin the exact repository through renames:

```jsonc
"roles_claim": "sub",
"role_map": { "repo:octo-org@123456/api@7890123:ref:refs/heads/main": "editor" }
```

Watch out:

- Request the token **with `audience=minimal-api`**: the default audience is the repository owner's URL and will not match.
- A fork's pull-request run gets `repository` = the fork — it maps to nothing, which is exactly right.

**The log-masking story.** The 2026-12-06 real-token check ran in a one-run throwaway public repo, and hit a pleasing wall: GitHub masks the minted token in job logs — print it and you get `***`. Good security, inconvenient science. The run handed the token over as a short-lived artifact instead (`actions/upload-artifact`, `retention-days: 1`), downloaded within the token's five-minute lifetime, checked, and deleted. The check passed: accepted with the mapped role, wrong workspace refused, tampered copy refused.

## GitLab CI

A job declares an `id_tokens` block and sends the minted token as the bearer. The token names the project and ref; the `role_map` turns exactly your project into a role.

In `.gitlab-ci.yml`:

```yaml
deploy:
  id_tokens:
    MINIMAL_TOKEN:
      aud: minimal-api
  script:
    - curl -H "Authorization: Bearer $MINIMAL_TOKEN" https://api.acme.example/…
```

And the resolver side:

```json
{
  "oidc": [
    {
      "name": "gitlab-ci",
      "issuer": "https://gitlab.com",
      "audience": "minimal-api",
      "roles_claim": "project_path",
      "role_map": {
        "acme-group/api": "editor"
      },
      "workspaces": ["acme"]
    }
  ]
}
```

Self-managed GitLab: the issuer is your instance's URL. `X-User-ID` is the token's `sub` (`project_path:acme-group/api:ref_type:branch:ref:main`): project and ref in the engine's records. To pin a branch, map `sub`:

```jsonc
"roles_claim": "sub",
"role_map": { "project_path:acme-group/api:ref_type:branch:ref:main": "editor" }
```

**How far the real-token check got (2026-12-06).** Create the project:

![GitLab's create blank project form](01-new-project.png)

Commit the `id_tokens` job from above as `.gitlab-ci.yml`, writing the token to `token.txt` with `artifacts: { paths: [token.txt], expire_in: 30 min }`:

![Committing the .gitlab-ci.yml with the id_tokens job](02-ci-yml.png)

Run it (Build → Pipelines) — and meet the wall. A fresh free gitlab.com account cannot run shared-runner pipelines **at all** until identity verification (phone + SMS, or a credit card). Every pipeline fails instantly with "we need to verify your account", and it looks exactly like a config error. It is not:

![The identity-verification wall that fails every pipeline on a fresh free account](03-account-verification-required.png)

So the honest label: the GitLab snippet is proven against a locally signed token in GitLab's documented claim shape, and gitlab.com's real discovery document and JWKS answer as configured — but a real pipeline-minted token still needs a verified account. The guide stops at the wall rather than pretending it is not there. Once a pipeline runs: the job page → Browse artifacts → `token.txt`, checked within the token's lifetime.

## Kubernetes

A pod proves which service account it runs as with a projected service account token — minted by the cluster, short-lived, audience-bound. The `role_map` turns exactly that service account into a role. This one is proven end to end against a real cluster: an automated run mints a token in a throwaway k3s and verifies it through this very config.

In the cluster:

```yaml
# the pod mounts a token minted for your API's audience
volumes:
  - name: minimal-token
    projected:
      sources:
        - serviceAccountToken:
            audience: minimal-api
            expirationSeconds: 600
            path: token
```

(For a quick test: `kubectl -n ci create token deployer --audience=minimal-api`.)

And the resolver side:

```json
{
  "oidc": [
    {
      "name": "kubernetes",
      "issuer": "https://kubernetes.default.svc.cluster.local",
      "jwks_url": "https://kubernetes.default.svc.cluster.local/openid/v1/jwks",
      "audience": "minimal-api",
      "roles_claim": "sub",
      "role_map": {
        "system:serviceaccount:ci:deployer": "editor"
      },
      "workspaces": ["acme"]
    }
  ]
}
```

`sub` is `system:serviceaccount:<namespace>:<serviceaccount>` — the scoping claim. Any other service account, `default` included, maps to nothing and refuses. `issuer` must equal the cluster's `--service-account-issuer` exactly: read it from a token's `iss` (`kubectl create token … | cut -d. -f2 | base64 -d`).

Watch out:

- **Where are the keys?** A resolver *inside* the cluster can often read `/openid/v1/jwks` as above (RBAC permitting: bind `system:service-account-issuer-discovery`). A resolver *outside* must be given the keys another way: point `jwks_url` at a copy you serve, and re-serve it on key rotation.
- Default tokens mounted without a `projected` volume carry the Kubernetes API server's audience, not yours: set `audience: minimal-api`.

## The scoreboard

| Platform | Checked against a real token? |
| --- | --- |
| Kubernetes | **Yes** — a real throwaway k3s cluster mints the token, end to end |
| GitHub Actions | **Yes** — a real workflow token from a one-run throwaway repo (2026-12-06) |
| GitLab CI | **Not yet** — the identity-verification wall; claim shape from GitLab's docs, real discovery and JWKS checked |

## Next

The human half of the series: [the opener](../bring-your-own-identity/) on how the resolver and the real-token harness work, then [Auth0](../oidc-auth0/), [Okta](../oidc-okta/), [Clerk](../oidc-clerk/), [Google](../oidc-google/) and [Cognito](../oidc-cognito/). To give your CI something to call, [run Minimal yourself](../minimal-setup-quick-start/).

*Source: the [workload identity guides](https://github.com/littlebitlabs/minimal-auth-resolver/tree/main/docs/workload) in [minimal-auth-resolver](https://github.com/littlebitlabs/minimal-auth-resolver).*
