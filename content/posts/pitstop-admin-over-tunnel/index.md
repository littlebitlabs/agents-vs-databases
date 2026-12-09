---
title: "Administer Pitstop through a private port"
description: "Connect Minimal Studio straight to Core through a port only the server can reach. This connection asks for no password, so read the warning first."
date: 2026-12-08
draft: false
tags: ["pitstop", "self-hosted", "operations", "security"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Studio, a tunnel and Minimal joined by arrows, under the post title"
  relative: true
---

This is for the person who runs the server. You connect Minimal Studio on your own machine straight to Core, the Minimal engine, without going through the public sign-in. The public address keeps working as before.

It follows Pitstop's [tunnel how-to](https://github.com/littlebitlabs/minimal-pitstop/blob/main/dev-guides/howto-admin-over-tunnel.md) and uses its screenshots. **It was tried on one machine only:** the SSH step between two machines has not been run.

## Read this first: no password is asked

- **Core believes whoever reaches its port.** A request that says it is `admin` is accepted, with or without the server key.
- Keep the port on `127.0.0.1`, use a server that only you can log in to, and close the port when you finish.
- Before you add a database of your own, [switch off the demo administrator](../pitstop-make-it-yours/#1-protect-your-data-first).

## 1. Open Core to the server only

On the server, in the install folder, save this as `docker-compose.override.yml`. If you already have that file, add the two lines to it.

```yaml
services:
  minimal:
    ports: ["127.0.0.1:13145:3045"]
```

```bash
docker compose up -d
```

```bash
docker compose port minimal 3045
```

It must answer `127.0.0.1:13145`. **Never leave out `127.0.0.1`:** the port would be open to your network, and a firewall such as `ufw` does not stop a port that Docker publishes.

## 2. Open the tunnel

On your own machine, and keep this window open. If Minimal runs on your own computer, skip this step.

```bash
ssh -L 13145:127.0.0.1:13145 you@your-server
```

## 3. Get the server key

Run this on the server. It prints the key, so treat what you see like a password. `pitstop` is the Compose project name; use yours if you set `COMPOSE_PROJECT_NAME`.

```bash
docker run --rm -v pitstop_state:/v:ro alpine:3.20 cat /v/provision/server_key
```

## 4. Connect Studio

1. Choose **Direct to Core**, then **I have a server key**.
2. Type `http://127.0.0.1:13145` as the **Server URL** and paste the key.
3. Open **Identity options**. **User ID** is your name: the activity log records exactly what you type. Leave **Roles** as `admin`. Use `admin,schema` only when you will change tables.
4. Accept the terms if Studio asks, and press **Continue**.

![The Direct to Core form, with the key shown as dots and a placeholder user name](tunnel-01-sign-in.png)

5. Paste the organization ID. It is `org_id` under `core` in `<your API address>/app/config/config.json`. Project and space are picked for you. Press **Open Studio**.

![Picking the workspace: organization, project and space](tunnel-02-workspace.png)

The admin pages are now open, with no authenticator step.

![The Databases page over the direct connection](tunnel-03-databases.png)

## 5. Close the port

Delete the override file (or the two lines you added) and start again:

```bash
docker compose up -d
```

```bash
docker compose port minimal 3045
```

It must now answer `no port 3045/tcp for container …`.

## What was tried and what was not

- **Run:** release 0.5.3 (0.5.4 changed documents, not the stack), Minimal Studio 0.193.1 in a browser, all on one machine.
- **Not tried:** a tunnel between two machines, and the Studio desktop app.

## Next

- [Make Pitstop yours: serve your own database](../pitstop-make-it-yours/)
- [Bring your own sign-in to Pitstop](../pitstop-bring-your-own-identity/)
