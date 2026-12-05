import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from stick import *

B = sys.argv[1]
SLUG = "crewai-stick-figures"


def write(name, body, n):
    d = f"{B}/content/posts/{SLUG}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/{name}.svg", "w").write(panel(n, body))


def crew_label(cx, name):
    """CrewAI mark plus a role name, under a figure."""
    mark = icon_path("../logos/crewai")
    w = 28 + len(name) * 8
    x0 = cx - w / 2
    return (f'<g transform="translate({x0},{GY+6})"><path fill="#FF5A50" d="{mark}"/></g>'
            + t(x0 + 32, GY + 24, name, 15, "start"))


def grid_tools(x, y, cols=23, rows=5, picked=7):
    o = []
    for r in range(rows):
        for c in range(cols):
            hot = r == 0 and c < picked
            o.append(f'<rect x="{x+c*15}" y="{y+r*15}" width="12" height="12" rx="2" fill="{"#f59e0b" if hot else "#e2e8f0"}" stroke="{INK}" stroke-width="{1.8 if hot else 1}"/>')
    o.append(f'<rect x="{x+cols*15}" y="{y+(rows-1)*15}" width="12" height="12" rx="2" fill="#e2e8f0" stroke="{INK}" stroke-width="1"/>')
    return "".join(o)


write("panel-1", "\n  ".join([
    person(110, ra=(36, -6)), crew_label(110, "Analyst"),
    person(250, mood="flat", specs=True), crew_label(250, "Reviewer"),
    card(104, 214, 110, 26, "DB password", "#fef3c7", size=12),
    say(110, ["We'll just take the", "database password."], 230),
    person(430, "You", la=(-20, -32), ra=(20, -32), mood="worried"),
    say(430, ["A password for", "each of you?"], 170),
    database(600, GY - 104)]), 1)

write("panel-2", "\n  ".join([
    person(90, ra=(40, -8)), crew_label(90, "Analyst"),
    say(90, ["One token.", "Session: optional."], 170),
    card(130, 196, 130, 26, "LB-Access-Token", "#fef3c7", size=12),
    card(130, 230, 130, 26, "X-Session-Id?", "#fef3c7", size=12),
    person(400, "Minimal", hat="guard", badge=True, la=(-38, 6)),
    clipboard(310, 200),
    say(400, ["Token checks out.", "In you go."], 210),
    database(600, GY - 104)]), 2)

write("panel-3", "\n  ".join([
    person(110, "Minimal", hat="guard", badge=True, ra=(34, -30)),
    say(110, ["116 tools on", "the shelf."], 160),
    grid_tools(236, 150),
    card(236, 246, 190, 28, "old 115 ≈ 61k tokens", "#fee2e2", size=12),
    card(446, 246, 150, 28, "pick 7 ≈ 5.8k", "#bbf7d0", size=12),
    person(650, la=(-50, -34)), crew_label(650, "Analyst"),
    say(650, ["Seven will do."], 170)]), 3)

write("panel-4", "\n  ".join([
    person(70, ra=(34, -8)), crew_label(70, "Analyst"),
    say(70, ["May I insert", "the new hire?"], 160),
    '<rect x="175" y="112" width="190" height="200" rx="14" fill="#fffbeb" stroke="#b45309" stroke-width="2.5" stroke-dasharray="8 6"/>',
    t(270, 106, "before_tool_call", 14, fill="#b45309"),
    person(270, "You", la=(-34, -40), ra=(34, -40)),
    card(188, 150, 64, 28, "block", "#fecaca"),
    card(290, 150, 74, 28, "approve", "#bbf7d0"),
    arrow(368, 268, 432, 268),
    person(475, "Minimal", hat="guard", badge=True),
    card(430, 130, 160, 30, "rows_affected: 1", "#bbf7d0"),
    database(610, GY - 104)]), 4)

write("panel-5", "\n  ".join([
    person(100, ra=(36, -6)), crew_label(100, "Analyst"),
    say(100, ["Row added!"], 140),
    person(300, specs=True, ra=(40, -8)), crew_label(300, "Reviewer"),
    say(300, ["I'll read it back", "myself."], 180),
    person(520, "Minimal", hat="guard", badge=True, la=(-38, 6)),
    say(520, ["See for yourself."], 170),
    table_icon(430, 226),
    card(574, 160, 110, 30, "PRESENT", "#bbf7d0")]), 5)

write("panel-6", "\n  ".join([
    person(80, "You", ra=(34, -36)),
    say(80, ["No. Block it."], 150),
    card(100, 206, 64, 26, "block", "#fecaca", size=12),
    person(300, mood="worried", ra=(30, -6)), crew_label(300, "Analyst"),
    card(196, 150, 210, 26, "Tool execution blocked by hook", "#fef3c7", size=11),
    person(560, specs=True, ra=(40, -8)), crew_label(560, "Reviewer"),
    say(560, ["Read-back: empty.", "ABSENT."], 200),
    card(584, 212, 52, 26, "[ ]", "#fff", size=13)]), 6)

write("panel-7", "\n  ".join([
    person(100, mood="oh", ra=(30, -34)), crew_label(100, "Analyst"),
    say(100, ["Delete the old", "Sales rows!"], 180),
    person(300, "You"),
    say(300, ["Approved."], 120),
    card(268, 158, 76, 26, "approve", "#bbf7d0", size=12),
    person(500, "Minimal", hat="guard", badge=True, mood="flat", la=(-34, -30)),
    stop(445, 184, "403"),
    say(500, ["Table's locked.", "Even after a yes."], 200),
    database(615, GY - 104), lock(645, 232),
    check(657, 176), t(657, 152, "untouched", 13)]), 7)

print("panels written")
