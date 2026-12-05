import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from stick import *

B = sys.argv[1]
LF = "langflow-stick-figures"


def write(name, body, n):
    d = f"{B}/content/posts/{LF}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/{name}.svg", "w").write(panel(n, body))


def lf_icon_path():
    import re
    p = f"{os.path.dirname(os.path.abspath(__file__))}/../logos/langflow.svg"
    return re.search(r' d="([^"]+)"', open(p).read()).group(1)


def lf_label(cx, extra=""):
    mark = lf_icon_path()
    if not extra:
        return f'<g transform="translate({cx-23},{GY+2}) scale(1.9)"><path fill="#7528FC" d="{mark}"/></g>'
    w = 46 + 6 + len(extra) * 8
    x0 = cx - w / 2
    return (f'<g transform="translate({x0},{GY+2}) scale(1.9)"><path fill="#7528FC" d="{mark}"/></g>'
            + t(x0 + 52, GY + 24, extra, 15, "start"))


def grid_tools(x, y, cols=23, rows=5, picked=7):
    o = []
    for r in range(rows):
        for c in range(cols):
            hot = r == 0 and c < picked
            o.append(f'<rect x="{x+c*15}" y="{y+r*15}" width="12" height="12" rx="2" fill="{"#f59e0b" if hot else "#e2e8f0"}" stroke="{INK}" stroke-width="{1.8 if hot else 1}"/>')
    o.append(f'<rect x="{x+cols*15}" y="{y+(rows-1)*15}" width="12" height="12" rx="2" fill="#e2e8f0" stroke="{INK}" stroke-width="1"/>')
    return "".join(o)


# 1. In a visual builder, the flow is the app
write("panel-1", "\n  ".join([
    person(140, la=(-30, 22), ra=(30, -26)), lf_label(140, "flow editor"),
    card(30, 248, 98, 28, "DB password", "#fef3c7"),
    say(140, ["New node, wired", "to the database."], 220),
    person(390, "You", la=(-20, -32), ra=(20, -32), mood="worried"),
    say(390, ["Anyone can", "drag that?"], 150),
    database(590, GY - 104)]), 1)

BOX = '<rect x="20" y="64" width="372" height="244" rx="16" fill="#eff6ff" stroke="#3b82f6" stroke-width="2.5" stroke-dasharray="8 6"/>' + t(382, 84, "Docker", 15, "end", fill="#1e40af")

# 2. Langflow's own SSRF protection blocks the host
write("panel-2", "\n  ".join([
    BOX,
    person(90, la=(-24, 26), ra=(38, -4)), lf_label(90),
    say(90, ["host.docker.", "internal:3046?"], 168),
    person(310, "SSRF guard", la=(-18, -6), ra=(18, -6), mood="flat", specs=True),
    say(310, ["Private address?", "Blocked."], 170),
    t(560, 90, "On the host", 15, fill="#4f46e5"),
    person(520, "Minimal", hat="guard", badge=True),
    database(616, GY - 104, w=84)]), 2)

# 3. Allowed in: two headers, 115 tools, session id made elsewhere
write("panel-3", "\n  ".join([
    BOX,
    person(70, la=(-24, 26), ra=(36, -4)), lf_label(70),
    say(70, ["On the list now.", "My token."], 176),
    card(104, 188, 124, 26, "LB-Access-Token", "#fef3c7", size=12),
    card(104, 224, 124, 26, "X-Session-Id?", "#fef3c7", size=12),
    t(166, 270, "session: optional", 12),
    person(310, "SSRF guard", la=(-30, -6), mood="smile", specs=True),
    clipboard(262, 200),
    person(520, "Minimal", hat="guard", badge=True),
    say(520, ["In you go.", "116 tools."], 170),
    database(616, GY - 104, w=84)]), 3)

# 4. The built-in node squashes arrays
write("panel-4", "\n  ".join([
    person(130, la=(-24, 26), ra=(34, -8)), lf_label(130, "built-in node"),
    say(130, ["Insert these rows:", "[ {...}, {...} ]"], 230),
    arrow(176, 232, 268, 216),
    card(272, 196, 140, 30, "rows: { ... }", "#fecaca"),
    t(342, 184, "the list arrives squashed", 13),
    person(530, "Minimal", la=(-34, -6), hat="guard", badge=True, mood="flat"),
    say(530, ["That's a dict,", "not a list."], 180),
    card(272, 246, 212, 28, "expects array, got dict", "#fee2e2", size=12)]), 4)

# 5. The custom component fixes the session and the arrays
write("panel-5", "\n  ".join([
    person(110, "custom component", hat="hard", la=(-24, 26), ra=(34, -30)),
    say(110, ["110 lines. I send", "arrays as arrays."], 280),
    grid_tools(270, 158),
    card(270, 246, 170, 28, "all 116 = 68k tokens", "#fee2e2", size=12),
    card(456, 246, 150, 28, "pick 7 = 5.6k", "#bbf7d0", size=12),
    person(660, "Agent", antenna=True, la=(-24, 26), ra=(24, 26)),
    say(660, ["Seven's plenty."], 170)]), 5)

# 6. A refusal fails the node, with the reason
write("panel-6", "\n  ".join([
    person(130, la=(-24, 26), ra=(30, -36)), lf_label(130, "flow"),
    card(196, 186, 130, 32, "node FAILED", "#fecaca"),
    say(130, ["My node failed, and the", "message says why."], 260),
    person(450, "Minimal", la=(-34, -30), hat="guard", badge=True, mood="flat"),
    stop(396, 184, "403"),
    say(450, ["Table's locked."], 170),
    database(620, GY - 104, w=84).replace(t(662, GY + 24, "Database", 15), ""),
    lock(650, 232)]), 6)

# 7. Locked stays locked, whoever edits the flow
write("panel-7", "\n  ".join([
    person(120, "You", la=(-24, 26), ra=(30, -40)),
    say(120, ["Anyone can still", "edit the flow?"], 200),
    person(400, "Minimal", la=(-38, 6), hat="guard", badge=True),
    say(400, ["Sure. The locked tables", "stay locked anyway."], 260),
    database(620, GY - 104, w=84),
    lock(650, 232), check(662, 176),
    t(662, 150, "untouched", 14)]), 7)

print("panels written")
