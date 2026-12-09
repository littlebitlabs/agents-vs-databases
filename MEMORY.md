# MEMORY.md — Agents vs Databases Persistent Memory
# APPEND ONLY — read at the start of every session

## 2026-12-08
- What was built: `source/stick-figures/covers.py`, the 1200x630 preview images for the comics.
- Key decisions & why: comic covers copy the article covers' look, so shared links look like one site.
- Gotchas: a push to `main` publishes the site. A `file://` baseURL makes Hugo drop image URLs (`#ZgotmplZ`) in local previews.
- Patterns: run `python3 source/stick-figures/covers.py . <slug>` after adding a comic, then add the `cover:` block.
- What did NOT work: previewing the built site straight from `file://`.
- Env notes: Hugo 0.170.1, same as CI. `CHROME=<path>` picks another browser for covers.py; `pngquant` keeps covers near 60 KB.

## 2026-12-08 (later)
- Key decisions & why: write "no sign-in code", not "no auth code" or "never sees a token": the engine checks its own access tokens, and a gateway can pass the caller's credential on to it.
- Gotchas: 7 days is the demo's token lifetime, not a default. Tell readers to set `expires_in_days`.
- Patterns: when a claim changes, search the drawings and the scripts that draw them, not only the posts.

## 2026-12-08 (Pitstop posts)
- What was built: three posts under `content/posts/pitstop-*`, written from the guides in the public minimal-pitstop repo.
- Patterns: `covers.py` also draws post covers; only `-stick-figures` slugs get "COMIC".
- Gotchas: shrink screenshots with pngquant. A new Pitstop database is readable by every role until each table gets a permission template.

## 2026-12-09
- Key decisions & why: take license and price wording from https://littlebitlabs.com/pricing. Minimal Core has a free license that stays free, so do not call it a trial.
- Gotchas: "trial" is still right for other vendors' cloud services and for the `X-Trial-Slug` header.
- Gotchas: do not write "hard stop" for the free license; the pricing page does not say what happens above 50,000 requests during the beta.
- Key decisions & why: the quick start and its comic keep the "trial license" line, as in the minimal-setup README. Owner decided on 2026-12-09; do not change it.

## 2026-12-09 (diagrams)
- What was built: `source/pitstop/diagrams.py` writes `before.svg` and `after.svg` into two Pitstop posts.
- Key decisions & why: same tiers, names and colours as Pitstop's own tier picture, so readers see one architecture. Green is what changes.
- Patterns: change the script and run it again; do not edit the SVG files by hand.
