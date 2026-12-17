"""Preview images (1200x630) for the comics and some posts, in the same look as source/cover-*.svg.

    python3 source/stick-figures/covers.py . [slug ...]

Writes source/cover-<slug>.svg and renders content/posts/<slug>/cover.png with headless Chrome.
Set CHROME to use another Chrome-based browser. pngquant, if installed, shrinks the PNGs.
"""
import base64, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from xml.sax.saxutils import escape

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
LOGOS = Path(__file__).resolve().parent.parent / "logos"
FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif"


def box(label, icon=None, main=False):
    return {"label": label, "icon": icon, "main": main or icon == "minimal"}


MINIMAL, DATABASE = box("Minimal", "minimal"), box("Database")
AGENTS, AUTH, RIPPLE = "AGENTS VS DATABASES", "INSIDE THE AUTH STACK", "RIPPLE EFFECTS"
DIFY, CLICKHOUSE = box("", "dify"), box("ClickHouse", "clickhouse")
GUIDE = "A stick-figure guide to"

# slug: (series, title lines, boxes from left to right)
COVERS = {
    "minimal-on-mariadb": (AGENTS, ["Connect AI agents to", "MariaDB with Minimal:", "answers, not tables"],
                           [box("AI agent"), MINIMAL, box("MariaDB", "mariadb")]),
    "cloud-mariadb": (AGENTS, ["Connect AI agents to", "MariaDB Cloud with Minimal:", "answers, not tables"],
                      [box("AI agent"), MINIMAL, box("MariaDB Cloud", "mariadb")]),
    "mariadb-table-history": (AGENTS, ["Give AI agents answers", "from MariaDB's history,", "with Minimal"],
                              [box("AI agent"), MINIMAL, box("MariaDB (history)", "mariadb")]),
    "mariadb-vector-search": (AGENTS, ["Let AI agents search", "MariaDB Cloud by meaning,", "with Minimal"],
                              [box("AI agent"), MINIMAL, box("MariaDB Cloud (vectors)", "mariadb")]),
    "pitstop-make-it-yours": (AGENTS, ["Make Pitstop yours:", "serve your own", "database"],
                              [box("Your database"), MINIMAL, box("Your API")]),
    "pitstop-admin-over-tunnel": (AGENTS, ["Administer Pitstop", "through a private", "port"],
                                  [box("Studio"), box("Tunnel"), MINIMAL]),
    "pitstop-bring-your-own-identity": (AGENTS, ["Bring your own", "sign-in to Pitstop"],
                                        [box("Your provider"), box("Pitstop"), MINIMAL]),
    "adk-injection-stick-figures": (AGENTS, ["A stick-figure guide to", "prompt injection", "and your database"],
                                    [box("ADK agent", "adk"), MINIMAL, DATABASE]),
    "langgraph-stick-figures": (AGENTS, ["A stick-figure guide to", "giving a LangGraph", "agent a database"],
                                [box("Agent"), MINIMAL, DATABASE]),
    "adk-stick-figures": (AGENTS, [GUIDE, "giving an ADK agent", "a database"],
                          [box("Google ADK", "adk"), MINIMAL, DATABASE]),
    "adk-war-room-stick-figures": (AGENTS, [GUIDE, "an AI revenue", "war room"],
                                   [box("3 ADK agents", "adk"), MINIMAL, CLICKHOUSE]),
    "crewai-stick-figures": (AGENTS, [GUIDE, "giving a CrewAI crew", "a database"],
                             [box("CrewAI", "crewai"), MINIMAL, DATABASE]),
    "dify-stick-figures": (AGENTS, [GUIDE, "giving a Dify workflow", "a database"], [DIFY, MINIMAL, DATABASE]),
    "dify-insights-stick-figures": (AGENTS, [GUIDE, "Dify analytics", "without the emails"],
                                    [DIFY, MINIMAL, CLICKHOUSE]),
    "dify-ticketstorm-stick-figures": (AGENTS, [GUIDE, "a 2,000-bot", "flash sale"],
                                       [DIFY, MINIMAL, box("Postgres", "postgresql"), CLICKHOUSE]),
    "langflow-stick-figures": (AGENTS, [GUIDE, "giving a Langflow flow", "a database"],
                               [box("Langflow", "langflow"), MINIMAL, DATABASE]),
    "minimal-setup-stick-figures": (AGENTS, [GUIDE, "running Minimal", "yourself"],
                                    [box("You", "terminal"), MINIMAL, DATABASE]),
    "pitstop-stick-figures": (AGENTS, [GUIDE, "self-hosting Minimal"],
                              [box("One compose\nfile"), MINIMAL, box("Sign-in, TLS,\ndata, app")]),
    "inside-the-auth-stack-stick-figures": (AUTH, [GUIDE, "the auth stack: one", "request, end to end"],
                                            [box("Agent"), box("Gateway"), MINIMAL, DATABASE]),
    "auth-stack-gateway-stick-figures": (AUTH, [GUIDE, "the gateway"], [box("Agent"), box("Gateway"), MINIMAL]),
    "auth-stack-identity-provider-stick-figures": (AUTH, [GUIDE, "the identity provider"],
                                                   [box("Okta, Auth0,\nEntra ID"), box("Resolver"), MINIMAL]),
    "auth-stack-resolver-stick-figures": (AUTH, [GUIDE, "the resolver"], [box("Token"), box("Resolver"), MINIMAL]),
    "auth-stack-workspace-store-stick-figures": (AUTH, [GUIDE, "the workspace store"],
                                                 [box("Gateway"), box("Resolver", main=True), box("Postgres", "postgresql")]),
    "auth-stack-minimal-engine-stick-figures": (AUTH, [GUIDE, "the Minimal engine"], [box("Gateway"), MINIMAL, DATABASE]),
    "auth-stack-non-human-callers-stick-figures": (AUTH, [GUIDE, "non-human callers"],
                                                   [box("Agents, CI,\nscripts"), box("Gateway"), MINIMAL]),
    "decoupling-stick-figures": (RIPPLE, ["One decoupling,", "many ripples: the", "stick-figure version"],
                                 [box("Schema"), MINIMAL, box("Decisions, not code")]),
    "governed-path-stick-figures": (RIPPLE, [GUIDE, "the governed path"], [box("One decision"), MINIMAL, DATABASE]),
    "unwritten-code-stick-figures": (RIPPLE, ["The cost of", "unwritten code,", "in stick figures"],
                                     [box("Your tables"), MINIMAL, box("Code you\nnever write")]),
}


