import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from stick import *

B = sys.argv[1]
HEAD_Y = GY - 109  # top of a head, where bubble tails point


def write(slug, name, body, n):
    d = f"{B}/content/posts/{slug}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/{name}.svg", "w").write(panel(n, body))


def dify_label(cx, extra=""):
    mark = icon_path("dify")
    if not extra:
        return f'<g transform="translate({cx-23},{GY+2}) scale(1.9)"><path fill="#0033FF" d="{mark}"/></g>'
    w = 46 + 6 + len(extra) * 8
    x0 = cx - w / 2
    return (f'<g transform="translate({x0},{GY+2}) scale(1.9)"><path fill="#0033FF" d="{mark}"/></g>'
            + t(x0 + 52, GY + 24, extra, 15, "start"))


def grid_tools(x, y, cols=23, rows=5, picked=6):
    o = []
    for r in range(rows):
        for c in range(cols):
            hot = r == 0 and c < picked
            o.append(f'<rect x="{x+c*15}" y="{y+r*15}" width="12" height="12" rx="2" fill="{"#f59e0b" if hot else "#e2e8f0"}" stroke="{INK}" stroke-width="{1.8 if hot else 1}"/>')
    o.append(f'<rect x="{x+cols*15}" y="{y+(rows-1)*15}" width="12" height="12" rx="2" fill="#e2e8f0" stroke="{INK}" stroke-width="1"/>')
    return "".join(o)


# ---------------------------------------------------------------- LangGraph
LG = "langgraph-stick-figures"
write(LG, "panel-1", "\n  ".join([
    person(140, "Agent", la=(-30, 22), ra=(30, -26), antenna=True),
    key(100, 262, 160), key(104, 270, 200),
    say(140, ["I have ALL the keys.", "I can do ANYTHING!"], 240),
    person(350, "You", la=(-20, -32), ra=(20, -32), mood="worried"),
    say(350, ["...anything??"], 140),
    database(570, GY - 104)]), 1)

write(LG, "panel-2", "\n  ".join([
    person(100, "Agent", ra=(44, -10), antenna=True),
    card(146, 204, 66, 28, "token", "#fef3c7"),
    person(340, "Minimal", la=(-40, -8), hat="guard", badge=True),
    clipboard(262, 198),
    say(100, ["Here's my token."], 190),
    say(340, ["Rules first.", "Then the data."], 230),
    database(570, GY - 104)]), 2)

write(LG, "panel-3", "\n  ".join([
    person(100, "Agent", ra=(42, -6), antenna=True),
    say(100, ["Sales rows, please."], 190),
    person(340, "Minimal", la=(-38, 6), hat="guard", badge=True),
    table_icon(256, 226),
    say(340, ["Allowed: Sales only.", "Here you go."], 230),
    database(570, GY - 104)]), 3)

write(LG, "panel-4", "\n  ".join([
    person(70, "Agent", ra=(34, -8), antenna=True),
    say(70, ["May I add", "a row?"], 120),
    '<rect x="175" y="112" width="190" height="200" rx="14" fill="#fffbeb" stroke="#b45309" stroke-width="2.5" stroke-dasharray="8 6"/>',
    t(270, 106, "graph pauses here", 14, fill="#b45309"),
    person(270, "You", la=(-34, -40), ra=(34, -40)),
    card(188, 150, 64, 28, "reject", "#fecaca"),
    card(290, 150, 74, 28, "approve", "#bbf7d0"),
    arrow(368, 268, 432, 268),
    person(470, "Minimal", hat="guard", badge=True),
    card(430, 130, 156, 30, "rows_affected: 1", "#bbf7d0"),
    database(600, GY - 104, w=84)]), 4)

write(LG, "panel-5", "\n  ".join([
    person(100, "Agent", ra=(30, -34), mood="oh", antenna=True),
    say(100, ["Delete the Sales rows!"], 230),
    person(340, "Minimal", la=(-34, -30), hat="guard", badge=True, mood="flat"),
    stop(288, 184, "403"),
    say(340, ["Table's locked."], 160),
    database(570, GY - 104), lock(600, 232)]), 5)

write(LG, "panel-6", "\n  ".join([
    person(100, "Agent", ra=(16, -30), mood="worried", antenna=True),
    say(100, ["Not allowed. I'll tell the user,", "and the graph keeps running."], 330),
    person(400, "Minimal", la=(-34, -6), hat="guard", badge=True),
    card(262, 206, 104, 28, "readable 403", "#fee2e2"),
    database(570, GY - 104), lock(600, 232), check(612, 176),
    t(612, 150, "untouched", 14)]), 6)

# ---------------------------------------------------------------- Dify
DF = "dify-stick-figures"
write(DF, "panel-1", "\n  ".join([
    person(140, la=(-30, 22), ra=(30, -26)), dify_label(140, "workflow"),
    card(34, 248, 98, 28, "DB password", "#fef3c7"),
    say(140, ["I'll just paste the", "database password."], 250),
    person(380, "You", la=(-20, -32), ra=(20, -32), mood="worried"),
    say(380, ["Hmm."], 120),
    database(590, GY - 104)]), 1)

