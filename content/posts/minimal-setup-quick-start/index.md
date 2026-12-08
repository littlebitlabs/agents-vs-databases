---
title: "Run Minimal yourself: three containers, five commands"
description: "Run Minimal with the public minimal-setup repo: three containers, five commands, about ten minutes — then hand an AI agent 115 governed tools (116 on Minimal 0.69.2) over your data."
date: 2026-11-23
draft: false
tags: ["minimal", "docker", "mcp", "setup"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "A terminal box labelled You, a Minimal box and a Database box joined by arrows, under the post title"
  relative: true
---

Every other post in this series starts the same way: "run Minimal first". This post is that step, written up properly. No agent framework this time — the subject is [Minimal](https://littlebitlabs.com) itself, and the public repo that runs it: [minimal-setup](https://github.com/littlebitlabs/minimal-setup). Three containers, five commands, about ten minutes.

The repo's own claim is worth repeating: every command in it was run before it was written down, and the few that were not are marked **(not tested)**. This post keeps those marks.

## The takeaway: with and without Minimal

Your data already lives in a database. The question is what stands between it and the people and agents who want to use it.

| | Without Minimal | With Minimal |
| --- | --- | --- |
| **REST endpoints over your tables** | You write and maintain them | You point Minimal at your tables and get them |
| **Auth** | You build it | A token on every MCP call. The REST port trusts identity headers: keep it private, or add [a gateway](../auth-stack-gateway/) |
| **Permissions** | Hand-rolled, per endpoint | Per table and per verb, enforced by the runtime |
| **An audit trail** | One more thing to build | Every call recorded |
| **AI agents** | A custom integration each | One MCP server, 115 tools (116 on Minimal 0.69.2), the same rules |
| **Getting there** | Your own build and deploy | Three containers, five commands, about ten minutes |

**What Minimal adds:** it does not replace your database. It turns it into a governed API platform: REST and MCP (Model Context Protocol) over the same tables, under the same per-table rules, with every call recorded.

## How it fits together

![Architecture: You, Studio or curl reach Minimal's REST API on 127.0.0.1 port 3045 and AI agents reach its MCP server on port 3046; inside a dashed box marked your machine, the minimal container talks to postgres on port 5432 and relay on port 3099; relay makes the one outbound call, to relay.license.littlebitlabs.com on port 443; only loopback ports are published.](architecture.svg)

Three containers, from the repo's own diagram:

- **`minimal`** answers the REST API (`127.0.0.1:3045`) and the MCP server (`127.0.0.1:3046`). It is the only container with published ports, both on loopback.
- **`postgres`** (18, with pgvector and pg_cron) holds the definition store. The first start loads a 40-table schema into the empty database — and only into an empty one.
- **`relay`** opens your sealed license and keeps one connection to the license server. Nothing else leaves your machine.

## The license, before anything else

The license is self-service: sign in to the [license portal](https://license.littlebitlabs.com) with Google or GitHub and download your two files from **Downloads** — the license file `minimal-license-<slug>.json` and the secret file `minimal-license-secret-<slug>.json`. The `<slug>` in the names is yours.

One step is easy to skip and stops everything: the Relay phones the Littlebit license server every time it starts, and the license server answers only addresses on your **Relay access** list in the portal. Until yours is listed, the Relay exits with `license server returned unexpected status 403` and nothing becomes ready.

![Flow: relay on your machine sends a heartbeat over port 443 to the license portal; if the caller's address is on the Relay access list the license opens and the stack becomes ready; if not, a 403 comes back, relay exits, and the portal's Refused addresses box names the address to add.](license-loop.svg)

So, first:

```bash
curl -4 -s https://checkip.amazonaws.com
```

Add that address in the portal under **Relay access**. The machine that runs the Relay is the one that counts — for a remote server, the server's address, not your laptop's. A home connection whose address changes needs this again when it does. The only outbound access the license needs is `relay.license.littlebitlabs.com` on port 443, and if you get it wrong, the portal's **Refused addresses** box names the address a refused Relay called from.

## Versions used

- **minimal-setup** 0.2.2, the current release in the repo's [CHANGELOG](https://github.com/littlebitlabs/minimal-setup/blob/main/CHANGELOG.md). It pins **Minimal v0.62.13-2-g2b26815** and **Relay v0.2.3**, tested on a Mac (Apple Silicon) and on Ubuntu 24.04 (x86-64).
- This is the exact stack every walkthrough in this series ran against.

## The five commands

You need Docker with Compose v2, `python3` and `openssl`, and the two license files from above. Then:

```bash
git clone https://github.com/littlebitlabs/minimal-setup.git
cd minimal-setup/compose

./setup.sh <slug> /path/to/minimal-license-<slug>.json \
  /path/to/minimal-license-secret-<slug>.json
./fetch-binaries.sh      # Minimal, Relay, schema: each checked against a pinned SHA-256
docker compose up -d --build

curl http://127.0.0.1:3045/minimal/proof/v1/ping      # expect: "message":"pong"
```

That pong is Minimal, running on your machine with a 40-table schema loaded and nothing exposed beyond `127.0.0.1`. Two details worth knowing:

- `setup.sh` generated every password and key fresh, into files git ignores.
- `fetch-binaries.sh` refuses any download that does not match the SHA-256 pinned in `compose/binary-pins.txt`.

To sign in with Minimal Studio — Littlebit's web UI for Minimal, released separately — the server key is:

```bash
grep -m1 server_key config/minimal.yml
```

{{< carousel label="The quick start, step by step (illustrations built from the repo's documented commands and outputs)" >}}
{{< slide src="slide-1-setup.svg" title="1. Setup" alt="Terminal card: clone, setup.sh with the two license files, and fetch-binaries.sh verifying Minimal, Relay and the schema against pinned SHA-256 checksums" >}}
`setup.sh` takes your slug and the two license files, and generates every password and key fresh. `fetch-binaries.sh` downloads Minimal, Relay and the schema, each checked against a pinned SHA-256.
{{< /slide >}}
{{< slide src="slide-2-up.svg" title="2. Up" alt="Terminal card: docker compose up starts postgres, relay and minimal; only two loopback ports are published" >}}
One `docker compose up -d --build` starts the three containers. Only `minimal` publishes ports: `127.0.0.1:3045` for REST, `127.0.0.1:3046` for MCP.
{{< /slide >}}
{{< slide src="slide-3-pong.svg" title="3. Pong" alt="Terminal card: curl to the ping endpoint answers message pong; a grep shows where the Studio server key lives" >}}
The fifth command is the proof: `"message":"pong"` from `127.0.0.1:3045`, with a 40-table schema loaded. The server key for Studio is one `grep` away.
{{< /slide >}}
{{< slide src="slide-4-mcp.svg" title="4. The agent's keys" alt="Terminal card: mcp-proto.py provisions a sample org and database, mints a 7-day token and proves every tool family of the 115 tools" >}}
`mcp-proto.py` provisions a sample org and database, mints a 7-day token into a git-ignored file, and proves every tool family against the running stack: 115 tools (116 on Minimal 0.69.2).
{{< /slide >}}
{{< slide src="slide-5-403.svg" title="5. The 403" alt="Terminal card: the relay fails with license server returned unexpected status 403; the fix is to look up your public address and add it under Relay access in the portal" >}}
The one failure you are most likely to meet. If your address is not on the **Relay access** list, the Relay exits with this 403 and nothing becomes ready. The portal's **Refused addresses** box names the caller.
{{< /slide >}}
{{< /carousel >}}

## Give an AI agent the keys

Minimal's MCP server offers an agent **115 tools** (116 on Minimal 0.69.2) — read and write tables, govern them, build APIs — under exactly the permissions its token carries, with every call recorded. The token does not exist until you create one. From the repo root:

```bash
cd ..
python3 compose/tests/mcp-proto.py
```

It provisions a sample org and database, mints a 7-day token into `compose/.mcp-proto-state.json` (git-ignored, so a fresh clone does not have it), and proves every tool family against the running stack. This is the token and endpoint every agent post in this series starts from.

The installing can be delegated too: the repo ships [minimal-setup-SKILL.md](https://github.com/littlebitlabs/minimal-setup/blob/main/minimal-setup-SKILL.md), a skill file an AI agent can follow to do the whole quick start for you — it is told never to print your license secret, server key or MCP token, and to stop and ask before anything destructive. The same skill comes pre-written in the instruction-file format of 13 coding agents, in [agent-skills/](https://github.com/littlebitlabs/minimal-setup/tree/main/agent-skills). The repo marks this honestly: **(not tested: no agent has followed it end to end yet)**.

## Seven ways to run the same stack

The quick start above is case 2 of seven tested setups in the repo's [Choose your setup](https://github.com/littlebitlabs/minimal-setup#choose-your-setup) table: a Mac with no Docker, Docker Compose on a Mac, a remote server with or without Docker, reached by an SSH tunnel or by its public IP with a one-address allow-list, and MCP on top of the Docker setups. Each case names the guide and section to read; the server guides were tested on Ubuntu 24.04 at DigitalOcean.

If you would rather not clone, each release is also a checksummed tarball on the Littlebit artifacts registry: download `minimal-setup-v<V>.tar.gz` and `SHA256SUMS`, check the sums, unpack, and continue from `./setup.sh`. The newest version is listed on the [package page](https://artifacts.littlebitlabs.com/littlebitlabs/-/packages/generic/minimal-setup/latest).

## What we did not test, and limits

Straight from the repo's Known limitations, all kept:

- **Everything speaks plain HTTP.** Behind loopback on one machine that is fine; across a network, use the SSH tunnel. Before opening a port to the world, read the compose guide's section 4c: Docker publishes ports through its own firewall rules, so `ufw` alone does not restrict them.
- **A trial license from the portal is for evaluation**, not for serving production traffic.
- **Tested with Minimal v0.62.13-2-g2b26815 and Relay v0.2.3**, on a Mac (Apple Silicon) and on Ubuntu 24.04 (x86-64). Other versions and platforms may differ.
- **MCP through an SSH tunnel, and the agent setup skill end to end, are (not tested).**
- The carousel cards above are illustrations built from the repo's documented commands and outputs, not screenshots of a recorded run.
- **There is no open-source license in the repository.** Use of Minimal, the license relay and the files there is governed by your Minimal license agreement with Littlebit Labs, its [Terms of Service](https://littlebitlabs.com/company/terms) and [Privacy Policy](https://littlebitlabs.com/company/privacy).

## Next

With the stack running, pick an agent framework: [LangGraph](../langgraph-governed-database-access/) is the first post that uses it, then [Dify](../dify-governed-database-access/), [Google ADK](../adk-governed-database-access/), [prompt injection with ADK](../adk-injection-gauntlet/), [a multi-agent revenue war room](../adk-revenue-war-room/), [Ticketstorm on Dify](../dify-ticketstorm/), [Forkful insights on Dify](../dify-forkful-insights/), [CrewAI](../crewai-governed-database-access/) and [Langflow](../langflow-governed-database-access/). There is also [a stick-figure version of this post](../minimal-setup-stick-figures/).
