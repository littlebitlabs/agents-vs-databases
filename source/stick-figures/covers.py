"""Preview images (1200x630) for the comics, in the same look as source/cover-*.svg.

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
AGENTS = "AGENTS VS DATABASES"

# slug: (series, title lines, boxes from left to right)
COVERS = {
    "adk-injection-stick-figures": (AGENTS, ["A stick-figure guide to", "prompt injection", "and your database"],
                                    [box("ADK agent", "adk"), MINIMAL, DATABASE]),
    "langgraph-stick-figures": (AGENTS, ["A stick-figure guide to", "giving a LangGraph", "agent a database"],
                                [box("Agent"), MINIMAL, DATABASE]),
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
  <text x="80" y="110" fill="#a5b4fc" font-size="28" font-weight="600" letter-spacing="2">{series} · COMIC</text>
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
        svg.write_text(cover(*COVERS[slug]))
        render(svg, repo / "content" / "posts" / slug / "cover.png")
        print(slug)
