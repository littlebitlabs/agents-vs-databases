---
title: "Make Pitstop yours: serve your own PostgreSQL database"
description: "Add your own PostgreSQL database to a running Pitstop install, decide who may read and write each table, then call it over REST and through an endpoint of your own."
date: 2026-12-08
draft: false
tags: ["pitstop", "self-hosted", "postgres", "database access"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Your database, Minimal and your API joined by arrows, under the post title"
  relative: true
---

[Pitstop](https://github.com/littlebitlabs/minimal-pitstop) runs [Minimal](https://littlebitlabs.com), Littlebit Labs' governed data-access runtime, with sign-in, a gateway, TLS, a sample dataset and a sample app, all from [one Docker Compose file](../minimal-pitstop-self-hosted/). The sample is there to try things out. This post is the next step: your own PostgreSQL database, your own rules, your own endpoint. Allow about thirty minutes.

It follows Pitstop's [Make it yours tutorial](https://github.com/littlebitlabs/minimal-pitstop/blob/main/guides/make-it-yours.md) and uses its screenshots. We did not run it again for this post. [What was tried and what was not](#what-was-tried-and-what-was-not) is at the end.

## The takeaway

Your database stays where it is. Minimal connects to it and puts rules in front of it. Two things matter before you add real data:

- **Switch off the demo administrator.** It can read the passwords of the databases you add.
- **A new database is readable by every role,** the demo viewer included, until each table gets a permission template.

## Before and after

Both pictures follow Pitstop's own [architecture drawings](https://github.com/littlebitlabs/minimal-pitstop/blob/main/guides/architecture.md). Green marks what you add or change.

[![Before: Callers reach Pitstop only through Caddy and the APISIX gateway. The resolver and Zitadel say who is calling. Minimal Core applies the role and serves the sample database. Your database is not connected.](before.svg)](before.svg)

[![After: You set things up in Minimal Studio. Minimal Core also reaches your PostgreSQL database, with your rules and your endpoint. The connection is stored with Core's definitions. The demo administrator is off, your sign-in uses an authenticator, and AI assistants stay locked out of your tables.](after.svg)](after.svg)

## What you need

- A running Pitstop install served over HTTPS: [LAN](https://github.com/littlebitlabs/minimal-pitstop/blob/main/guides/install-lan.md) (what this walk used) or [Hosted](https://github.com/littlebitlabs/minimal-pitstop/blob/main/guides/install-hosted.md). Studio in a browser refuses a Local install.
- A Minimal license from the [license portal](https://license.littlebitlabs.com). The [pricing page](https://littlebitlabs.com/pricing) says the free license covers 50,000 requests a month, commercial use included, with no card.
- Minimal Studio, from its [releases page](https://github.com/littlebitlabs/minimal-studio/releases). Check the download as that repository describes.
- A PostgreSQL database with its tables in the `public` schema, and a login for it. Tables in other schemas are not served.
- A database the **server** can reach, so `localhost` will not work. For a database on the same Mac, use `host.docker.internal`.

## 1. Protect your data first

In the console (`https://auth.<your-name>/ui/console`), go to **Users → Service Accounts → svc-admin → Actions → Deactivate**. Deactivate it rather than delete it: a later release can create a deleted account again.

![The svc-admin service account shown as Inactive](make-yours-01-svc-admin.png)

Then remember the default: once your database is added, every role can **read** all its tables. Writing is locked. Step 5 closes reading too.

## 2. Turn on an authenticator

Studio [locks its admin screens](https://github.com/littlebitlabs/minimal-studio/blob/main/book/04-identities.md#when-the-admin-screens-are-locked) for a sign-in without a code. In the console, open your account and go to **Password and Security → Add Factor → Authenticator Application**. Scan the code, type the six digits and sign in again. Keep the setup key somewhere safe: there are no backup codes.

![An authenticator factor listed as Ready](make-yours-02-authenticator.png)

## 3. Add your database

1. Open Studio, choose **Gateway**, type `https://api.<your-name>` and sign in with your password and code.
2. Open **Projects**. Your install serves one project, so your database joins it.
3. Press **Add database** and fill in the host, port, user, password and database name.
4. Wait for **The Core can open this connection**, then press **Add database**.

![The Add database window with the connection check passed](make-yours-03-add-database.png)

The connection is tried before anything is stored. Your database (`shop` here) now sits beside the sample (`acme`).

![The project listing two PostgreSQL databases, acme and shop](make-yours-04-two-databases.png)

To remove it later, use **Edit connections → Remove** and leave **Also delete the catalogue** unticked. Nothing in your database is deleted.

## 4. Make new tables known

Tables that already exist are picked up at once. For a table you create later, open **Table Indexing**, choose your database, then **Scan again → Select all new → Index 1 table**.

![Table Indexing with one new table, warehouse, ticked](make-yours-05-index.png)

**Careful:** after indexing, every role can read the new table, although the page says it is created locked.

You can also create tables from Studio, under **Schema Changes**. Tick **Re-index the database afterwards**. The statement runs as the login you gave in step 3, and a table made this way starts fully locked.

![A CREATE TABLE statement that succeeded on the shop database](make-yours-06-schema-change.png)

## 5. Say who may do what

Open **Permission Templates → New template** and add roles to each action. Here editors and admins may create, read and update, and only admins delete. An empty cell is closed, so the viewer gets nothing.

![A new permission template with roles for REST; the MCP and machine columns are closed](make-yours-07-template.png)

Then open **Table Governance** and choose your database. Freshly indexed tables say **serving reads only**.

![Table Governance listing the shop tables before any template](make-yours-08-governance.png)

In your table's row, choose the template and press **Apply and unlock these**. Press **Access** to check. AI assistants (MCP) and machine channels stay locked. Do this for every table: while one still says **serving reads only**, every role can read it.

![The access panel: REST open to the template's roles, MCP and machine channels locked](make-yours-09-access.png)

## 6. Check it as two people

A table's address looks like this. The part before the table is your **database name**, not `public`:

```text
https://api.<your-name>/minimal/api/rest/auto/v1/<org>/<project>/pg/<database>/<table>
```

[Get a token](https://github.com/littlebitlabs/minimal-pitstop/blob/main/dev-guides/reference-rest-api.md#a-token) for each person and call it. This is what came back:

| Call on `shop/customer_order` | Viewer | Editor | Admin |
| --- | --- | --- | --- |
| Read | 403 | 200 | not tried |
| Add a row | 403 | 201 | not tried |
| Delete a row | not tried | 403 | 200 |

To add a row, send **every** column that cannot be empty, including `id` and columns with a default. Otherwise you get `417 missing required fields`.

## 7. Write your own endpoint

Give the endpoint its own database login that can only do what it needs:

```sql
create role shop_api login password '<a-long-password>';
grant usage on schema public to shop_api;
grant select on product, customer_order to shop_api;
```

In Studio, go to **Features → New Feature**, then **Custom API → Pick a workspace**, choose the feature and press **Apply**. The editor fills in your identifiers. Add the rest, press **Validate**, then **Deploy**:

```yaml
permission: [ admin, editor ]
database:
  type: postgres
  name: "shop"
  username: shop_api
  password: "<a-long-password>"
http:
  uri: units-sold
  method: get
  version: "1.0"
  input_type: json
logic:
  - sql: |
      SELECT p.name AS product, SUM(o.quantity)::int AS units
      FROM customer_order o JOIN product p ON p.id = o.product_id
      GROUP BY p.name ORDER BY units DESC
```

![The deployed definition, with the password line blacked out](make-yours-10-custom-api.png)

The definition holds a real password, so keep it out of exports. Now choose the endpoint, open **Try** and press **Try it**.

![The endpoint answering 200 with units sold per product](make-yours-11-try.png)

Your app calls:

```text
https://api.<your-name>/minimal/api/rest/v1/<org>/<project>/units-sold?version=1.0
```

An editor gets `200` and a viewer gets `403`. A script or agent that cannot sign in uses a [workspace token](https://github.com/littlebitlabs/minimal-pitstop/blob/main/dev-guides/howto-workspace-tokens.md).

## What was tried and what was not

- **Run:** release 0.5.3 (0.5.4 changed documents, not the stack), a LAN install, Minimal Studio 0.193.1 in a browser, PostgreSQL with tables in `public`.
- **Not tried:** the Studio desktop app, a Local install (Studio in a browser refuses it), a Hosted install for this walk, and Linux.
- **The sample only:** the downloadable Postman, Bruno, Insomnia and OpenAPI files describe the sample, not your tables.
- **`docker compose down -v` erases** your connection, templates and endpoints. Your own database is not part of the stack and is not touched.

## Next

- [Administer Pitstop through a private port](../pitstop-admin-over-tunnel/)
- [Bring your own sign-in to Pitstop](../pitstop-bring-your-own-identity/)
- Not installed yet? [Start with one compose file](../minimal-pitstop-self-hosted/).
