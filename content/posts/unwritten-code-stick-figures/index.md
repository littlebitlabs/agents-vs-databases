---
title: "The cost of unwritten code, in stick figures"
description: "The carrying-cost essay as a seven-panel comic: the meter on every line of code, the line that costs nothing, and the approval queue that must stay fast."
date: 2026-11-23
draft: false
tags: ["minimal", "tco", "explainer"]
series: ["Ripple Effects"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Your tables, Minimal and Code you never write boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [the full essay](../the-cost-of-code-you-never-write/). Seven panels, no spreadsheet. The full post has the argument, the caveats and the one verified number.

**The takeaway:** every line of code you write is billed again every year it exists. The line you never write is billed nothing — and with a governed runtime, most data-access lines go unwritten.

## 1. The meter

![Panel 1: an engineer says they wrote a line once; next to the line of code, yearly cards read year 1 read it, year 2 upgrade it, year 3 audit it, each with a dollar sign, and a note says the meter keeps running.](panel-1.svg)

You pay for a line of code once to write it, and then every year to keep it: it gets read, upgraded and audited for as long as the system lives.

## 2. The line with a $0 tag

![Panel 2: a person points at a dashed empty box labelled no line here, with a price tag reading zero dollars per year; a CFO with glasses calls it their favourite line.](panel-2.svg)

The line that was never written pays that same yearly bill at exactly zero. That is the whole trick: a governed runtime replaces most hand-written data-access code with configuration, so most of those lines never exist.

## 3. Most of the bill is maintenance

![Panel 3: a CFO explains that most of a system's bill is maintenance; a bar chart shows a small build slice and a long maintain bar labelled commonly 60 to 80 percent, with a footnote saying industry rule of thumb, not our measurement.](panel-3.svg)

An industry rule of thumb puts maintenance at 60–80% of software's lifetime cost — a rule of thumb, not our measurement. Maintenance tracks the code you own, so owning less code cuts the biggest slice of the bill.

## 4. The job that was never posted

![Panel 4: two founders say they never posted the plumbing job, next to a crossed-out job card reading JOB API plumbing marked never hired; Minimal, drawn as a guard, says the demo ran on the real database on day one.](panel-4.svg)

For a seed-stage team, the backend-plumbing hire is deferred or never made, and the first hires stay on product. The demo runs against the real database on day one, because the API layer is no longer on the critical path.

## 5. The pivot

![Panel 5: a whiteboard shows schema v1 crossed out, then v2 and v3; a person says they pivoted twice before it fit; cards next to Minimal read migration yes, rewrite no.](panel-5.svg)

Schema churn is highest before product-market fit. When a schema change does not invalidate a code layer, a pivot costs a migration, not a rewrite — so experiments stay cheap.

## 6. The CFO's favourite roadmap

![Panel 6: a CFO asks when forty tables can be exposed; an engineer answers that it is a permission decision, not a project; a card reads roadmap predictable.](panel-6.svg)

"Expose N tables" stops being an estimation risk. The roadmap gets predictable, and to a CFO predictability is worth as much as speed.

## 7. The caveat: keep the queue fast

![Panel 7: three people queue, one saying still waiting on approval; a worried approver holds a clipboard; a warning card reads slow queue equals backlog is back.](panel-7.svg)

The work does not vanish — it shifts to governance: which tables, which roles, which row scopes. If that approval queue is slow, the backlog is back in a new costume. The process must stay fast, or the savings leak away.

## What the comic leaves out

- **Evidence status:** the one verified number behind this story is **about 90% less code**. The 60–80% maintenance share is an industry rule of thumb, attributed as such. Everything else — headcount, pivots, roadmaps — is reasoning on the model, not a measured benchmark.
- **The other caveats:** platform knowledge concentrates in fewer people (the bus factor moves, it does not disappear), and the runtime is a vendor dependency — softened because your data and schema never leave your database, so reversing the choice means rewriting an access layer, not repatriating data.
- **Minimal**, the guard in panels 4 and 5, is [Littlebit Labs](https://littlebitlabs.com)' governed data-access runtime: REST and MCP over your existing databases.

Ready for the long version? [Read the full essay.](../the-cost-of-code-you-never-write/)
