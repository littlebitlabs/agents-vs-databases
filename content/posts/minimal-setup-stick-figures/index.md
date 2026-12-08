---
title: "A stick-figure guide to running Minimal yourself"
description: "The minimal-setup quick start as a seven-panel comic: two license files, a bouncer that checks your IP, five commands, three containers, and one pong."
date: 2026-11-23
draft: false
tags: ["minimal", "docker", "mcp", "explainer"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "You, Minimal and Database boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [the full quick-start walkthrough](../minimal-setup-quick-start/). Seven panels, no code. The full post has the commands, versions and limits.

**The takeaway:** Your data already lives in a database. [minimal-setup](https://github.com/littlebitlabs/minimal-setup) puts Minimal in front of it — three containers, five commands, about ten minutes — and out come a REST API and an MCP server with 115 tools (116 on Minimal 0.69.2), under per-table rules, with every call recorded.

## 1. The starting point

![Panel 1: a stick figure labelled You says their data already lives in a database and they need an API around it; a database sits in the middle; an agent figure with an antenna says it needs tools, not a password.](panel-1.svg)

Nobody starts from zero. The data is already in a database; what is missing is a safe way for people and agents to reach it. That is the job Minimal does, and this comic is about getting it running.

## 2. Two files from the portal

![Panel 2: the You figure says to sign in with Google or GitHub and download two files; a box labelled License portal holds two file cards, a license file and a license secret file, next to a small key.](panel-2.svg)

The license is self-service. Sign in to the license portal with Google or GitHub, and download your two files: the license and the license secret. Keep the secret out of git.

## 3. The bouncer

![Panel 3: a figure labelled Relay with an antenna calls out a heartbeat; a guard labelled license server holds up a red 403 sign and says the address is not on the Relay access list; a clipboard hangs nearby and a note says nothing becomes ready.](panel-3.svg)

Every time the Relay starts, it phones the license server — and the license server only answers addresses on your **Relay access** list. Until yours is listed, the Relay exits with a 403 and nothing becomes ready. This is the step people skip.

## 4. Get on the list

![Panel 4: the You figure says one curl shows their public IP and they add it in the portal under Relay access; a green card reads Relay access plus your IP with a check mark; the license server guard says listed, in you go.](panel-4.svg)

One `curl` shows your public address; add it in the portal under **Relay access**. The machine that runs the Relay is the one that counts. If you got it wrong, the portal's **Refused addresses** box names the caller.

## 5. Five commands, three containers

![Panel 5: the You figure says five commands is the whole install; cards read setup.sh, fetch-binaries.sh with a SHA-256 checked note, and docker compose up; three boxes read minimal, postgres and relay; the agent asks ten minutes?](panel-5.svg)

Clone, `setup.sh` with the two files, `fetch-binaries.sh` (every download checked against a pinned SHA-256), `docker compose up`. Three containers come up: `minimal`, `postgres` and `relay`. About ten minutes, says the repo — and the passwords and keys are generated fresh, into files git ignores.

## 6. The pong

![Panel 6: the You figure curls the ping endpoint; a green card reads message pong with a check mark; a note says Minimal is up, 40 tables loaded, and only 127.0.0.1 is published; a database labelled your data stands at the right.](panel-6.svg)

The fifth command is the proof: `"message":"pong"`. Minimal is running on your machine with a 40-table schema loaded, and nothing is exposed beyond `127.0.0.1`.

## 7. The agent gets its tools

![Panel 7: the agent asks 115 tools for me; a guard labelled Minimal with a triskelion badge answers exactly what your token allows, every call goes in the book; a clipboard hangs beside, and the database wears a padlock.](panel-7.svg)

One test script mints a 7-day token and proves the MCP server: 115 tools (116 on Minimal 0.69.2) for reading and writing tables, governing them and building APIs — under exactly the permissions the token carries, with every call recorded. That is the stack every other post in this series starts from.

## What the comic leaves out

- **Versions:** [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.2.2, which pins Minimal v0.62.13-2-g2b26815 and Relay v0.2.3, tested on a Mac (Apple Silicon) and Ubuntu 24.04 (x86-64).
- **Plain HTTP:** fine behind loopback; across a network, use an SSH tunnel. Docker publishes ports through its own firewall rules, so `ufw` alone does not restrict them.
- **The trial license** is for evaluation, not production traffic, and the repo has no open-source license: use is governed by the Minimal license agreement.
- **Not tested:** MCP through an SSH tunnel, and the repo's agent-install skill end to end (no agent has followed it yet).

Ready for the real thing? [Read the full walkthrough.](../minimal-setup-quick-start/)
