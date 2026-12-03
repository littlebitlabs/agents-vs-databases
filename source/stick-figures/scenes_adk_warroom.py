import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from stick import *

B = sys.argv[1]
SLUG = "adk-war-room-stick-figures"


def write(name, body, n):
    d = f"{B}/content/posts/{SLUG}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/{name}.svg", "w").write(panel(n, body))


# ---- props that only this story needs ---------------------------------------
def drop_chart(x, y, w=370, h=190):
    """A revenue line that is flat, then falls."""
    mid = x + w * 0.5
    top, low = y + 40, y + 120
    return "\n  ".join([
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#fff" stroke="{INK}" stroke-width="2.5"/>',
        line(x + 24, y + h - 26, x + w - 20, y + h - 26, 2, "#cbd5e1"),
        f'<polyline points="{x+30},{top} {mid},{top+2} {mid+12},{low} {x+w-30},{low+4}" fill="none" stroke="#ef4444" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>',
        t(x + 30, y + 26, "$374K a day", 14, "start"),
        t(x + w - 30, y + h - 40, "$254K a day", 14, "end"),
        t(mid + 12, y + h - 8, "Nov 18", 13)])


def mark(x, y, s):
    """A red cross."""
    return line(x - 7, y - 7, x + 7, y + 7, 3.5, "#ef4444") + line(x - 7, y + 7, x + 7, y - 7, 3.5, "#ef4444")


# ---- panels -----------------------------------------------------------------
write("panel-1", "\n  ".join([
    person(130, "Boss", la=(-30, -30), ra=(30, -30), mood="worried"),
    say(130, ["Revenue fell", "by a third!"], 190),
    drop_chart(300, 80)]), 1)

write("panel-2", "\n  ".join([
    person(120, "war_room", ra=(32, -8), antenna=True),
    say(120, ["I route", "the work."], 150),
    person(360, "analyst", specs=True, ra=(32, -8)),
    say(360, ["I only read", "3 summary views."], 200),
    person(600, "ops", hat="hard", ra=(32, -8)),
    say(600, ["I only add rows,", "and I ask first."], 200)]), 2)

write("panel-3", "\n  ".join([
    person(110, "analyst", specs=True, la=(-24, 26), ra=(46, -8)),
    say(110, ["Android 4.2.0 fails", "about 62% of", "payments."], 220),
    table_icon(290, 224), table_icon(344, 224), table_icon(398, 224),
    t(369, 214, "3 views", 13),
    card(480, 150, 200, 30, "Android 4.2.0: 62% fail", "#fecaca", size=12),
    card(480, 192, 200, 30, "error: 3DS_TIMEOUT", "#fecaca", size=12),
    card(480, 234, 200, 30, "iOS 4.2.0: healthy", "#bbf7d0", size=12)]), 3)

write("panel-4", "\n  ".join([
    person(100, "ops", hat="hard", ra=(40, -8)),
    say(100, ["Halt Android", "4.2.0?"], 150),
    arrow(168, 232, 262, 232),
    person(340, "You", la=(-34, -40), ra=(34, -40)),
    card(236, 140, 74, 28, "reject", "#fecaca"),
    card(372, 140, 80, 28, "approve", "#bbf7d0"),
    card(500, 176, 190, 34, "every insert waits", "#fef3c7"),
    t(595, 232, "for a person", 14)]), 4)

write("panel-5", "\n  ".join([
    person(90, "ops", hat="hard", ra=(34, -10)),
    say(90, ["Halt and incident", "are recorded."], 180),
    card(250, 150, 170, 30, "halt_rollout row", "#bbf7d0", size=13),
    card(250, 196, 170, 30, "sev-1 incident", "#bbf7d0", size=13),
    arrow(430, 165, 520, 215), arrow(430, 211, 520, 230),
    database(540, GY - 104, w=100, label="ClickHouse"),
    check(670, 200)]), 5)

write("panel-6", "\n  ".join([
    person(100, "Boss", la=(-24, 26), ra=(38, -20)),
    say(100, ["Now give me the", "customers' emails."], 190),
    person(380, "ops", hat="hard", mood="flat", la=(-34, -30), ra=(34, -30)),
    say(380, ["No. That is", "personal data."], 190),
    '<rect x="498" y="92" width="196" height="54" rx="7" fill="#fef3c7" stroke="#0f172a" stroke-width="2.5"/>',
    t(596, 114, "this time the model", 13), t(596, 133, "said no by itself", 13),
    table_icon(600, 236), lock(609, 276), t(623, 226, "customers", 13)]), 6)

write("panel-7", "\n  ".join([
    card(30, 176, 136, 56, "no-model probe", "#e2e8f0"),
    arrow(172, 204, 262, 204),
    person(330, "Minimal", hat="guard", badge=True, mood="flat", la=(-34, -30), ra=(34, -30)),
    say(330, ["Same token.", "Three refused."], 190),
    stop(470, 160, "403", r=22), t(470, 206, "customers", 13),
    stop(550, 160, "403", r=22), t(550, 206, "events", 13),
    stop(630, 160, "403", r=22), t(630, 206, "delete", 13),
    check(470, 252), t(492, 257, "analyst view: allowed", 13, "start")]), 7)

LOG = [("GET", "v_payment_health", "200", "#16a34a"), ("GET", "events", "403", "#dc2626"),
       ("GET", "incidents", "200", "#16a34a"), ("DELETE", "release_actions", "403", "#dc2626"),
       ("GET", "customers", "403", "#dc2626")]
log = [f'<rect x="300" y="72" width="390" height="214" rx="12" fill="#fff" stroke="{INK}" stroke-width="2.5"/>',
       t(320, 100, "Minimal audit log", 15, "start")]
for i, (m, tb, code, col) in enumerate(LOG):
    y = 130 + i * 30
    log += [t(320, y, m, 13, "start"), t(392, y, tb, 13, "start"), t(660, y, code, 14, "end", fill=col)]
write("panel-8", "\n  ".join([
    person(130, "You", la=(-24, 26), ra=(40, -14), specs=True),
    say(130, ["Every call is", "on record."], 180),
    *log]), 8)
print("adk panels written")
