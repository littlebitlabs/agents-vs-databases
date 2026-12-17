---
title: "Minimal Pitstop from a VM image: the full stack in one disk"
description: "One QCOW2 disk with Pitstop 0.7.0 and every container image on it. Start a VM, open the install wizard over SSH, and get Minimal with sign-in, a gateway, a sample app and a dataset."
date: 2026-12-12T01:00:00Z
draft: false
series: ["Minimal from a VM image"]
tags: ["minimal", "pitstop", "self-hosted", "tutorial", "vm image", "qcow2", "postgres"]
author: "Littlebit Labs"
cover:
  image: "cover.jpg"
  alt: "Pitstop's Ready page: sample app, console, data API, Minimal Studio address and the admin account"
  relative: true
---

[Minimal as a VM image](../minimal-vm-image/) runs Minimal on its own. This image runs the whole Pitstop stack: Minimal with sign-in, a gateway, a sample app over a dataset you pick, and ready-made API collections. Every container image is already on the disk, so nothing is pulled when it starts. This post walks through **Local** mode: Pitstop answers on the VM itself and you reach it over an SSH tunnel. For a public address with real certificates, see [Pitstop Hosted](../pitstop-hosted-from-a-vm-image/).

## What you need

- A VM with 2 vCPU, 4 GiB of memory and a 40 GB disk, on ARM or Intel/AMD.
- Your SSH key, given through cloud-init. The image has no password.
- A Minimal license from the [license portal](https://license.littlebitlabs.com): the key file, its secret and your slug.
- The VM's public address under **Relay access** in the portal. Without it the license server refuses the install.

## Download and check

Release 0.1.3, with Pitstop 0.7.0, is public, no sign-in needed:

```bash
BASE=https://artifacts.littlebitlabs.com/api/packages/littlebitlabs/generic/minimal-pitstop-vm-image/0.1.3
curl -fLO "$BASE/minimal-pitstop-0.7.0-ubuntu-24.04-amd64.qcow2"   # Intel/AMD, 2.4 GB
curl -fLO "$BASE/minimal-pitstop-0.7.0-ubuntu-24.04-arm64.qcow2"   # ARM, 2.3 GB
curl -fLO "$BASE/SHA256SUMS"
sha256sum -c --ignore-missing SHA256SUMS      # macOS: shasum -a 256 -c --ignore-missing SHA256SUMS
```

Import the `.qcow2` as the VM's disk, give it your SSH key through cloud-init, and start it. We have run 0.1.3 in local VMs on a Mac, and 0.1.2 also on DigitalOcean (Intel/AMD); Proxmox, KVM/libvirt and OpenStack take the same format but we have not tried them yet.

## Open the wizard

The install wizard waits inside the VM. Open a tunnel, then ask for its one-time link:

```bash
ssh -L 8070:127.0.0.1:8070 ubuntu@<vm>
pitstop-url                   # on the VM: prints the wizard's link
```

Open the link on your computer. The first page says what you get and what you need:

![The wizard's Hello page: what you get after the install, and the three things you need before you start](images/01-hello.jpg)

## Four steps

**Where.** Pick **Local**. Pitstop answers at addresses like `http://api.localhost` on the VM. The wizard also offers Hosted ([its own post](../pitstop-hosted-from-a-vm-image/)) and LAN, which we have not run on the image.

![Where: Local picked, with Hosted and LAN as the other choices](images/02-where-local.jpg)

**Start with.** Pick a dataset to learn on. It is loaded into your own database at the first start. Acme, for example, is 120 people in 12 departments, with leave, attendance, pay and an audit trail, and each table has its own access class.

![Start with: ten datasets, Acme picked, with its tables and who sees what](images/03-start-with.jpg)

**License.** The key file, its file secret (`LICENSE_SECRET` in the secret file) and your slug, from the portal. The page shows the VM's public address so you can check it is on your Relay access list.

![Your license: key file, file secret and slug, with the VM's public address to allow](images/04-license.jpg)

**Start.** Pitstop brings the stack up in eight stages and narrates each one. Ready means the front door answers, not just that containers are running.

![Preparing: stage 2 of 8, with fetching images, keys, databases, identity, license, sample data and the front door listed](images/05-preparing.jpg)

## Ready

The last page lists everything you now have: the sample app, the console for users and roles, the data API, the address for Minimal Studio, your admin account, API collections for Postman, Bruno, Insomnia and OpenAPI, and the MCP endpoint for AI assistants.

![Ready: sample app, console, data API, Minimal Studio, admin account, Try the API and AI assistants](images/06-ready.jpg)

- **The admin password is shown once**, on this page, and you change it at your first sign-in. To read the first password again:

  ```bash
  cd /opt/pitstop/compose
  sudo docker compose run --rm -T --no-deps admin-password
  ```

- **Check the permissions:** `sudo docker compose run --rm tour` in the same folder signs in as an editor and reads, signs in as a viewer and is refused, and checks the MCP endpoint.
- **Finish** closes the wizard for good. The stack starts with the VM from then on (`sudo docker compose ps` to see it).
- An unused wizard closes itself after an hour; `sudo systemctl restart pitstop-wizard` opens it again with a new link.

## No SSH from your laptop?

If you can only reach the VM's console, set a password through cloud-init to log in there; the login screen says what to do. `sudo touch /etc/pitstop/open-wizard && sudo systemctl restart pitstop-wizard` publishes the wizard over HTTPS on port 8070. After a few seconds `pitstop-url` prints its `https://` link and `cat /etc/motd` the certificate fingerprint to compare with your browser's warning. We have run this in local VMs only.

## What we tested

Every run used the published downloads, a real license, **Finish** and a reboot, in Local mode. The steps went through the wizard's own API from a script; the screenshots come from the same running VMs.

- **0.1.3 (Pitstop 0.7.0), ARM:** 35 of 35 first-start checks, and 44 of 44 with a real license, in a local VM.
- **0.1.3, Intel/AMD:** 35 of 35 first-start checks, built and booted under emulation on a Mac. Not yet run with a real license, on real x86 hardware or on a cloud server.
- **0.1.2 (Pitstop 0.5.5):** ARM 38 of 38 in QEMU on an Apple silicon Mac; Intel/AMD 41 of 41 on a DigitalOcean droplet with 2 vCPU and 4 GB.

The screenshots are from 0.1.2.

## Next

- [Pitstop Hosted](../pitstop-hosted-from-a-vm-image/): the same image on a public address with trusted certificates.
- [Get the image](https://artifacts.littlebitlabs.com/littlebitlabs/-/packages/generic/minimal-pitstop-vm-image/0.1.3) · [License portal](https://license.littlebitlabs.com) · [Talk to us](https://littlebitlabs.com/contact)