BOX = '<rect x="20" y="64" width="372" height="244" rx="16" fill="#eff6ff" stroke="#3b82f6" stroke-width="2.5" stroke-dasharray="8 6"/>' + t(382, 84, "Docker", 15, "end", fill="#1e40af")
write(DF, "panel-2", "\n  ".join([
    BOX,
    person(90, la=(-24, 26), ra=(38, -4)), dify_label(90, ""),
    say(90, ["host.docker.", "internal:3046?"], 168),
    person(310, "SSRF proxy", la=(-18, -6), ra=(18, -6), mood="flat", specs=True),
    say(310, ["Private address?", "Not on my list."], 160),
    t(560, 90, "On the host", 15, fill="#4f46e5"),
    person(520, "Minimal", hat="guard", badge=True),
    database(616, GY - 104, w=84)]), 2)

write(DF, "panel-3", "\n  ".join([
    BOX,
    person(70, la=(-24, 26), ra=(36, -4)), dify_label(70, ""),
    say(70, ["One token.", "That will do."], 132),
    card(104, 188, 124, 26, "LB-Access-Token", "#fef3c7", size=12),
    card(104, 224, 124, 26, "X-Session-Id?", "#fef3c7", size=12),
    person(310, "SSRF proxy", la=(-30, -6), mood="smile", specs=True),
    clipboard(262, 200),
    person(520, "Minimal", hat="guard", badge=True),
    say(520, ["In you go.", "116 tools."], 170),
    database(616, GY - 104, w=84)]), 3)

write(DF, "panel-4", "\n  ".join([
    person(110, "Minimal", hat="guard", badge=True, la=(-24, 26), ra=(34, -30)),
    say(110, ["116 tools on", "the shelf."], 170),
    grid_tools(236, 150),
    card(236, 246, 170, 28, "all 116 = 66k tokens", "#fee2e2", size=12),
    card(418, 246, 150, 28, "pick 6 = 3.6k", "#bbf7d0", size=12),
    person(640, la=(-50, -34), ra=(24, 26)), dify_label(640, ""),
    say(640, ["I'll take just six."], 210)]), 4)

write(DF, "panel-5", "\n  ".join([
    person(100, la=(-24, 26), ra=(42, -6)), dify_label(100, ""),
    say(100, ["Read some rows,", "add one."], 200),
    person(340, "Minimal", la=(-38, 6), hat="guard", badge=True),
    table_icon(256, 226),
    card(420, 150, 160, 30, "rows_affected: 1", "#bbf7d0"),
    database(590, GY - 104, w=84)]), 5)

write(DF, "panel-6", "\n  ".join([
    person(130, la=(-24, 26), ra=(30, -36)), dify_label(130, ""),
    card(166, 144, 142, 32, "      succeeded", "#bbf7d0"), check(186, 160, 11),
    say(130, ["All green!"], 150),
    person(430, "Minimal", la=(-34, -30), hat="guard", badge=True, mood="flat"),
    stop(376, 184, "403"),
    say(430, ["I said no...", "it's only in the text."], 235),
    database(620, GY - 104, w=84).replace(t(662, GY + 24, "Database", 15), "")]), 6)

write(DF, "panel-7", "\n  ".join([
    person(90, la=(-24, 26), ra=(34, -6)), dify_label(90, ""),
    say(90, ["Now I read the text", "for a 403."], 210),
    arrow(128, 232, 222, 216),
    f'<polygon points="300,160 376,210 300,260 224,210" fill="#fef3c7" stroke="{INK}" stroke-width="2.5"/>',
    t(300, 215, "has 403?", 14),
    arrow(380, 196, 468, 150), arrow(380, 224, 468, 268),
    t(412, 160, "yes", 13), t(412, 262, "no", 13),
    card(470, 128, 120, 36, "Refused", "#fecaca"),
    card(470, 252, 120, 36, "Continue", "#bbf7d0")]), 7)

write(DF, "panel-8", "\n  ".join([
    person(70, la=(-24, 26), ra=(24, 26), hat="hard"), dify_label(70, "chatflow"),
    say(70, ["Plan: 3 tables, 1 API.", "Build it?"], 220),
    person(240, "You", la=(-24, 26), ra=(30, -40)),
    card(262, 160, 82, 28, "approve", "#bbf7d0"),
    person(380, "Minimal", ra=(34, -30), hat="guard", badge=True, mood="flat"),
    stop(430, 176, "403", r=22),
    card(408, 222, 118, 26, "INSERT orders", "#fecaca", size=12),
    person(580, "customer", la=(-40, -20), ra=(30, -26)),
    card(592, 184, 116, 26, "orders/place", "#bbf7d0", size=12),
    t(650, 226, "total set by", 12), t(650, 242, "the server", 12)]), 8)
print("panels written")
