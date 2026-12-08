# MEMORY.md — Agents vs Databases Persistent Memory
# APPEND ONLY — read at the start of every session

## 2026-12-08
- What was built: `source/stick-figures/covers.py`, the 1200x630 preview images for the comics.
- Key decisions & why: comic covers copy the article covers' look, so shared links look like one site.
- Gotchas: a push to `main` publishes the site. A `file://` baseURL makes Hugo drop image URLs (`#ZgotmplZ`) in local previews.
- Patterns: run `python3 source/stick-figures/covers.py . <slug>` after adding a comic, then add the `cover:` block.
- What did NOT work: previewing the built site straight from `file://`.
- Env notes: Hugo 0.170.1, same as CI. `CHROME=<path>` picks another browser for covers.py; `pngquant` keeps covers near 60 KB.
