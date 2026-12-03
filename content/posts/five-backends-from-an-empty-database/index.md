---
title: "Five backends from an empty database"
description: "A clinic, a helpdesk, a ride-hailing app, a multi-vendor store and an apartment society — the same crash course run five times, each with a concurrency moment your backend has to get right exactly once."
date: 2026-11-23
draft: false
tags: ["minimal", "tutorial", "sql", "mcp", "database access"]
series: ["Build on Minimal"]
author: "Littlebit Labs"
---

We ran the same experiment six times. Take a domain everyone understands, start from an empty database, and build the whole backend on [Minimal](https://littlebitlabs.com): model the data in plain SQL, serve every indexed table as REST and MCP endpoints, declare who may do what, write the one piece of logic that is genuinely yours, and put an AI agent to work under the same rules.

The flagship is a food-delivery marketplace, twelve minutes end to end. Then the recipe is re-run on a clinic, a helpdesk, a ride-hailing app, a multi-vendor store and an apartment society — each a film of about seven minutes with a sub-minute cut as a trailer. The repetition is the point: the domains change, the backend work does not.

{{< video id="vAnDN8GeM0g" title="From an empty database to a food-delivery marketplace backend" >}}

## The takeaway

| Build | The callers | The moment that matters |
| --- | --- | --- |
| **Food delivery** (12 min) | Customers, restaurants, couriers, ops | Placing an order: one YAML definition, several writes, all or nothing |
| **Clinic** (7.5 min) | Patients, doctors, front desk, billing, an AI scheduler | Two patients race for one slot; a booking is three writes or none |
| **Helpdesk** (7 min) | Many companies in one database, five caller kinds | A claim two agents cannot both win: one gets `201`, the other `424` |
| **Ride-hailing** (7 min) | Riders, drivers, dispatch, an AI support agent | Two drivers accept the same ride; 13 of 13 rounds, exactly one winner |
| **Multi-vendor store** (7.5 min) | Shoppers, sellers, warehouse, an AI support agent | Two shoppers buy the last unit; stock is cut, checked and written atomically |
| **Apartment society** (7.5 min) | Residents, guards, committee, vendors, an AI assistant | A gate pass works once; 13 of 13 rounds, exactly one admit |

**The pattern:** schema → endpoints → three gates (table governance, roles, rows) → one atomic definition for the moment that matters → an agent held by the same rules, on the audit record.

## What "the same recipe" actually is

![Architecture: five domain schemas on the left all flow through the same pipeline — index tables into REST and MCP endpoints, declare the three gates, write one atomic Custom API for the critical moment, add an AI agent over MCP — into one governed runtime with an audit record.](architecture.svg)

1. **Model in plain SQL.** No DSL, no migration framework of ours — the schema is yours, and the films show the `CREATE TABLE`s.
2. **Index, and endpoints exist.** Every indexed table (or view) answers over REST for apps and as MCP tools for agents.
3. **Declare the three gates.** Table governance (what is open at all), roles (who may do what), rows (which rows follow which caller). This is where "a patient reads only their own records, a doctor only their assigned patients, the front desk the schedule but never a note" lives — as declarations, not handler code.
4. **Write the moment that matters, once.** Each domain has one transition the business cannot get wrong, and in every build it is a single YAML definition that rolls back if any step fails.
5. **Add the agent last.** The AI scheduler, triage agent or assistant connects over MCP and is held by the same gates — and in several builds, by something stronger (see below).

## The moments, build by build

**Food delivery** is the full course and carries the identity chapter the others refer back to: a gateway that **deletes any identity headers a client sends**, and a resolver that turns a verified token into the five headers Minimal trusts. Forged identity dies at the boundary, before Minimal ever sees it.

**The clinic** turns booking into a claim: the naive version — check the slot, then write — is shown as one statement (`UPDATE slots SET status='booked' WHERE id=:slot_id AND status='open'`), then unpacked into check-first-claim-second steps so you can watch where the race lives. A booking is three writes or none, and underneath sits a second guard the film points at honestly: a unique index, one booked appointment per slot.

**The helpdesk** is the multi-tenancy build: one database, many companies, and the discovery that a row rule cannot be keyed on the organization header or a header of your own — the company has to be found *through the person*. Its race is a claim two support agents fire at once, five calls each: one gets `201`, the other nine attempts come back `424 not claimed: the ticket is taken`.

**Ride-hailing** stages two drivers accepting the same trip, ten-plus rounds of it: the winner gets the trip, the loser's call returns `424 trip is not requested any more`, and the fare hold that was taken for a failed claim is **rolled back — the claim is undone**. The scoreboard reads 13 of 13 rounds with exactly one winner; the films then run the naive version too and let it produce two winners, so the difference is on screen rather than asserted.

**The store** adds the hardest row rule of the set — a seller sees only the lines of their own products, *even when one order holds lines from two sellers* — and races two shoppers for the last unit: the stock is cut, checked and the order, its lines and the payment written, or everything rolls back. 13 of 13 rounds, exactly one winner, at the price the server holds.

**The apartment society** compresses the whole course into one object: a gate pass. A resident pre-approves a visitor, a pass is issued in one transaction, and a pass works once — two guards scan it at the same instant and exactly one admits. The guard's list holds only today's visitors, and a blocked visitor's pass is refused with the committee's reason.

## The agent that could change the rules

Three of the builds end on an honest problem: the AI assistant's role is powerful enough to change Minimal's own governance. The films do not pretend the role system contains such an agent. What holds it is the layer underneath — **its own database login** with least privilege, so the blast radius is what Postgres grants it, not what its role claims — plus every call on the audit record. The helpdesk build adds the boundary layer on top: the gateway strips forged headers before anything inside trusts them. Defence in depth, stated as three layers rather than one promise.

## The films, frame by frame

{{< carousel label="Six builds, one recipe" ratio="1920 / 1080" >}}
{{< slide src="shot-1-crash-title.jpg" title="1. The flagship" alt="Title card: from an empty database to a food-delivery marketplace backend" >}}
The food-delivery crash course: one database, four kinds of callers, twelve minutes from empty to governed. Every command in it is a script you can run.
{{< /slide >}}
{{< slide src="shot-2-schema.jpg" title="2. Model in plain SQL" alt="Schema diagram of the marketplace: customers, restaurants, menu items, orders, order items, deliveries, couriers" >}}
The marketplace modelled in plain SQL — customers, restaurants, menu items, orders, deliveries, couriers. The schema is yours; indexing it is what creates the API.
{{< /slide >}}
{{< slide src="shot-3-one-transaction.jpg" title="3. The moment that matters" alt="Pipeline card: pick a dish, price from the menu, delivery fee, write the order — all succeed or all fail, one transaction" >}}
Placing an order: pick the dish, price it from the menu (never from the client), add the fee, write the order — all succeed or all fail, one YAML definition.
{{< /slide >}}
{{< slide src="shot-4-agent.jpg" title="4. The agent, under the same rules" alt="An MCP tool call list answering which dishes cost under ten dollars, each call marked ok, ending with the answer" >}}
An AI agent answers "which dishes cost under 10.00?" through MCP — session first, then tool calls, every one on the record.
{{< /slide >}}
{{< slide src="shot-5-identity.jpg" title="5. Identity at the boundary" alt="Zitadel for identity, Apache APISIX as the gateway with a resolver, then Minimal as the API" >}}
The identity chapter: Zitadel holds sign-in, the APISIX gateway deletes client-sent identity headers, and a resolver turns a verified token into the headers Minimal trusts.
{{< /slide >}}
{{< slide src="shot-6-clinic-claim.jpg" title="6. Clinic: where the race lives" alt="Two cards: check and claim as one statement updating an open slot, versus check first and claim second as separate steps, with a unique index toggle below" >}}
The clinic's booking logic, shown both ways: one claim statement, then the unpacked check-then-claim where the race hides. Below it, the second guard — a unique index, one booked appointment per slot.
{{< /slide >}}
{{< slide src="shot-7-helpdesk-claim.jpg" title="7. Helpdesk: one 201, nine 424s" alt="Two support agents both claim ticket 3; the ticket shows assignee raj, with ava's attempt refused as 424 not claimed, the ticket is taken" >}}
Ava and Raj claim ticket 3 at once, five calls each: Raj gets `201`, every other attempt returns `424 not claimed: the ticket is taken`.
{{< /slide >}}
{{< slide src="shot-8-ride-claim.jpg" title="8. Ride-hailing: one winner per round" alt="Race transcript: two drivers accept the same trip, one gets 201 and a fare hold, the other 424, winners list showing one name, with green checkmarks per round" >}}
Two drivers, one trip, round after round: one `201` with a fare hold, one `424 trip is not requested any more`. A failed claim's hold is rolled back.
{{< /slide >}}
{{< slide src="shot-9-store-race.jpg" title="9. Store: 13 of 13" alt="Race script output: rounds of two and three shoppers for the last unit, 13 of 13 rounds had exactly one winner, with a row of green checks each counting one" >}}
The store's last-unit race: 13 of 13 rounds had exactly one winner — ten rounds of two shoppers, three of three. The loser's answer: the item is out of stock.
{{< /slide >}}
{{< slide src="shot-10-society-race.jpg" title="10. Apartment society: a pass works once" alt="Gate pass race transcript with 13 of 13 rounds had exactly one winner and a row of green checks, each round admitting exactly one scan" >}}
Two guards scan the same gate pass at the same instant; exactly one admits, 13 rounds of 13. A pass is single-use by construction, not by convention.
{{< /slide >}}
{{< /carousel >}}

## Two details worth stealing

**The race is the demo.** Every film stages its concurrency moment for real and prints the scoreboard — and several also run the naive check-then-write version and let it fail on camera. If you evaluate backend tooling, this is the test to run: not "can it serve a table" but "what happens when two writes collide on the thing that must not double-book".

**The refusal is specific.** The losing caller does not get a generic error: it gets `424` with a reason ("the ticket is taken", "trip is not requested any more", "this visitor is blocked by the committee"), and a caller outside its rows gets a `403` that names the role. Specific refusals are what make an agent usable on top — the model can read them and explain, instead of retrying.

## Where to start

Watch the food-delivery crash course first — it is the longest and carries the full identity story. Then pick the domain closest to yours; each film's description lists its chapter times, and every command is a script you can run. Setup is [three containers, five commands](../minimal-setup-quick-start/).

## Caveats

- These are tutorials on synthetic data and a local stack, not production case studies. The staged races prove correctness under the staged contention (ten to thirteen rounds, two or three concurrent callers), not performance at scale; no latency claims are made.
- The race scoreboards shown in the carousel are from the films' own scripted runs — re-run the scripts and the transcripts will differ in detail.
- The "both patients got the slot" / "two winners" screens that appear in some films are the deliberately naive versions, shown so the fixed one has something to beat; the captions above quote only the fixed versions' results.
- The films are unpublished (placeholder embeds above) and, as with this whole batch, the narration has not yet had a human listen.

## Next

The theory under the three gates is [What an agent passes through before it touches your data](../what-an-agent-passes-through/). The same recipe against a cloud analytics database is [Lock a ClickHouse table, watch the 403](../minimal-on-clickhouse-cloud/). And if you want the whole genre in 70 seconds, [the endpoint tragedy](../adding-one-endpoint-a-brief-tragedy/) is why these builds skip the part everyone hates writing.