def png_image(name, x, y, size):
    data = base64.b64encode((LOGOS / name).read_bytes()).decode()
    return f'<image href="data:image/png;base64,{data}" x="{x}" y="{y}" width="{size}" height="{size}"/>'


def svg_mark(name, x, y, size, fill):
    path = re.search(r' d="([^"]+)"', (LOGOS / f"{name}.svg").read_text()).group(1)
    return f'<path transform="translate({x},{y}) scale({size / 24:.4f})" fill="{fill}" d="{path}"/>'


def icon_svg(name, x, y):
    """A 44px icon with its top left corner at x, y."""
    if name == "minimal":
        return png_image("triskelion-112.png", x, y, 44)
    if name == "adk":
        return png_image("google-adk-96.png", x + 4, y + 4, 36)
    if name == "terminal":
        return (f'<rect x="{x}" y="{y}" width="44" height="44" rx="8" fill="#0f172a" stroke="#94a3b8" stroke-width="2"/>'
                f'<path d="M{x+9} {y+13} l9 9 -9 9" fill="none" stroke="#4ade80" stroke-width="3.5" stroke-linecap="round"/>'
                f'<line x1="{x+23}" y1="{y+31}" x2="{x+35}" y2="{y+31}" stroke="#e2e8f0" stroke-width="3.5" stroke-linecap="round"/>')
    fills = {"crewai": "#FF5A50", "clickhouse": "#FFCC01"}
    return svg_mark(name, x + 2, y + 2, 40, fills.get(name, "#ffffff"))


def box_svg(b, x, w):
    fill, edge = ("#4f46e5", "#a5b4fc") if b["main"] else ("#1e293b", "#64748b")
    out = [f'<rect x="{x}" y="430" width="{w}" height="86" rx="16" fill="{fill}" stroke="{edge}" stroke-width="2"/>']
    if b["icon"] == "dify":  # the Dify mark is its own wordmark
        return out[0] + svg_mark("dify", x + w / 2 - 42, 431, 84, "#ffffff")
    lines = b["label"].split("\n")
    text_w = 14 * max(map(len, lines))
    tx, anchor = x + w / 2, "middle"
    if b["icon"]:
        left = x + (w - text_w - 56) / 2
        out.append(icon_svg(b["icon"], left, 451))
        tx, anchor = left + 56, "start"
    for i, s in enumerate(lines):
        y = 483 if len(lines) == 1 else 474 + 30 * i
        out.append(f'<text x="{tx}" y="{y}" text-anchor="{anchor}" fill="#ffffff">{escape(s)}</text>')
    return "".join(out)


def row_svg(boxes):
    narrow, gap = (200, 50) if len(boxes) > 3 else (230, 100)
    out, x = [], 80
    for i, b in enumerate(boxes):
        longest = max(map(len, b["label"].split("\n")))
        w = max(narrow, 14 * longest + (56 if b["icon"] else 0) + 48)
        if i:
            out.append(f'<path d="M{x - gap} 473 H{x - 5}" stroke="#a5b4fc" stroke-width="3" fill="none" marker-end="url(#a)"/>')
        out.append(box_svg(b, x, w))
        x += w + gap
    return "\n    ".join(out)


def cover(series, title, boxes):
    heading = "\n  ".join(f'<text x="80" y="{200 + 75 * i}" fill="#ffffff" font-size="64" font-weight="700">{escape(s)}</text>'
                          for i, s in enumerate(title))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" font-family="{FONT}">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0f172a"/><stop offset="1" stop-color="#312e81"/></linearGradient>
    <marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="#a5b4fc"/></marker>
  </defs>
  <rect width="1200" height="630" fill="url(#g)"/>
  <text x="80" y="110" fill="#a5b4fc" font-size="28" font-weight="600" letter-spacing="2">{series}</text>
  {heading}
  <g font-size="26" font-weight="600">
    {row_svg(boxes)}
  </g>
  {png_image("triskelion-112.png", 80, 542, 56)}
  <text x="150" y="580" fill="#94a3b8" font-size="24">Littlebit Labs</text>
</svg>
'''


def render(svg, png):
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([CHROME, "--headless", "--hide-scrollbars", "--force-device-scale-factor=1",
                        "--window-size=1200,630", f"--user-data-dir={profile}",
                        f"--screenshot={png}", svg.as_uri()], check=True, capture_output=True, timeout=60)
    if shutil.which("pngquant"):
        subprocess.run(["pngquant", "--force", "--skip-if-larger", "--ext", ".png", "--quality=80-98", str(png)])


if __name__ == "__main__":
    repo = Path(sys.argv[1]).resolve()
    for slug in sys.argv[2:] or COVERS:
        svg = repo / "source" / f"cover-{slug}.svg"
        series, title, boxes = COVERS[slug]
        kicker = f"{series} · COMIC" if slug.endswith("-stick-figures") else series
        svg.write_text(cover(kicker, title, boxes))
        render(svg, repo / "content" / "posts" / slug / "cover.png")
        print(slug)
