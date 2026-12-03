---
title: "The cost of the code you never write"
description: "Owned code is a perpetuity: read, upgraded and re-audited every year. An essay on what that annuity costs, and what leaves the bill when code goes unwritten."
date: 2026-11-23
draft: false
tags: ["minimal", "tco", "essay"]
series: ["Ripple Effects"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "A ledger comparing a written line of code, billed every year, with an unwritten line costing zero, under the post title"
  relative: true
---

An unwritten line of code costs nothing. Not nothing once — nothing every year, for as long as the system lives. That is the whole essay. The rest is working out what the opposite costs: the line you do write, and then own.

This is an essay, not a walkthrough. It is part of a short series about what changes when data access stops being hand-written code and becomes configuration on a governed runtime — in our case [Minimal](https://littlebitlabs.com), Littlebit Labs' data-access runtime, which serves REST and MCP (Model Context Protocol) over your existing databases. The argument is framework-neutral, and it is honest about its evidence: one number here is verified — **about 90% less code**. Everything else is reasoning on the model, and we say so where it matters.

## The takeaway: with and without Minimal

| | Without Minimal | With Minimal |
| --- | --- | --- |
| **A new table costs** | Routes, handlers, tests, docs and a deploy | A permission decision |
| **Code you carry** | Grows with the schema | Near-constant (about 90% less, the one verified number) |
| **The maintenance bill** | Grows with every line you own | Falls with every line you never wrote |
| **Tooling priced per repo or service** | More seats, more agents, more scans | A smaller footprint |
| **Audit preparation** | Evidence gathering across teams | Query the audit record |
| **"Expose N tables" on the roadmap** | An estimation risk | A near-flat line item |

**What Minimal adds:** it does not make a line of code cheaper to maintain. It removes most of the lines. If maintenance dominates lifetime cost, the cheapest code to carry is the code that was never written.

## A line of code is a perpetuity

When a line merges, you do not pay for it once. You start paying rent on it:

- It is **read** many more times than it was written — by reviewers, by new hires, by whoever debugs it at 2 a.m.
- It is **migrated** across every framework and language upgrade the codebase goes through.
- It is **re-certified** at every audit, pen test and security review that prices its work by surface.
- It is **patched** when its dependencies turn up in a CVE (a published vulnerability) feed.

None of those payments is optional, and none of them ends. The unwritten line pays the same annuity at exactly zero.

![Ledger diagram: a written line of code is billed every year — read and patched, migrated across an upgrade, re-certified at an audit — while the line that was never written is billed zero, every year.](ledger.svg)

There is an industry rule of thumb that maintenance makes up most of software's lifetime cost — commonly put at 60–80%. That is a rule of thumb, not our measurement. But maintenance effort tracks the amount of code you own, so if the rule is even roughly right, cutting owned code cuts the *dominant* term of total cost of ownership, not a side dish.

Why does a governed runtime cut it? Because conventional stacks couple code volume to schema size: every table adds routes, handlers, validations, tests and docs. Code is the product of schema growth. When the access layer is one engine plus configuration, schema growth produces **metadata and decisions**, not artifacts. Anything priced per line or per endpoint collapses toward a fixed cost.

## One measured number, four currencies

The one figure we will put a number on: **about 90% less code**. It is the only verified number in this essay, and we will not turn it into a cost multiple — cost is not linear in lines, and we have not benchmarked spend. What we can say is structural: each removed line exits the annuity above.

The same conversion shows up on ledgers that are not denominated in code at all:

![Diagram: four currencies — code, coordination, risk and attention — are variable costs that grow with the schema on a conventional stack, and near-fixed costs on a governed runtime.](four-currencies.svg)

- **Code:** per-table plumbing becomes per-table configuration.
- **Coordination:** exposing data stops queueing behind the backend team; the backlog is itself a coordination cost.
- **Risk:** change is the main cause of outages, and routine schema changes stop needing a deploy.
- **Attention:** reviewers read a small configuration diff and judge intent, instead of skimming the four-hundredth identical handler.

Conventional stacks make data access a variable cost in all four currencies at once. The decoupling converts all four toward fixed costs. Most of the ripples in this series are that one conversion, showing up on a different team's ledger.

## The infrastructure bill

The hardware story is the easiest to state cautiously: a single lean runtime over the database uses **less at rest than a fleet of conventional backend services**, each carrying its own framework, connection pool and idle memory. We have not published a benchmark, so we leave it at that — lower resource use than conventional backends, scaling as one unit.

The second-order effects are where finance notices:

- **Fewer services → fewer containers → smaller orchestration clusters.** You stop paying for the fleet's overhead, not just its peaks.
- **Smaller observability bills.** Log ingestion and monitoring are often priced per gigabyte. One uniform code path emits one log shape, which also compresses and samples well.
- **Near-constant CI/CD.** Pipelines scale with code volume — compile time, test matrix, artifact size. Near-constant code means near-constant pipeline cost no matter how large the schema grows.
- **Fewer third-party dependencies**, so fewer CVE patch cycles and supply-chain reviews.
- **Tooling priced per seat, per repo or per service** — static-analysis scanners, APM (application performance monitoring) agents, artifact registries — shrinks with the footprint.
- **Audit and compliance prep** stops being evidence-gathering across teams. A uniform layer with built-in permissioning writes an audit row per call, so the evidence is a query. Compliance preparation time is a real, billable line.

## Startup economics

For a small team the argument is not about trimming a bill. It is about which bills never start.

![Timeline diagram: on a conventional stack the first demo waits behind designing the schema, building the API layer and deploying it; with a governed runtime the schema plus a permission decision put the demo against the real database on day one.](startup-timeline.svg)

- **Headcount deferral.** The backend-plumbing role is deferred or never hired, and the first hires stay on product. For a seed-stage team, one avoided hire is often the whole infrastructure budget.
- **Time to first customer.** The API layer leaves the critical path. The demo works against the real database on day one.
- **Pivot cost.** Schema churn is highest before product-market fit. When a schema change does not invalidate a code layer, a pivot costs a migration, not a rewrite. Low sunk cost in plumbing makes experiments cheap, and cheap experiments are more shots on goal.
- **Bus factor.** No tribal plumbing knowledge locked in one early engineer's head. (The honest version of this point is below — the risk moves rather than vanishes.)

## What a CFO sees

- **Estimate variance collapses.** "Expose N tables" stops being an estimation risk, so the roadmap gets predictable. To a CFO, predictability is worth as much as speed.
- **M&A due diligence.** A small, uniform codebase is cheaper to diligence and to integrate. Code volume is a real line item in acquisition cost.
- **Disaster recovery and environments.** Fewer moving parts to replicate in DR and staging; environment drift — the classic "works in staging" failure — shrinks with the artifact count.
- **Energy and ESG.** Lower resource use is also a watts-and-carbon claim, reportable to sustainability-minded buyers.

## People are a cost line too

- **Retention.** Nobody resigns over interesting work; plenty quit over writing the four-hundredth handler. Reducing boring code is a morale and attrition lever, and attrition is one of the most expensive line items an engineering organisation has.
- **Hiring profile.** The role shifts from "CRUD framework experience" to domain knowledge and data modeling — a wider, often cheaper talent pool, and a role upgrade for the people who own the schema.

## The honest limits

This is positioning built on one measured number and a lot of reasoning. The caveats are part of the story:

- **The work does not vanish — it shifts to governance.** Which tables, which roles, which row scopes. That is cheaper and safer work, but it is real, and it has a failure mode: if the approval queue is slow, you have recreated the backlog in a new costume. The governance process must be fast, or the savings leak away.
- **The bus factor moves rather than disappears.** Platform and governance knowledge pools in fewer people. You trade tribal plumbing knowledge for concentrated platform skill, and you have to staff for that.
- **Vendor dependency is real**, softened by the exit story: your data and your schema never leave your database. Reversing the decision means rewriting an access layer, not repatriating data.
- **No measured cost benchmark yet.** "About 90% less code" is the verified figure; the 60–80% maintenance share is an industry rule of thumb; everything priced in dollars above is reasoning on the model. Until there is a benchmark, the prose stays at "the code barely moves".

## Next

- The sibling essays: [one decoupling, many ripples](../one-decoupling-many-ripples/) on the mechanism, and [the governed path as the easiest path](../governed-path-easiest-path/) on what that does to shadow IT.
- Want to test the premise instead of reading about it? [Run Minimal in about ten minutes](../minimal-setup-quick-start/).
- The short, drawn version of this essay: [the cost of unwritten code, in stick figures](../unwritten-code-stick-figures/).
