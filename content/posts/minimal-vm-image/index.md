---
title: "Minimal as a VM image: two files and one setup page"
description: "Import one disk image into Proxmox, KVM or OpenStack, add your Minimal license in a browser, and watch the VM start Postgres, Relay and Minimal, each stage on its own timer."
date: 2026-12-10
draft: false
tags: ["minimal", "self-hosted", "postgres", "proxmox", "kvm", "openstack", "setup"]
author: "Littlebit Labs"
cover:
  image: "cover.jpg"
  alt: "The Ready page: Minimal's address, the server key with a Copy button, the tunnel command and the Finish button"
  relative: true
---

Import one disk image into Proxmox, KVM or OpenStack, add your license in a browser, and watch the VM start Postgres, Relay and Minimal, each stage on its own timer.

Minimal turns the database you already have into a governed API platform: REST endpoints over your tables, permissions per table and role, and an MCP server for AI agents. Running it yourself used to mean Docker Compose or a set of install scripts. The VM image removes that step.

## What's in the image, and what isn't

Release 0.1.1 contains:

- Ubuntu 24.04 LTS (Ubuntu's minimal cloud image), as a QCOW2 disk for Proxmox, KVM/libvirt and OpenStack, for ARM and Intel/AMD. Logs are in `journalctl`; there are no man pages or vim, and `sudo unminimize` brings them back.
- Postgres 16 with pg_cron and pgvector, from Ubuntu's own packages.
- Minimal 0.69.2 and Relay 0.2.4. Every download is checked against a pinned SHA-256 when the image is built.
- `minimal-setup`: the first-start setup page, and the same steps as a terminal command.

What isn't in it matters as much: no license, no keys, no passwords, no SSH keys, no machine ID. Each VM makes its own the first time it starts, so two VMs from one image never share a secret.

## Setting it up

### Download

Release 0.1.1 is public, no sign-in needed. Download the file for your hardware and check it against the published checksums:

```bash
BASE=https://artifacts.littlebitlabs.com/api/packages/littlebitlabs/generic/minimal-vm-image/0.1.1
curl -fLO "$BASE/minimal-0.69.2-ubuntu-24.04-amd64.qcow2"   # Intel/AMD, 443 MB
curl -fLO "$BASE/minimal-0.69.2-ubuntu-24.04-arm64.qcow2"   # ARM, 402 MB
curl -fLO "$BASE/SHA256SUMS"
sha256sum -c --ignore-missing SHA256SUMS                     # macOS: shasum -a 256 -c --ignore-missing SHA256SUMS
```

### Import and start

Import the `.qcow2` and give the VM your SSH key through cloud-init: the Cloud-Init tab in Proxmox, `--cloud-init` in `virt-install`. The image has no password to guess.

### Open the setup page

The page listens inside the VM only. Open a tunnel from your computer, then ask the VM for its one-time link:

```bash
ssh -L 8070:localhost:8070 ubuntu@<vm>
sudo minimal-setup url
```

No SSH from your laptop? The VM's console tells you what to do: log in, run `sudo minimal-setup open`, then open the address it prints and type its 8-character pairing code. It also prints the certificate's SHA-256 fingerprint to compare with your browser's warning. Allow TCP port 8070 in your firewall until setup is done. The SSH tunnel stays the default, and the more private route.

![The setup page asking for the pairing code shown on the VM's console](images/13-pairing.jpg)

Pick the license file and its secret file from the license portal. Swap them by mistake and the page says so before anything is written.

![License step with two file choosers](images/01-licence.jpg)

### Allow this VM

Relay calls the Littlebit license server every time it starts, and the license server only answers addresses on your Relay access list. The page shows the address the license server will see, with a Copy button and a link to the portal. Add it, press Check, and the page counts the seconds while Relay calls home.

![Relay access step while Relay calls the license server](images/04-relay-checking.jpg)

### Start

Three stages, each with its own timer: load the database schema, start Minimal, wait for Minimal to answer. A large counter and a running clock show where it is. Reload the page and it picks up where it left off.

Beside every step, a live panel shows what runs on this VM: the license server outside, then Relay, Minimal Core and Postgres 16 inside the VM, each with its state and time.

![Start step at stage 3 of 3, each finished stage with its time](images/08-start-stage3.jpg)

### Ready, then Finish

The Ready page shows Minimal's address, the server key with a Copy button, and the tunnel command for Minimal Studio. Finish makes Minimal and Relay start with the VM and closes the setup page for good.

## When something goes wrong

Every failure says what happened and what to do next, in the words of the part that failed.

| Screen | What happened | What the page says to do |
|---|---|---|
| ![Relay access refused with 403](images/05-relay-refused-403.jpg) | Address not on the Relay access list (403) | Add the address, wait a minute, check again |
| ![Relay cannot open the license file, with its log](images/06-relay-bad-licence.jpg) | A license file Relay can't open | Shows Relay's own log: the real cause, not a guess |
| ![A start stage failed, with its reason and a Try again button](images/09-start-failed.jpg) | A stage fails | Stops with its reason and time; Try again reruns it, finished work is kept |
| ![License and secret files swapped, caught before saving](images/02-licence-wrong-file.jpg) | License and secret files swapped | Caught before anything is saved |

Screenshots use 203.0.113.7, an address reserved for documentation, and a made-up server key.

## No browser? Same steps in a terminal

Copy both license files to the VM and run one command. It runs the same checks and prints each stage as it finishes, which also suits automation.

```bash
sudo minimal-setup install minimal-license-acme.json minimal-license-secret-acme.json
```

## How the setup page stays safe

- It listens on 127.0.0.1. You reach it through SSH, never from the network by default.
- The link carries a one-time token, kept in a root-only file and never written to the console, the login message or the logs.
- Console only? `sudo minimal-setup open` serves it over HTTPS with a throwaway certificate and prints its SHA-256 fingerprint. A browser must first pair with an 8-character code that works once, locks after 5 wrong tries, and is never written to the console or the logs.
- It closes on Finish (network mode too), or when nobody uses it for an hour, and never opens again once setup is done.
- The license files are readable by root and Minimal only.

## How we tested it

A boot test starts a throwaway copy of the built image and runs 29 checks: page on loopback only, the console-only path, token root-only and absent from logs, no secrets or build leftovers in the image, fresh host keys, password login off, schema loads. Both 0.1.1 images pass it. The full setup with a real license (Relay, start, Finish, reboot, Minimal comes back) passed on the 0.1.1 ARM image, as downloaded, in a local VM. It has not been run on Intel/AMD yet.

The 0.1.1 images are about half the size of 0.1.0: 402 MB for ARM and 443 MB for Intel/AMD.

## Want the full stack? The Pitstop image

This image runs Minimal on its own. If you want sign-in and a gateway too, there is a second image: **minimal-pitstop**. It is Ubuntu 24.04 with Docker and Pitstop 0.5.5 (Minimal and its full stack), with every container image already on the disk, so nothing is pulled on first start.

Release 0.1.2 is public, for ARM and Intel/AMD:

```bash
BASE=https://artifacts.littlebitlabs.com/api/packages/littlebitlabs/generic/minimal-pitstop-vm-image/0.1.2
curl -fLO "$BASE/minimal-pitstop-0.5.5-ubuntu-24.04-amd64.qcow2"   # Intel/AMD, 2.2 GB
curl -fLO "$BASE/minimal-pitstop-0.5.5-ubuntu-24.04-arm64.qcow2"   # ARM, 2.1 GB
curl -fLO "$BASE/SHA256SUMS"
sha256sum -c --ignore-missing SHA256SUMS
```

Give it 2 vCPU, 4 GiB of memory and a 40 GB disk, and your SSH key through cloud-init. Start it, and Pitstop's install wizard waits inside the VM, the same way the setup page does here:

```bash
ssh -L 8070:localhost:8070 ubuntu@<vm>
pitstop-url        # on the VM: prints the wizard's one-time link
```

In the wizard, give it your license key file, its file secret and your organization slug. Add the VM's public address to Relay access first. **Finish** closes the wizard for good, and the stack starts with the VM from then on. An unused wizard closes itself after an hour; `sudo systemctl restart pitstop-wizard` opens it again with a new link.

Both 0.1.2 images pass the 29 first-start checks. A full install with a real license has been run on ARM; not yet on Intel/AMD.

## Try it

You'll need a Minimal license, and the VM's address on your Relay access list. Then it's two files and one page.

- Get the image: [minimal-vm-image 0.1.1](https://artifacts.littlebitlabs.com/littlebitlabs/-/packages/generic/minimal-vm-image/0.1.1) (Intel/AMD 443 MB, ARM 402 MB)
- Or the full stack: [minimal-pitstop-vm-image 0.1.2](https://artifacts.littlebitlabs.com/littlebitlabs/-/packages/generic/minimal-pitstop-vm-image/0.1.2) (Intel/AMD 2.2 GB, ARM 2.1 GB)
- Open the [license portal](https://license.littlebitlabs.com)
- [Talk to us](https://littlebitlabs.com/contact)
