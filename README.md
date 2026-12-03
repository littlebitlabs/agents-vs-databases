# Agents vs Databases — blog (staging)

Hugo + PaperMod site for the Minimal framework walkthroughs. This folder is a **staging copy**: the GTM repo is private, so the blog gets published from its own public repo. Nothing here is live.

## Layout
- `hugo.yaml`: site config (title, `baseURL`, menu, highlighting, YouTube privacy mode).
- `content/posts/<slug>/index.md`: one folder per post, with its images (such as SVG diagrams) beside it and referenced by relative path, so they work under the Pages subpath. New posts start with `draft: true`.
- `archetypes/default.md`: front-matter template for `hugo new`.
- **Finding posts:** the home intro links straight to the framework and interest tag pages; the menu has Search (client-side fuse.js over `index.json`, so it works on Pages with no server), Series, Tags and a compact Archive. Keep tags consistent when adding posts — one framework tag (`langgraph`, `dify`, `google adk`, `crewai`, `langflow`), plus topic tags; stick posts carry `explainer`.
- `layouts/shortcodes/`: `video`, `carousel`, `slide`. `assets/css/extended/blog.css` and `layouts/partials/extend_footer.html` hold their styles and the small carousel script (no libraries).
- `themes/PaperMod/`: theme, vendored (MIT, commit noted in `VENDORED.txt`).
- `.github/workflows/pages.yml`: builds with Hugo 0.170.1 and deploys to GitHub Pages on push to `main`. Drafts are never built.

## Preview locally
```bash
brew install hugo          # once
cd blog
hugo server -D             # -D shows drafts; open http://localhost:1313/agents-vs-databases/
```

