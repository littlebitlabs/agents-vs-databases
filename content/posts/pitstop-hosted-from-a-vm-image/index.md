---
title: "Pitstop Hosted from a VM image: a public address with real certificates"
description: "Bring up Minimal Pitstop on a server from one disk image, with https on auth. and api., Let's Encrypt certificates and no domain of your own needed. Run on DigitalOcean."
date: 2026-12-12T02:00:00Z
draft: false
series: ["Minimal from a VM image"]
tags: ["minimal", "pitstop", "self-hosted", "tutorial", "vm image", "digitalocean", "https", "lets encrypt"]
author: "Littlebit Labs"
cover:
  image: "cover.jpg"
  alt: "Pitstop's Ready page on a Hosted install: https addresses for the sample app, console and data API"
  relative: true
---

> **Ran on release 0.1.2 (Pitstop 0.5.5).** Release 0.1.3, with Pitstop 0.7.0, is out, but Hosted mode and DigitalOcean have not been run on it yet; the steps below use 0.1.2. On 0.1.3, open the tunnel with `127.0.0.1` in place of `localhost`.

[Pitstop in Local mode](../pitstop-from-a-vm-image/) answers on the VM only. **Hosted** mode puts it on a public address with trusted certificates, so people and apps reach it from anywhere over https, without a tunnel. Same image, same wizard; one different answer at the first step. We ran it on a DigitalOcean droplet; the steps are the same on any server with a public address.

## 1. Start the server

From the Pitstop image, with 2 vCPU, 4 GB and your SSH key. On DigitalOcean, import it straight from the download link and create a droplet from it:

```bash
URL=https://artifacts.littlebitlabs.com/api/packages/littlebitlabs/generic/minimal-pitstop-vm-image/0.1.2/minimal-pitstop-0.5.5-ubuntu-24.04-amd64.qcow2
doctl compute image create pitstop --region nyc3 --image-distribution Ubuntu --image-url "$URL"
# wait until the image is available (about 11 minutes), then:
doctl compute droplet create pitstop --region nyc3 --size s-2vcpu-4gb --image <image-id> --ssh-keys <key-id>
```

The disk grows to fill the droplet on first start. **On DigitalOcean, log in as `root`, not `ubuntu`:** it puts your SSH key on root for custom images.

## 2. Open the firewall, allow the server

- **Ports 80 and 443** open to the world, for the certificates and for https.
- **SSH** open only to your own address.
- **Port 8070**, the wizard's, stays closed. You reach it through the tunnel.
- Add the server's public address under **Relay access** in the [license portal](https://license.littlebitlabs.com).

## 3. Open the wizard over the tunnel

```bash
ssh -L 8070:localhost:8070 root@<server>     # ubuntu@ outside DigitalOcean
pitstop-url                                  # on the server: prints the wizard's link
```

## 4. Where: Hosted

Pick **Hosted** and give it a name.

- **No domain of your own?** The wizard offers `<your-ip>.nip.io`, which already points at the server. One click fills it in.
- **Your own domain?** Point `auth.<name>` and `api.<name>` at the server's address first. The wizard checks both before it goes on.
- **Admin email:** use a real address. It is also the contact for the certificates.

Where it runs, the name and the email are fixed after the first start.

![Where: Hosted picked, a nip.io name filled in, both names checked against the server's address, and the admin email](images/01-where-hosted.jpg)

## 5. Start with, License, Start

- **Start with:** the dataset to learn on, as in [Local mode](../pitstop-from-a-vm-image/#four-steps).
- **License:** the key file, its file secret and your slug. **Workspace & license server** shows the organization, project and space the install will create.
- **Start:** Pitstop installs the stack and orders Let's Encrypt certificates for `auth.<name>` and `api.<name>`. Plain http redirects to https.

![Your license, on a Hosted install, with the workspace names opened](images/02-license.jpg)

## 6. Ready

Everything is now on https: the sample app at `https://api.<name>/app/`, the console at `https://auth.<name>/ui/console`, the data API, and the address to type into Minimal Studio. Your admin account is `admin@pitstop.auth.<name>`. **Reveal the initial password** shows it once; you change it at your first sign-in.

![Ready on a Hosted install: https addresses, the admin account, Try the API and a QR code for your phone](images/03-ready.jpg)

To check the roles, run `sudo docker compose run --rm tour` in `/opt/pitstop/compose`. **Finish** closes the wizard for good; the stack and its certificates come back on their own after a reboot.

## What we tested

Pitstop 0.1.2, Intel/AMD, on a DigitalOcean droplet with 2 vCPU and 4 GB, with a real license: **45 of 45 checks**. Trusted certificates on `auth.` and `api.`, http redirected to https, back after a reboot, and the permissions tour passed. The steps went through the wizard's own API from a script; the screenshots come from the same server. Not run: Hosted mode on ARM, on your own domain, and LAN mode.

## Next

- [Get the image](https://artifacts.littlebitlabs.com/littlebitlabs/-/packages/generic/minimal-pitstop-vm-image/0.1.2) · [License portal](https://license.littlebitlabs.com) · [Talk to us](https://littlebitlabs.com/contact)
