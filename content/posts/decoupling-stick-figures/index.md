---
title: "One decoupling, many ripples: the stick-figure version"
description: "The decoupling essay as a seven-panel comic: the handler factory, the one engine, the shrunken PR, the 3 a.m. pager and the one-basket caveat."
date: 2026-11-23
draft: false
tags: ["minimal", "architecture", "explainer"]
series: ["Ripple Effects"]
author: "Littlebit Labs"
cover:
  image: "cover.png"
  alt: "Schema, Minimal and Decisions, not code boxes joined by arrows, under the post title"
  relative: true
ShowToc: false
---

This is the short, drawn version of [the full essay](../one-decoupling-many-ripples/). Seven panels, no code. The essay has the reasoning and the caveats in full.

**The takeaway:** In a conventional stack every new table spawns a pile of code. With one engine serving every table, a new table is just a decision — and the savings ripple from reviews to deploys to the 3 a.m. pager.

## 1. The handler factory

![Panel 1: a worried stick figure labelled Backend dev says a new table means six new piles of code, every time; a stack of cards reads routes, handlers, DTOs, validations, tests, docs, with a note saying for every table; a database stands at the right.](panel-1.svg)

In most stacks, code is what a schema produces. Every new table adds its own routes, handlers, data-transfer objects, validations, tests and docs. The schema grows, and the codebase grows with it.

## 2. The one engine

![Panel 2: a stick figure labelled You announces a new table called invoices; the Minimal guard replies that the whole decision is who may read it; a small table icon with a green check sits beside the database.](panel-2.svg)

With [Minimal](https://littlebitlabs.com), one engine serves every table. A new table produces metadata and one permission decision — who may read it, who may write it — not a new pile of code.

## 3. The shrunken PR

![Panel 3: a reviewer with glasses says they can read this one before their coffee cools; a tall stack of plumbing cards is labelled the old PR, and a small dark card with a four-line permission diff and a green check is labelled the new PR.](panel-3.svg)

The pull request for "expose this table" stops being six files of plumbing and becomes a few lines of configuration. The reviewer reads intent — which table, which roles — instead of boilerplate.

## 4. One rulebook

![Panel 4: a wall of small handler squares with two red crosses is labelled the same bug, fixed 400 times; the Minimal guard holds up one rulebook and says a bug is fixed once, for every table.](panel-4.svg)

Hand-written handlers carry the same bug in many places, and each copy is fixed separately as it is found. An engine bug is fixed once, centrally, for every table at the same time.

## 5. The pager at 3 a.m.

![Panel 5: under a crescent moon, a startled on-call stick figure holding a pager asks which of the 900 handlers is paging; the Minimal guard answers one code path, one place to look.](panel-5.svg)

With many bespoke services, incident diagnosis starts with a search. With one engine there is one performance profile, one log shape, one runbook — and one place to look.

## 6. All the eggs, one basket

![Panel 6: the Minimal guard carries a basket of eggs and says all the eggs are in one basket, so the basket is watched very carefully; a flat-faced stick figure labelled You notes fewer, bigger failure modes; a card reads one engine.](panel-6.svg)

The honest caveat: risk concentrates. One engine fault affects every table at once. You get fewer, more systematic failure modes — not fewer failures, full stop — and the engine becomes the thing you watch hardest.

## 7. What it buys

![Panel 7: a happy stick figure labelled You, the dev says the plumbing is off their desk and they build the product now; a green card reads your product; the Minimal guard says it will mind the tables, next to the database.](panel-7.svg)

The freed time does not vanish. It moves to the code that actually differentiates the product, while the engine keeps every table behaving the same way.

## What the comic leaves out

- **Evidence status:** this comic is reasoning on a cost model, not a benchmark. The one verified number behind it is **about 90% less code** for the data-access layer; figures like "400 handlers" and "900 handlers" are rhetorical, not measurements.
- **The work shifts, it does not vanish:** someone still decides which tables, which roles, which row scopes. That governance work is real, and the approval process has to stay fast.
- The full essay carries the caveats in detail, and the [LangGraph walkthrough](../langgraph-governed-database-access/) shows the mechanism actually running.

Want the full argument? [Read the essay.](../one-decoupling-many-ripples/)
