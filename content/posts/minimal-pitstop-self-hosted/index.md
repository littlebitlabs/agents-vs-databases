---
title: "Self-host Minimal from one Docker Compose file"
description: "Pitstop runs Minimal with sign-in, an API gateway, TLS, a sample dataset and a sample app from one Docker Compose file, with a tour that proves it works."
date: 2026-11-23
draft: false
tags: ["pitstop", "self-hosted", "docker", "database access"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "One compose file, Minimal and a sample app joined by arrows, under the post title"
  relative: true
---

The other posts in this series connect agent frameworks to [Minimal](https://littlebitlabs.com), Littlebit Labs' governed data-access runtime. They all start the same way: run Minimal first. [Pitstop](https://github.com/littlebitlabs/minimal-pitstop) is the batteries-included way to do that. One Docker Compose file brings up Minimal with everything around it: sign-in, an API gateway, TLS (encrypted connections), a sample dataset and a sample app. One `docker compose up -d --wait`, then a tour that checks it works.

This post is a guided read of the install, written from the public repo's own README and getting-started guide. The terminal cards below are illustrations built from the commands and outputs those documents record, not screenshots of a run we made for this post.

## The takeaway: Pitstop or minimal-setup

Both repos run the same governed runtime. The difference is how much arrives ready.

| | [minimal-setup](https://github.com/littlebitlabs/minimal-setup) | Pitstop |
| --- | --- | --- |
| **Containers** | Three: Minimal, the Relay and Postgres | The whole stack: sign-in, an API gateway, TLS, Minimal, the Relay, a sample dataset and a sample app |
| **Reach** | `127.0.0.1` on the machine that runs it; a remote server is reached over an SSH tunnel | localhost, lan or domain mode, fixed at the first start |
| **First thing you see** | `"message":"pong"` from `curl` | A console URL in the logs, a sample app at `/app/`, and a tour that prints `Done.` |
| **Datasets** | One schema, loaded into an empty database | Ten sample datasets to pick from; the sample app shows yours |
| **Who it suits** | Developers who want the smallest stack and will set the pieces up themselves | Anyone who wants sign-in, TLS and data ready at the first start |

**What Pitstop adds:** not different governance, the same governance with a front door. Sign-in, a gateway, TLS, a dataset and an app arrive from the same one file as Minimal itself.

## How it fits together

![Architecture: one Docker Compose file starts the Pitstop stack: a sign-in service (Zitadel), an API gateway with TLS (Apache APISIX), Minimal, a sample dataset with a sample app at /app/, and a Relay that sends a license heartbeat to the Littlebit license server over port 443. Your browser reaches the stack through the gateway in one of three modes, localhost, lan or domain, fixed at the first start.](architecture.svg)

Everything in the dashed box comes from the one compose file. The Relay is the only piece that talks to the outside: it keeps a license heartbeat to `relay.license.littlebitlabs.com` on port 443, and that is the only license egress. The mode decides who can reach the stack: **localhost** (this machine, the default), **lan** (other devices on your network, a certificate you trust once) or **domain** (a public server, real certificates). The mode is fixed at the first start.

## Versions used

- **Pitstop compose file 0.4.0**, downloaded with the README's pinned `curl` and checked against its published SHA-256.
- The README records testing on **Docker Desktop** (a Mac with an Apple chip) and **Docker Engine on Debian 13**. Podman, rootless Docker and a remote Docker host are untested.
- You need Docker Engine 26+ with Compose 2.17+, on Linux or macOS.

## Before you start

Two things, and the order matters.

**1. A license, self-service.** Sign in to the [license portal](https://license.littlebitlabs.com) with Google or GitHub. The [free license](https://littlebitlabs.com/pricing) needs no card: 50,000 requests a month, commercial use included, on your own hardware. On the License page, download the key file `minimal-license-<slug>.json` and copy the `LICENSE_SECRET`: it is shown exactly once (Replace secret gives you a new one if you lose it). Your slug is on the Account page. Read the [Terms of Service](https://littlebitlabs.com/company/terms), the [Privacy Policy](https://littlebitlabs.com/company/privacy) and the [Consent Notice](https://littlebitlabs.com/company/consent-notice) first.

**2. Allow your address, first.** The Relay phones the license server every time it starts, and the license server answers only addresses on your **Relay access** list in the portal. Until yours is listed, the stack never becomes ready. Run this on the machine that will run the stack (your server, not your laptop, if they differ); it prints the address the internet sees, not the `192.168.x.x` one:

```bash
curl -4 -s https://checkip.amazonaws.com
```

Add that address under Relay access before anything else.

## Pick a dataset before the first start

Pitstop loads one sample dataset into your own database, and the sample app at `/app/` shows it. There are ten, picked by one line in the config.

![Ten dataset cards: acme, the default, with people, leave and pay; crm; helpdesk; events; inventory; expenses; observability; education; clinic, where every person is fabricated; and starter with two small tables. A warning strip says the dataset is chosen before the first start, there is no switcher, and changing it later means docker compose down -v, which wipes the install.](datasets.svg)

Choose before the first start. There is no switcher: changing the dataset later means `docker compose down -v`, which wipes the whole install. The default, `acme`, is 120 people in 12 departments with leave, attendance, pay and an audit trail. In the `clinic` dataset every person is fabricated.

## The install, step by step

**1. Get the compose file (pinned).** The checksum is published in the repo beside the file:

```bash
mkdir pitstop && cd pitstop && mkdir licence

V=0.4.0
R=https://artifacts.littlebitlabs.com/api/packages/littlebitlabs/generic/compose/$V
curl -fsSL --proto '=https' --proto-redir '=https' -o docker-compose.yml $R/docker-compose-v$V.yml
echo "a982835c31b5a89d71131a8722a67144b452d02db4d154217a78aeba408b778d  docker-compose.yml" | shasum -a 256 -c      # Linux: sha256sum -c
```

**2. Add your license and a short config.**

```bash
cp /path/to/minimal-license-<slug>.json licence/licence.json && chmod 644 licence/licence.json
```

```yaml
# pitstop.yaml
apiVersion: pitstop/v1
# template: crm        # optional: a dataset id from the list above; without it you get acme
licence:
  relay:
    slug: YOUR-SLUG
```

**3. Start it.** The secret goes in silently, so it never lands in your shell history:

```bash
read -rs LICENSE_SECRET && export LICENSE_SECRET   # paste it, press Enter
docker compose up -d --wait
unset LICENSE_SECRET
```

The first start stores the secret inside the stack; a restart needs nothing.

**4. Sign in and check.**

```bash
docker compose logs provision | tail -20   # your URLs and the console login name
docker compose run --rm admin-password     # the initial admin password, printed once
docker compose run --rm tour               # "Done." means it works
```

Open the console URL from that output and sign in with the login name it shows (something like `admin@pitstop.auth.localhost`, not your email). You are forced to change the password, so the printed one dies there. Then open the sample app at `/app/` on the API URL: that is your dataset, served under the same roles.

The tour is the real check: an editor identity reads the dataset's staff table (HTTP 200), a viewer is refused (HTTP 403), the MCP door is checked, and it ends with `Done.`

{{< carousel label="The install, card by card (illustrations built from the repo's documented commands and outputs)" >}}
{{< slide src="slide-1-download.svg" title="1. Download, then verify" alt="Terminal card: the pinned curl downloads the 0.4.0 compose file and shasum reports docker-compose.yml: OK" >}}
The `curl` is pinned to version 0.4.0 and HTTPS only, and `shasum -a 256 -c` checks the file against the checksum published in the repo. `OK` or you stop.
{{< /slide >}}
{{< slide src="slide-2-config.svg" title="2. Config, secret typed silently" alt="Terminal card: pitstop.yaml holds the slug and optional template line; read -rs takes the license secret without echoing it" >}}
`pitstop.yaml` is a few lines: your slug, and optionally a `template:` line to pick a dataset. `read -rs` takes the secret without echoing it, so it stays off the screen and out of your shell history.
{{< /slide >}}
{{< slide src="slide-3-start.svg" title="3. One command up" alt="Terminal card: docker compose up -d --wait starts the stack and returns when every service is healthy, then the secret is unset" >}}
`docker compose up -d --wait` returns when the services are healthy. Then `unset LICENSE_SECRET`: the first start stored it inside the stack, and a restart needs nothing.
{{< /slide >}}
{{< slide src="slide-4-tour.svg" title="4. Password once, tour says Done." alt="Terminal card: the provision logs show the console URL and login name, admin-password prints the initial password once, and the tour ends with Done." >}}
The provision logs show your URLs and the console login name. `admin-password` prints the initial password exactly once, and you are forced to change it at the first sign-in. The tour checks an editor read, a viewer refusal and the MCP door, then prints `Done.`
{{< /slide >}}
{{< slide src="slide-5-403.svg" title="5. The failure you will meet" alt="Terminal card: the relay logs show license server returned unexpected status 403 because the machine's address is not on the Relay access allowlist" >}}
If the stack never becomes ready, read the relay logs. A `403` means your address is not on the Relay access list; the portal's Refused addresses box names the exact address to add.
{{< /slide >}}
{{< /carousel >}}

## Prefer a form? The wizard

`docker compose up wizard` starts a guided installer: it asks the same questions (mode, license, slug, dataset, ports), writes the files, starts the stack and ends on the real addresses. One caveat worth knowing before you start it: the wizard holds the Docker socket, which is root on the machine, so keep its one-time address private. It closes itself when you press Finish, 15 minutes after it is done, or an hour after nobody used it.

## Let your AI agent set it up

The repo ships the install as an agent skill in the instruction-file format of 13 coding agents (Claude Code, Cursor, Codex, GitHub Copilot, Windsurf, Cline, RooCode, Aider, OpenCode, Hermes, JetBrains Junie, Antigravity and Kiro): copy your agent's file from [`agent-skills/`](https://github.com/littlebitlabs/minimal-pitstop/tree/main/agent-skills) into your project and say "Set up Pitstop". Two rules keep the secrets out of the transcript: the agent reads `LICENSE_SECRET` from a file only you can read (permissions 0600) and never sees the value, and it must not print the initial admin password, because everything an agent prints stays in its transcript. The guide shows how to write the password to a file only you can read instead. Adding your address under Relay access stays your job; the agent cannot do it.

## If it never becomes ready

The relay logs `license server returned unexpected status 403` and keeps retrying (`docker compose logs relay`): its address is not on the allowlist. The portal's **Refused addresses** box shows the address the relay called from, so you always know exactly what to add. A laptop on a new network has a new address: add it again. Everything else is in the guide's troubleshooting table.

## What we did not test, and the limits

- **This post is written from the repo's documents**, not from a fresh run of our own: the [README](https://github.com/littlebitlabs/minimal-pitstop) and the getting-started guide. The carousel cards are illustrations built from the commands and outputs those documents record.
- **Tested runtimes are the README's**: Docker Desktop on a Mac with an Apple chip, and Docker Engine on Debian 13. Podman, rootless Docker and a remote Docker host are untested.
- **Fixed at the first start:** slug, mode, name, admin email, ports and dataset. Changing one later means `docker compose down -v`, which deletes all data.
- **Not supported:** a load balancer, CDN or proxy in front; IPv6-only; renaming after the first start; outbound mail.
- **No source in the repo.** It holds the compose file and the guides, mirrored byte for byte from the Littlebit Labs artifacts registry. The programs come in the images, pulled when you start.
- **No open-source license.** Use of Pitstop, Minimal and the license relay is governed by the Minimal license agreement with Littlebit Labs and the linked terms.

## Next

The smaller stack, three containers and five commands, has its own walkthrough: [minimal-setup quick start](../minimal-setup-quick-start/). The agent posts in this series all run on that stack: [LangGraph](../langgraph-governed-database-access/), [Dify](../dify-governed-database-access/), [Google ADK](../adk-governed-database-access/), [CrewAI](../crewai-governed-database-access/) and [Langflow](../langflow-governed-database-access/). Prefer pictures? There is a [stick-figure version of this post](../pitstop-stick-figures/).
