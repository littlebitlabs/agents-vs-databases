---
title: "A stick-figure guide to self-hosting Minimal"
description: "The Pitstop install as a six-panel comic: one compose file, an IP bouncer, a secret typed silently, ten datasets, and a tour that prints Done."
date: 2026-11-23
draft: false
tags: ["pitstop", "self-hosted", "docker", "explainer"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "One compose file, Minimal and Sign-in, TLS, data, app boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [the full Pitstop walkthrough](../minimal-pitstop-self-hosted/). Six panels, no code. The full post has the commands, versions and caveats.

**The takeaway:** one Docker Compose file brings up Minimal with sign-in, an API gateway, TLS, a sample dataset and a sample app, and a tour that proves it works. The decisions that matter, your IP on the allowlist and which dataset, come before the first start.

## 1. One file, the whole pit crew

![Panel 1: a stick figure labelled You holds a docker-compose.yml sheet and says one file, everyone in; figures labelled Sign-in, Gateway with a lock, and Minimal with a guard hat stand in a row beside a database and a green /app/ card.](panel-1.svg)

Pitstop is Minimal with batteries included. One compose file starts the whole crew: a sign-in service, an API gateway with TLS (encrypted connections), Minimal itself, a sample dataset and a sample app at `/app/`.

## 2. The bouncer at the license server

![Panel 2: a stick figure labelled Relay greets the license server; a figure with sunglasses labelled License server holds up a 403 stop sign and says the address is not on the list; cards show the Relay access list and the Refused addresses box.](panel-2.svg)

The stack phones the license server through its Relay, and the license server answers only addresses on your Relay access list. Until your machine's public IP is listed, the Relay gets a 403 and nothing becomes ready. The portal's Refused addresses box names the exact address that knocked, so you always know what to add. Do this first.

## 3. The secret goes in silently

![Panel 3: a stick figure labelled You pastes the license secret into a read -rs prompt that shows only dots; a relaxed figure labelled Shell history says it has nothing to remember, next to a green check and the words out of history.](panel-3.svg)

The license secret is shown once in the portal and typed in with `read -rs`: nothing echoes on screen and nothing lands in your shell history. The first start stores it inside the stack, and a restart needs nothing.

## 4. Pick your dataset before the first start

![Panel 4: a stick figure labelled You picks the crm card from a shelf of ten dataset cards; the Minimal guard says choose now, fixed at first start; a red card reads no switcher and a note says changing later means down -v, a wipe.](panel-4.svg)

Ten sample datasets, one line in the config, one loaded at the first start (the default is `acme`, an HR dataset with 120 people). There is no switcher: changing the dataset later means `docker compose down -v`, which wipes the whole install.

## 5. The tour says Done.

![Panel 5: a stick figure labelled You asks does it work; a figure labelled tour holds a clipboard and says Done; cards read editor reads 200, viewer 403, MCP door checked, beside a database and a green check.](panel-5.svg)

`docker compose run --rm tour` is the proof: an editor identity reads the staff table (200), a viewer is refused (403), and the MCP door is checked. It ends with `Done.` — that one word means your install works.

## 6. An agent can install it, blindfolded

![Panel 6: an agent stick figure with a hard hat says it reads the file's path, never the secret, beside a secret-file-0600 card and a padlock; You says never print the admin password; the Minimal guard stands by a card reading IP list: you add it.](panel-6.svg)

The repo ships the install as a skill for 13 coding agents. The agent reads the secret from a file only you can read, never the value, and it must not print the initial admin password, because everything an agent prints stays in its transcript. Putting your IP on the allowlist stays your job.

## What the comic leaves out

- **Versions:** Pitstop compose file 0.4.0, downloaded with a pinned `curl` and checked against its published SHA-256. The repo's README records testing on Docker Desktop (a Mac with an Apple chip) and Docker Engine on Debian 13; Podman, rootless Docker and a remote Docker host are untested.
- **The modes:** localhost (the default), lan and domain decide who can reach the stack, and the mode is fixed at the first start.
- **The [free license](https://littlebitlabs.com/pricing)** is self-service and needs no card: 50,000 requests a month, commercial use included, on your own hardware. Use is governed by the Minimal license agreement with Littlebit Labs; the repo has no open-source license and no source.
- **The repo:** [minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop) has the compose file and the install guides.

Ready for the real thing? [Read the full walkthrough.](../minimal-pitstop-self-hosted/)
