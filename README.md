# Agents vs Databases

Source for the blog at **https://littlebitlabs.github.io/agents-vs-databases/** — walkthroughs, load tests and comics about agent frameworks (LangGraph, Dify, Google ADK, CrewAI, Langflow) working against databases governed by [Minimal](https://github.com/littlebitlabs/minimal-pitstop).

Built with [Hugo](https://gohugo.io) and the [PaperMod](https://github.com/adityatelange/hugo-PaperMod) theme (vendored under `themes/PaperMod/`, MIT; the exact commit is noted in `VENDORED.txt`). A push to `main` deploys to GitHub Pages via `.github/workflows/pages.yml`.

## Run locally

```bash
brew install hugo    # once
hugo server -D       # -D shows drafts; open http://localhost:1313/agents-vs-databases/
```

## Layout

- `content/posts/<slug>/index.md` — one folder per post, images beside it, referenced by relative path.
- `layouts/shortcodes/` — `video`, `carousel`, `slide`. Styles and the small carousel script live in `assets/css/extended/blog.css` and `layouts/partials/extend_footer.html` (no libraries).
- `source/stick-figures/` — the comic panels are drawn by these scripts; edit the scenes there, not the SVGs. `covers.py` there draws the comics' preview images (needs Chrome).
- `hugo.yaml` — site config. Posts start with `draft: true`; drafts are never built.

## Logos

Framework and database marks belong to their owners and are used only to name the tools shown. Most are single-path SVGs from [Simple Icons](https://simpleicons.org); the Dify icon is covered by [Dify's licence terms](https://dify.ai/end-user-license-agreement).
