---
title: "2,000 bots, 100 seats: a Dify and Minimal flash sale"
description: "2,000 simulated buyers hit a Minimal ticket API for 100 seats, then a Dify agent wrote the post-mortem from ClickHouse. What held, and the limits."
date: 2026-11-23
draft: false
tags: ["dify", "mcp", "database access", "postgres", "clickhouse"]
series: ["Agents vs Databases"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Dify, Minimal, Postgres and ClickHouse boxes joined by arrows, under the title 2,000 bots, 100 seats: a Dify and Minimal flash sale"
  relative: true
---

Every flash sale has the same nightmare: two people buy the last seat. The usual fix is backend code that locks the seat, plus auth code that keeps buyers away from the orders table.

We tried a different shape. The whole backend is one [Minimal](https://littlebitlabs.com) Custom API on Postgres, plus role rules. Then we sent 2,000 simulated buyers, some of them cheating, at 100 seats. Afterwards a [Dify](https://dify.ai) agent read the attack log from ClickHouse, through Minimal, and wrote the incident report.

This post builds on the first Dify post in the series. For the Dify setup and the Dify 1.20.0 gotchas, read [the first one](../dify-governed-database-access/). This post does not repeat them.

{{< video id="NfBB_b23qBI" title="Demo film: 2,000 bots attack a flash-sale backend" >}}

## The takeaway: with and without Minimal

> **Run again 5 December 2026** on Minimal 0.69.2. Buyers could not read the catalog until table read was unlocked on `concerts` and `seats`. Then the load script's 2,000 buyers got 100 of 100 seats with 0 oversold, 158 cheat attempts were all refused with a 403 (59 seat overwrites, 99 forged orders), and p99 latency was 626 ms. The post-mortem agent worked once ClickHouse was registered on the project. The film, screenshots and other numbers are from 22 November and were not re-recorded.

| | Without Minimal | With Minimal |
| --- | --- | --- |
| **The backend** | Server code, seat-locking code and auth code that you write and secure | One Custom API and role rules, on Minimal |
| **Two buyers, one seat** | Your locking code has to get it right | One claim-first statement picks a free seat; in the recorded run, 100 of 100 seats sold and none twice |
| **A buyer who cheats** | Your auth code has to stop forged orders and seat overwrites | The `customer` role cannot write orders directly, and the server sets the price; 155 attempts blocked in the older live run |

**What Minimal adds:** the rules are enforced by the runtime on every call, so they hold whoever is calling: a person, a script or an agent. Here that replaced the backend code too.


A note on sources: there is no written test report for this demo. Everything below comes from the example code, the Dify chatflow file and the film we recorded. Where the film and the code disagree, we say so.

## What the runs showed

- **Live board run** (real time in the film): 2,000 requests fired, **100 of 100 seats sold, 0 oversells, 155 cheat attempts blocked**, p99 latency 110.3 ms, done in 4.6 seconds.
- **Post-mortem run** (the log in ClickHouse): the agent reports **exactly 100 seats sold for 100 available, no seat sold twice, 163 cheat attempts and every one refused** (64 seat overwrites and 99 forged orders).
- **One live call from Studio:** `201`, an order for seat 2 at `price_cents: 4500`, in 11 ms.

**A caveat on the 163 (added 5 December):** the attack script sent the seat overwrite with the wrong argument (`data` instead of `set`). Those 64 may have been rejected as bad calls rather than refused by permissions. The old log is gone, so we cannot check. With the script fixed, the new run's 59 seat overwrites got a 403.

The two cheat counts come from two separate runs. From the code: the live board only tries forged orders, while the log in ClickHouse also has seat overwrites. Neither run was repeated, so read these as one recorded run each, not as a benchmark.

## Versions used

- **Minimal** 0.69.2 for the 5 December run. For the film and 22 November numbers: v0.62.13-2-g2b26815, as pinned by [minimal-setup](https://github.com/littlebitlabs/minimal-setup) 0.2.2. The Ticketstorm recordings were made on a local stack and the exact Minimal build was not noted; the Studio footer in the recordings reads v0.191.0. To run Minimal yourself, see [the run-Minimal steps](../langgraph-governed-database-access/#run-minimal-first).
- **Dify** Community Edition 1.20.0, with the `langgenius/agent` strategy plugin 0.0.51.
- **Model:** Claude Sonnet 5.5 (`claude-sonnet-5-5`) in the Dify agents.
- **Databases:** Postgres from the minimal-setup compose stack and ClickHouse Cloud. We did not note their versions.
- **Pitstop** (the self-hosted Minimal bundle with a sign-in service and an API gateway in front, [minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop)): not tested.
- Recorded on 2026-11-22. Run again, without recording, on 2026-12-05.

## How it fits together

![Architecture: a load script calls Minimal as the customer role; Minimal runs the tickets/claim custom API on Postgres and serves read-only aggregate APIs over a ClickHouse attack log; a Dify chatflow works through Minimal over MCP; the log file is loaded into ClickHouse by a script after the run.](architecture.svg)

- **Minimal is the backend.** There is no app server, no routes and no middleware. One Custom API, `tickets/claim`, holds the seat logic, and Minimal checks the caller's role before it runs.
- **Postgres holds the sale.** Three tables: `concerts`, `seats` and `orders`. The show is "Storm Night", Hall A, 45 dollars, with exactly 100 seats. A second show is seeded but not on sale.
- **ClickHouse holds the attack log.** It is a separate database in the same Minimal project.
- **No model runs during the sale.** The load script calls the API directly. Dify and Claude come in before (to build) and after (to explain).
- **The load goes through Minimal's MCP endpoint**, as the `customer` role with one token. It does not call a separate REST server.

## The hard part: selling each seat once

With a hundred seats and thousands of buyers, the trap is a check-then-write sequence. Two buyers read seat 42 as free, and both write "sold".

![Two panels. Left, check then write: buyers A and B both read seat 42 as free and both write it as sold, so seat 42 is sold twice. Right, claim first: buyer A locks seat 42 and creates its order; buyer B skips the locked seat, locks seat 43 and creates that order; the orders table also has a unique constraint on seat id.](claim-race.svg)

The Custom API avoids the trap with one claim-first statement:

- It picks one free seat for the show, only while the show is on sale.
- `FOR UPDATE SKIP LOCKED` locks that seat row. A second buyer arriving at the same moment skips it and takes the next free seat.
- The seat is marked `sold` only if it is still `free`, and the order is created from that claim, at the **price stored on the server**.
- If no seat can be claimed, nothing is inserted and the response is empty.

As a second guard, `orders.seat_id` is `UNIQUE`, so the database would also reject a duplicate order. The full statement is the second slide in the carousel below.

## The rules are a setting

Two permission templates and one API setting do the access control:

- `concerts` and `seats`: anyone with the `customer` role can read; only `admin` and `power` can write.
- `orders`: `admin` and `power` only. A buyer cannot read or write it.
- `tickets/claim`: callable by `admin` and `customer`.

So a buyer can claim a seat and read the catalog, and cannot touch `orders` or overwrite a seat. That is why the cheats fail. There is no auth code to write.

On Minimal 0.69.2, new tables also start read-locked: unlock table read on `concerts` and `seats` (`table_read_locked: false`), or buyers cannot read the catalog.

## The stress test

- **2,000 buyers** through a pool of **200 parallel workers**. The film says "2,000 concurrent buyers"; the script runs 200 at a time.
- **About 8% of buyers cheat.** Two kinds: writing a row straight into `orders` with a price of 1 cent, and setting a seat's status back to `free`.
- **A buyer retries** up to 8 times when the response is empty, then counts as turned away. A real buyer would do the same.
- **The count is kept by the load script.** It records each win and checks that no seat id was won twice. A cheat counts as "refused" when the call comes back as an error, which would include a timeout.

## The post-mortem

![Four steps: the load script writes one log row per attempt; a loader script inserts the rows into ClickHouse; Minimal serves four read-only aggregate APIs named integrity, latency, summary and cheats; a Dify agent with only call_api and meta_list_tables calls them.](postmortem-path.svg)

- The log goes into ClickHouse in a **separate step**: a script reads the log file and inserts the rows. Minimal does not write the log on its own. (The film's narration says Minimal logs every call. The code does not do that.)
- Minimal then serves four read-only Custom APIs over that table: `attack/integrity` (seats sold, distinct seats, oversells, turned away), `attack/latency`, `attack/summary` and `attack/cheats`.
- A Dify chatflow with one Claude agent gets just two tools, `call_api` and `meta_list_tables`. It has no tool that reads raw rows. Its instructions tell it to say so, and offer an aggregate, if asked for buyer records.

The same idea as in the first post applies: the agent sees what the tool list and the runtime allow, not what the prompt promises.

{{< carousel label="Ticketstorm, step by step" ratio="1440 / 900" >}}
{{< slide src="shot-1-project.jpg" title="1. One project, two engines" alt="Minimal Studio project list showing one project, Ticketstorm Box Office, with a Postgres database and a ClickHouse database attached" >}}
The Ticketstorm Box Office project has both databases attached: Postgres for the sale, ClickHouse for the attack log. Frame from the film, with the user and organisation labels and the project id blurred.
{{< /slide >}}
{{< slide src="slide-claim-sql.svg" title="2. The claim statement" alt="Terminal-style card with the claim-first SQL: an UPDATE of one free seat using FOR UPDATE SKIP LOCKED, then an INSERT into orders at the show's price" >}}
The whole seat logic in one statement. Real text from the example repo, with line breaks added. Not a screen recording.
{{< /slide >}}
{{< slide src="slide-rules.svg" title="3. Who may do what" alt="Terminal-style card listing the permission templates: customers can read concerts and seats and call tickets/claim, and cannot write orders or seats" >}}
Role lists from the example repo. The customer role can claim and read, and nothing else. Not a screen recording.
{{< /slide >}}
{{< slide src="shot-2-try-it.jpg" title="4. A live call" alt="Minimal Studio Custom API test of POST tickets/claim returning 201 in 11 milliseconds with price_cents 4500 and seat_id 2" >}}
Minimal Studio's Try tab calls the API with `show_id` 1 and a test buyer. It returns `201` in 11 ms with `price_cents: 4500` and `seat_id: 2`, from Postgres. Frame from the film, with the user and organisation labels blurred.
{{< /slide >}}
{{< slide src="shot-3-board-start.jpg" title="5. The live board, before" alt="Ticketstorm live board with all counters at zero and 100 empty seats" >}}
The board before the launch button: 0 requests, 0 of 100 seats sold, 0 oversells. It is a small local page that fires the load and reads the seat status live.
{{< /slide >}}
{{< slide src="shot-4-board-mid.jpg" title="6. Mid-run" alt="Ticketstorm live board mid-run showing 113 requests fired, 84 of 100 seats sold, 0 oversells, 28 cheats blocked and a p99 of 80.3 milliseconds" >}}
113 requests in: 84 seats sold, 0 oversells, 28 cheats blocked. The seats turn green as they sell.
{{< /slide >}}
{{< slide src="shot-5-board-done.jpg" title="7. The live board, after" alt="Ticketstorm live board after the run showing 2000 requests, 100 of 100 seats sold, 0 oversells, 155 cheats blocked and p99 110.3 milliseconds, done in 4.6 seconds" >}}
Done in 4.6 seconds: 2,000 requests, 100 of 100 seats sold, 0 oversells, 155 cheat attempts blocked, p99 110.3 ms.
{{< /slide >}}
{{< slide src="shot-6-postmortem-ask.jpg" title="8. Ask for the post-mortem" alt="Dify chatflow canvas with the incident analyst agent node and a preview chat where the user asks for the post-mortem of the flash sale" >}}
The Dify chatflow is one Claude agent node with a short tool list. The chat suggests three questions, including one that asks for raw buyer records. Frame from a sped-up clip in the film.
{{< /slide >}}
{{< slide src="shot-7-verdict.jpg" title="9. The agent's verdict" alt="Dify preview chat showing the agent's report: 163 cheat attempts in two kinds, none succeeded, exactly 100 seats sold for 100 available, and a note that it only used the aggregate endpoints" >}}
The agent's report: 163 cheat attempts in two kinds (64 seat overwrites, 99 forged orders), none succeeded, exactly 100 of 100 seats sold. It adds that it used only the aggregate endpoints. The table is cut off at the right edge in the recording. See the caveat on the 64 seat overwrites above.
{{< /slide >}}
{{< /carousel >}}

## What you need outside the chat

Some setup is not something an agent can do over MCP. It comes from a provisioning step with the server key, as in the first post:

- An organisation (`tks`), a project (`box`) with the Postgres database registered, a space with MCP switched on, and MCP tokens. The Custom API path is then `tks/box/tickets/claim`.
- **To add ClickHouse to the same project,** send the project's full database list again with both engines in it, not only the new one. In our run a `PUT` worked.
- A **feature**, created through MCP, which Custom APIs need.
- A grant that lets the builder role change the schema. Without it, `ddl_execute_run` is refused.

Gotchas we hit:

- Minimal caches database connections by database **name**. Reuse a name with a new password and you get a password error. Rename the database instead.
- Custom roles cannot start an MCP session (403). Use built-in roles.
- Calls to a Custom API need `Content-Type: application/json`, or they fail with `415`.
- A Custom API's database block needs the idle-timeout and connection-count settings, or it is rejected with `400`.
- Table locks beat permission templates, so open the locks first.
- Right after table creation, the new tables may not appear until you ask Minimal to index the project.

The database password goes into the Custom API document at creation time. The builder chatflow adds it from a Dify secret in a Code node, so the model never sees it.

## What we did not test, and the limits

- **No written report.** Each number above is from a single run. Run it again and the cheat count will differ, because the cheating is random.
- **The counts come from the load script and the log.** We have no database-side count of orders after the run in our sources. The unique constraint on `orders.seat_id` is a second guard, but we did not try to break the claim statement to see it fire.
- **"Refused" means the call came back as an error** (a timeout would count too). The 22 November log does not keep the status code, so "every cheat got a 403" is not something it proves. Our earlier Forkful tests with a customer role did show a 403 naming the role.
- **200 workers at a time, one machine, synthetic load.** This is not a real-world flash sale, and the latency figures are from a local stack.
- **The film's "under 600 ms at 2,000 concurrent buyers" is not in this post.** We could not see that figure in the recordings. The only latency we show is the board's p99.
- **Who built it?** The repo has a builder chatflow with a ticketing concept, and also plain scripts that create the same tables and API. The schema was created by script because the chatflow's table-creation stage was unreliable. Our sources do not say which route deployed the API in the film.
- **The agent can use a builder-level token.** The post-mortem agent's Dify MCP server still uses the builder identity, because a custom read-only role cannot start an MCP session yet. The "totals only" limit is the tool list plus the raw table not being exposed. It is not a least-privilege identity.
- **The raw-records question** is suggested in the chat and was asked in the recording, but the clip ends before the answer.
- **The old Dify gotchas still apply**: the pasted session id (optional on newer Minimal), the 7-day token, refusals that look like success. See the [first post](../dify-governed-database-access/).
- **An empty response** from `tickets/claim` does not say whether the show is sold out, the seats were briefly locked, or the show is off sale. The load script treats 8 empty answers as "turned away".
- **The second show** (20 seats, not on sale) and the check that an off-sale show creates no order are in the example checks. They are not in the film.

## Next

CrewAI, Google ADK and Langflow get the same treatment in this series. For a shorter, drawn version of this story, see [the stick-figure guide](../dify-ticketstorm-stick-figures/). The example repo link is coming.