## Write a post
1. Take the run guide: `prototypes/<framework>/steps.md` (branches: `docs/prototype-reports` for LangGraph and Dify; the ADK, Langflow and CrewAI branches for the others).
2. `hugo new posts/<framework>-<outcome>/index.md`, paste the guide in, then add an intro, the "what we did not test" section and the video.
3. Title under 60 characters, framework plus outcome. Description under 160. Tags: framework name, `mcp`, topic.
4. Building blocks (see the LangGraph post for live examples):
   - **Video:** `{{< video id="VIDEO_ID" title="..." >}}`. Loads from the privacy-enhanced YouTube domain. While `id="TODO"` nothing is shown, so a post can't ship a broken player by accident.
   - **Image or diagram:** put the file in the post's folder and use `![alt text](file.svg)`. Always write alt text.
   - **Cover image:** `cover.image` in front matter, 1200x630 PNG. It shows at the top of the post and is the social-share image.
   - **Carousel:** `{{< carousel label="..." ratio="1380 / 862" >}}` (`ratio` is optional, default `16 / 9`; set it to the images' width / height) around several `{{< slide src="file.png" title="..." alt="..." >}}caption text{{< /slide >}}`. It swipes, has arrows, dots and keyboard support, and works as a plain scrolling strip without JavaScript.
5. Sanitise: no internal branch names, no tokens, no private paths. Link the public example repo instead.

## Posts so far
| Post | Source | Notes |
| --- | --- | --- |
| `langgraph-governed-database-access` | `prototypes/langgraph/steps.md` (branch `docs/prototype-reports`) | Carousel slides are illustrations of the expected output |
| `dify-governed-database-access` | `prototypes/dify/steps.md` plus `proto/dify-builder-spike.md` (branches `docs/prototype-reports`, `claude/proto-dify-minimal-305534`) | Carousel uses the real screenshots from `proto/dify/screenshots/` (checked: no tokens or credentials visible). Diagrams are Dify-specific. The 93 s `forkful-demo.mp4` film exists on the Dify branch but is not uploaded, so the video slot is still a placeholder |
| `langgraph-stick-figures`, `dify-stick-figures` | The two full posts above | Short comic versions for newcomers. Each links to its full post, which stays unchanged. The three newer stories each have their own comic (listed with their full post). Panels are drawn by `source/stick-figures/` (run `python3 -I source/stick-figures/stick_scenes.py .` from `blog/`; edit the scenes there, not the SVGs) |
| `adk-governed-database-access` (+ `adk-stick-figures`) | `showcase/adk` README and code, `prototypes/adk/steps.md` and `report.md` (branches `claude/showcase-adk-minimal-e16e52`, `claude/proto-adk-minimal-e4eac9`) | Rosterly film. Carousel cards are built from the real take transcripts. The approvals in the saved takes came from `--yes`, and the film's terminal scenes are replays (both stated in the post) |
| `adk-injection-gauntlet` (+ `adk-injection-stick-figures`) | `showcase/adk/gauntlet` | Two layers: the model refused, then a no-model "compromised agent" was refused by Minimal. The "Layer 1 only" side of one diagram is drawn from the design, not run. Scoreboard covers a 3-minute window mixing both runs (stated) |
| `adk-revenue-war-room` (+ `adk-war-room-stick-figures`) | `showcase/adk/warroom` | Uses cropped Studio stills 16, 17, 19, 20. Stills 06 to 10 (host and password) are never used. The 403s on screen come from a no-model probe (stated). Figures follow the transcript ($374K, not $375K) |
| `dify-ticketstorm` (+ `dify-ticketstorm-stick-figures`) | Dify branch code, chatflow files and the film frames. **No written report exists** | Numbers (2,000 fired, 100 of 100 sold, 0 oversold, 155 blocked, 163 cheats) come from film frames. The post notes where the film and the code disagree (order id, 200 workers, log loading) |
| `dify-forkful-insights` (+ `dify-insights-stick-figures`) | Dify branch code, chatflow file and the `v2` film frames. **No written report exists** | Final film is `forkful-insights-v2.mp4` (106 s). Answers and numbers are single recorded runs. The definition id in slide 3 is covered by a box |
| `crewai-governed-database-access` (+ `crewai-stick-figures`) | `prototypes/crewai/steps.md`, `report.md` and the run scripts (branch `claude/proto-crewai-minimal-e0d97b`) | No film. Scripted stand-in model (stated). Carousel cards are illustrations built from the expected-output table |
| `langflow-governed-database-access` (+ `langflow-stick-figures`) | `prototypes/langflow/steps.md`, `report.md` and the component code (branch `claude/proto-langflow-minimal-c3b187`) | No film. No Agent/LLM run; the UI path was driven by script (both stated). Carousel cards are illustrations built from the expected-output table |
| `minimal-setup-quick-start` (+ `minimal-setup-stick-figures`) | The public [minimal-setup](https://github.com/littlebitlabs/minimal-setup) README and CHANGELOG | The "run Minimal first" step as its own post. Repo's "(not tested)" marks kept. Carousel cards are illustrations from the repo's documented commands |
| `minimal-pitstop-self-hosted` (+ `pitstop-stick-figures`) | The public [minimal-pitstop](https://github.com/littlebitlabs/minimal-pitstop) README and getting-started guide | Written from the repo's documents, not a fresh run (stated in the post). Compose 0.4.0. Carousel cards are illustrations from the documented commands |
| `one-decoupling-many-ripples`, `the-cost-of-code-you-never-write`, `governed-path-easiest-path` (each + a stick post) | Gowtham's ripple-effects positioning notes (2026-11-23; the notes themselves say "reasoning chains, not verified facts") | **Essays**, series "Ripple Effects": no run behind them, so no video/carousel/versions. The one quoted number is "about 90% less code"; every other claim is worded as reasoning on the model, and each essay carries an "honest limits" section |

## Logos and icons
- **LangGraph, CrewAI, Dify, Langflow, PostgreSQL, ClickHouse:** single-path SVGs from [Simple Icons](https://simpleicons.org) (CC0 files, brand colours from its data), pasted into the diagrams as inline paths so they work when an SVG is shown as an image.
- **Google ADK:** the official logo from `adk.dev/assets/agent-development-kit.png`, downscaled to 96px and embedded as a data URI.
- **Littlebit Labs and Minimal:** both use the triskelion mark supplied by Gowtham (`source/littlebit-logo-1024.png`, transparent PNG). It appears on the Minimal nodes in the three diagrams and the cover, the cover byline, the site header (`assets/logo.png`) and the favicons (`static/`). If Minimal gets its own mark later, swap the `<image>` on the Minimal nodes only.
- The marks belong to their owners and are used only to name the tools shown. Simple Icons flags the Dify icon as covered by Dify's own licence terms (https://dify.ai/end-user-license-agreement): read it before publishing.
- **Cover image sources:** `source/cover.svg` (LangGraph) and `source/cover-dify.svg` (Dify; uses the Dify wordmark in white). To rebuild the PNG on macOS: `qlmanage -t -s 1200 -o /tmp/cover source/cover.svg`, then crop the white padding with `sips --cropToHeightWidth 630 1200 --cropOffset 285 0 <png> --out content/posts/<slug>/cover.png`.

## Before a post goes public (checklist)
- [ ] Logo usage reviewed (Dify's licence terms in particular).
- [ ] Gowtham has read it and set `draft: false` (or approved the PR that does).
- [ ] No references to the private GTM repo or `claude/...` branches.
- [ ] Code runs from a clean checkout of the public example repo.
- [ ] Video is public (not Unlisted-only) and the embed ID is filled in (no `id="TODO"` left).
- [ ] The four carousel images in the LangGraph post are illustrations drawn from the expected-output table, not real captures. Replace them with real terminal screenshots from a run, or keep the "illustration" label.
- [ ] Claims about limits match the latest report (the LangGraph post states the admin-only session rule; confirm that is what you want said publicly).

## One-time publish (Gowtham runs these; nothing here was run)
1. Copy the folder out and create the public repo:
   ```bash
   cp -R blog ~/agents-vs-databases && cd ~/agents-vs-databases
   git init -b main && git add . && git commit -m "feat: initial blog scaffold"
   gh repo create littlebitlabs/agents-vs-databases --public --source=. --push
   ```
2. Turn on Pages from Actions (or: repo Settings → Pages → Source: GitHub Actions):
   ```bash
   gh api -X POST repos/littlebitlabs/agents-vs-databases/pages -f build_type=workflow
   ```
3. If the first workflow run failed because Pages was not on yet, re-run it:
   ```bash
   gh workflow run pages.yml -R littlebitlabs/agents-vs-databases
   ```
4. Site is at `https://littlebitlabs.github.io/agents-vs-databases/`.

## Publishing a post after that
Branch `post/<slug>` in the public repo, add or edit the file, set `draft: false`, open a PR, merge it. The merge to `main` is the publish step; nothing else goes live.

## Custom domain (`blog.littlebitlabs.com`), before any cross-posting
1. DNS: add a `CNAME` record, host `blog`, value `littlebitlabs.github.io`.
2. Repo Settings → Pages → Custom domain: `blog.littlebitlabs.com`, then tick **Enforce HTTPS** once the certificate is issued.
3. Update `baseURL` in `hugo.yaml` to `https://blog.littlebitlabs.com/` (CI already takes the URL from Pages; this keeps local builds matching).

## Cross-posting to dev.to
- Publish on the blog first and wait until the post is live.
- In dev.to, paste the Markdown and set the front matter `canonical_url:` to the blog post URL, so search credit goes to the blog.
- Relative image paths do not work on dev.to: change each to the full blog URL of the image.

## SEO already handled
Per-post `<title>` and meta description, canonical link, `sitemap.xml`, `robots.txt`, RSS (`/index.xml`). After going live, submit the sitemap once in Google Search Console.

## Open questions before anything goes public
- **Minimal build in the Dify recordings:** the Studio screens show `v0.191.0` in their footer. That may be Studio's own version (Studio is released separately), but nothing in the sources confirms it. The Insights and Ticketstorm posts say the runtime build was not recorded.
- ~~**Pitstop version:** the demo stack ran 0.4.0, while the public minimal-pitstop README pins 0.3.6.~~ Resolved 2026-11-23: the public README now pins 0.4.0, matching the demo.
- **Videos:** a post with `{{< video id="TODO" >}}` shows nothing there until the ID is filled in.
- **Example repos:** the posts say "example repo (link coming)" until the scripts move to a public repo.
- **Fake sender and names:** the Gauntlet's ticket card shows a synthetic sender label (`billing@partner`); rename it if you prefer.
