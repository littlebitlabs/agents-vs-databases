import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from stick import *

B = sys.argv[1]
SLUG = "adk-stick-figures"
ADK64 = base64.b64encode(open(f"{HERE}/../logos/google-adk-96.png", "rb").read()).decode()


def write(name, body, n):
    d = f"{B}/content/posts/{SLUG}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/{name}.svg", "w").write(panel(n, body))


def adk_label(cx, extra="ADK agent"):
    """Google ADK logo and a short name under a person."""
    w = 34 + 6 + len(extra) * 8
    x0 = cx - w / 2
    return (f'<image href="data:image/png;base64,{ADK64}" x="{x0}" y="{GY+4}" width="30" height="30"/>'
            + t(x0 + 38, GY + 25, extra, 15, "start"))


def tool_grid(x, y, cols=23, rows=5, reads=4, writes=3):
    """116 small squares; the first 4 are the read tools, the next 3 the write tools."""
    o = []
    for r in range(rows):
        for c in range(cols):
            i = r * cols + c
            fill, sw = ("#e2e8f0", 1)
            if r == 0 and c < reads:
                fill, sw = "#86efac", 1.8
            elif r == 0 and c < reads + writes:
                fill, sw = "#fcd34d", 1.8
            o.append(f'<rect x="{x+c*15}" y="{y+r*15}" width="12" height="12" rx="2" fill="{fill}" stroke="{INK}" stroke-width="{sw}"/>')
    o.append(f'<rect x="{x+cols*15}" y="{y+(rows-1)*15}" width="12" height="12" rx="2" fill="#e2e8f0" stroke="{INK}" stroke-width="1"/>')
    return "".join(o)


# 1 ---------------------------------------------------------------- the keys
write("panel-1", "\n  ".join([
    person(140, la=(-30, 22), ra=(30, -26), antenna=True), adk_label(140),
    key(100, 262, 160), key(104, 270, 200),
    say(140, ["I'll keep the database", "password. Handy!"], 250),
    person(380, "Cafe owner", la=(-20, -32), ra=(20, -32), mood="worried"),
    say(380, ["Even for", "deleting?"], 130),
    database(590, GY - 104)]), 1)

# 2 ---------------------------------------------------------------- token and session
write("panel-2", "\n  ".join([
    person(100, la=(-24, 26), ra=(44, -8), antenna=True), adk_label(100),
    card(150, 176, 124, 26, "LB-Access-Token", "#fef3c7", size=12),
    card(150, 210, 124, 26, "X-Session-Id", "#fef3c7", size=12),
    say(100, ["Token, and ADK adds", "the session id."], 220),
    person(400, "Minimal", la=(-30, -8), hat="guard", badge=True),
    clipboard(330, 200),
    say(400, ["Checked.", "Come in."], 150),
    database(590, GY - 104)]), 2)

# 3 ---------------------------------------------------------------- seven of 115 tools
write("panel-3", "\n  ".join([
    person(100, "Minimal", hat="guard", badge=True, la=(-24, 26), ra=(34, -30)),
    say(100, ["116 tools", "on the shelf."], 150),
    tool_grid(236, 140),
    card(236, 236, 170, 28, "4 read tools", "#bbf7d0", size=12),
    card(418, 236, 190, 28, "3 write tools: ask first", "#fde68a", size=12),
    t(420, 284, "7 tools is about 6.6k tokens, not 65k", 13),
    person(660, la=(-30, -34), ra=(14, 26), antenna=True),
    say(660, ["Just", "these 7."], 110)]), 3)

# 4 ---------------------------------------------------------------- a governed read
write("panel-4", "\n  ".join([
    person(100, la=(-24, 26), ra=(42, -6), antenna=True), adk_label(100, "Rosterly"),
    say(100, ["Who is on the", "Kitchen team?"], 190),
    person(360, "Minimal", la=(-38, 6), hat="guard", badge=True),
    table_icon(276, 226),
    say(360, ["team = Kitchen.", "Four rows."], 200),
    card(450, 214, 120, 30, "no approval", "#bbf7d0", size=12),
    database(590, GY - 104)]), 4)

# 5 ---------------------------------------------------------------- the insert pauses
write("panel-5", "\n  ".join([
    person(70, la=(-24, 26), ra=(34, -8), antenna=True), adk_label(70, "Rosterly"),
    say(70, ["Add Priya", "to staff?"], 120),
    '<rect x="175" y="112" width="190" height="200" rx="14" fill="#fffbeb" stroke="#b45309" stroke-width="2.5" stroke-dasharray="8 6"/>',
    t(270, 106, "ADK pauses here", 14, fill="#b45309"),
    person(270, "You", la=(-34, -40), ra=(34, -40)),
    card(188, 150, 64, 28, "reject", "#fecaca"),
    card(290, 150, 74, 28, "approve", "#bbf7d0"),
    arrow(368, 268, 432, 268),
    person(470, "Minimal", hat="guard", badge=True),
    card(430, 130, 156, 30, "rows_affected: 1", "#bbf7d0"),
    database(600, GY - 104, w=84)]), 5)

# 6 ---------------------------------------------------------------- approved, still refused
write("panel-6", "\n  ".join([
    person(70, la=(-24, 26), ra=(30, -34), mood="oh", antenna=True), adk_label(70, "Rosterly"),
    say(70, ["Delete the", "worked shifts."], 150),
    person(210, "You", la=(-24, 26), ra=(30, -40)),
    card(172, 150, 80, 28, "approved", "#bbf7d0"),
    person(400, "Minimal", la=(-34, -30), hat="guard", badge=True, mood="flat"),
    stop(346, 184, "403"),
    say(400, ["Delete is locked.", "Even for admin."], 210),
    database(590, GY - 104), lock(620, 232)]), 6)

# 7 ---------------------------------------------------------------- the model explains
write("panel-7", "\n  ".join([
    person(110, la=(-20, 22), ra=(16, -30), mood="worried", antenna=True), adk_label(110, "Rosterly"),
    say(110, ["I couldn't delete them. Minimal", "refused with a 403.", "Nothing was removed."], 320),
    person(400, "Minimal", la=(-34, -6), hat="guard", badge=True),
    card(262, 206, 104, 28, "readable 403", "#fee2e2"),
    database(590, GY - 104), lock(620, 232), check(632, 176),
    t(632, 150, "untouched", 14)]), 7)

print("panels written")
