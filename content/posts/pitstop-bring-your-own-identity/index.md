---
title: "Bring your own sign-in to Pitstop"
description: "Where Pitstop's console takes an OpenID Connect, Microsoft or SAML provider, and why a new person sees no data until you give them a role."
date: 2026-12-08
draft: false
tags: ["pitstop", "self-hosted", "sign-in", "oidc"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Your provider, Pitstop and Minimal joined by arrows, under the post title"
  relative: true
---

You can let people sign in to your [Pitstop](https://github.com/littlebitlabs/minimal-pitstop) install with the account they already have. Nothing in Minimal changes: Pitstop's identity service takes the sign-in from your provider and issues its own token.

It follows Pitstop's [identity provider how-to](https://github.com/littlebitlabs/minimal-pitstop/blob/main/dev-guides/howto-byo-idp.md) and uses its screenshots.

## Read this first: what has been tried

- **Google** sign-in has completed on a LAN install with a real account (29 October 2026, an earlier release).
- The **Generic OIDC, Microsoft and SAML** forms below are the console's own on release 0.5.3, but **none has been completed against a real company tenant**.
- **GitHub** has not been tried.

## Before and after

In the second picture, ① the sign-in goes to your provider, ② your provider sends the person back, and ③ Pitstop issues its own token. Both pictures follow Pitstop's own [architecture drawings](https://github.com/littlebitlabs/minimal-pitstop/blob/main/guides/architecture.md).

[![Before: Zitadel, Pitstop's identity service, keeps the users and passwords and issues the token that the gateway and resolver check. No outside provider is connected.](before.svg)](before.svg)

[![After: Zitadel's sign-in page offers your provider. The sign-in goes there (1), your provider sends the person back (2) and Zitadel issues its own token (3). The gateway, resolver and Minimal do not change. A new person has no role until you grant one.](after.svg)](after.svg)

## What you need

- A [LAN](https://github.com/littlebitlabs/minimal-pitstop/blob/main/guides/install-lan.md) or [Hosted](https://github.com/littlebitlabs/minimal-pitstop/blob/main/guides/install-hosted.md) install, so the callback address is `https`.
- The admin account of your install.
- An application registered at your provider, with its client ID and secret (for SAML, its metadata).

## 1. Pick the provider

Open `https://auth.<your-name>/ui/console`, go to **Settings → Identity Providers** and choose a template under **Add provider**.

![The identity providers page with Google, Microsoft, GitHub and GitLab templates](byo-idp-01-providers.png)

## 2. Give your provider the callback address

Register this **Login V2 Callback URL** at your provider. The address in the screenshot carries a test port; on ports 80 and 443 there is none.

```text
https://auth.<your-name>/idps/callback
```

![The callback addresses shown on the OIDC form](byo-idp-02-callback.png)

## 3. Enter your provider's details

For **Generic OIDC** (the form for Okta and most others), give a name, the issuer address, the client ID and the client secret, then press **Create**. Type the real secret into this form only, never into a file or a chat.

![The OIDC form filled with placeholder values](byo-idp-03-oidc.png)

For **Microsoft** (Entra ID):

![The Microsoft provider form](byo-idp-04-microsoft.png)

For **SAML**, paste the metadata or give its address:

![The SAML provider form](byo-idp-05-saml.png)

After **Create**, make the provider available to your organisation from the list.

## 4. Give new people a role

A person who signs in through your provider has **no role** and sees no data until you grant one: **Projects → pitstop-platform → Role Assignments → New**.

![The role assignments page](byo-idp-06-roles.png)

`viewer`, `editor` and `admin` decide what a person may do ([who sees what](https://github.com/littlebitlabs/minimal-pitstop/blob/main/dev-guides/reference-roles-and-access.md)). `schema` lets a person change database tables, so grant it rarely.

A script or an agent does not need your provider. Use a [workspace token](https://github.com/littlebitlabs/minimal-pitstop/blob/main/dev-guides/howto-workspace-tokens.md), or a service account in the console with a project role.

## Check your own setup

- The sign-in page offers your provider.
- Someone signs in through it and appears under **Users**.
- Before the grant they see no data. After it they see what the role allows.

## Next

- [Make Pitstop yours: serve your own database](../pitstop-make-it-yours/)
- Running Minimal without Pitstop? See [bring your own identity provider](../bring-your-own-identity/).
