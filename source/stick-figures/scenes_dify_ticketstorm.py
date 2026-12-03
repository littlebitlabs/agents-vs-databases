import os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from stick import *

B = sys.argv[1]
SLUG = "dify-ticketstorm-stick-figures"


def write(name, body, n):
    d = f"{B}/content/posts/{SLUG}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/{name}.svg", "w").write(panel(n, body))


def logo(name):
    return re.search(r' d="([^"]+)"', open(f"{HERE}/../logos/{name}.svg").read()).group(1)


def dify_label(cx):
    return f'<g transform="translate({cx-23},{GY+2}) scale(1.9)"><path fill="#0033FF" d="{icon_path("dify")}"/></g>'


def mark(name, x, y, scale, fill):
    return f'<g transform="translate({x},{y}) scale({scale})"><path fill="{fill}" d="{logo(name)}"/></g>'


# ---- new props, defined here only
def seat(x, y, num, fill="#fde68a"):
    """A small chair; (x, y) is the top-left of the seat cushion."""
    return (f'<rect x="{x+2}" y="{y-34}" width="32" height="34" rx="6" fill="{fill}" stroke="{INK}" stroke-width="2.5"/>'
            f'<rect x="{x-3}" y="{y}" width="42" height="11" rx="4" fill="{fill}" stroke="{INK}" stroke-width="2.5"/>'
            + line(x + 4, y + 11, x + 4, y + 24, 2.5) + line(x + 32, y + 11, x + 32, y + 24, 2.5)
            + t(x + 18, y - 12, str(num), 14))


def crowd(x, y, cols=14, rows=3):
    """Lots of tiny stick figures, for the 2,000 bots."""
    o = []
    for r in range(rows):
        for c in range(cols):
            cx, cy = x + c * 19 + (r % 2) * 9, y + r * 34
            o.append(f'<circle cx="{cx}" cy="{cy}" r="5.5" fill="#fff" stroke="{INK}" stroke-width="1.8"/>'
                     + line(cx, cy + 6, cx, cy + 18, 1.8) + line(cx - 6, cy + 11, cx + 6, cy + 11, 1.8)
                     + line(cx, cy + 18, cx - 4, cy + 26, 1.8) + line(cx, cy + 18, cx + 4, cy + 26, 1.8))
    return "".join(o)


def board(x, y, w, h, rows):
    o = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="#0f172a" stroke="{INK}" stroke-width="2.5"/>']
    for i, (s, c) in enumerate(rows):
        o.append(t(x + 14, y + 28 + i * 26, s, 14, "start", fill=c))
    return "".join(o)


# 1. two buyers, one seat
write("panel-1", "\n  ".join([
    person(120, "Buyer A", la=(-30, -30), ra=(30, -26), mood="oh"),
    say(120, ["Seat 42 is MINE!"], 200),
    person(600, "Buyer B", la=(-30, -26), ra=(30, -30), mood="oh"),
    say(600, ["No, MINE!"], 150),
    seat(342, 262, 42), card(296, 168, 128, 28, "last seat left", "#fef3c7")]), 1)

# 2. one door, two databases
write("panel-2", "\n  ".join([
    person(80, "Buyer", la=(-24, 26), ra=(36, -6)),
    person(300, "Minimal", hat="guard", badge=True, la=(-36, -6)),
    clipboard(226, 198),
    say(300, ["The whole backend:", "one API, a few rules."], 270),
    arrow(148, 236, 214, 236),
    mark("postgresql", 466, 150, 1.8, "#4169E1"), database(442, GY - 104, w=84, label="Postgres"),
    mark("clickhouse", 590, 150, 1.8, "#c99a00"), database(574, GY - 104, w=84, label="ClickHouse")]), 2)

# 3. the one statement
write("panel-3", "\n  ".join([
    person(110, "Minimal", hat="guard", badge=True, la=(-34, -6), ra=(34, -30)),
    say(110, ["Lock a free seat.", "Mark it sold.", "Price it myself."], 230),
    seat(300, 262, 41, "#bbf7d0"), seat(370, 262, 42, "#fecaca"), seat(440, 262, 43, "#bbf7d0"), seat(510, 262, 44, "#bbf7d0"),
    lock(378, 196),
    card(440, 150, 200, 30, "price: $45, from the server", "#fef3c7", size=12),
    t(430, GY + 24, "green = free, red = sold", 13)]), 3)

# 4. two at once
write("panel-4", "\n  ".join([
    person(60, "A", la=(-22, 26), ra=(30, -8)),
    person(170, "B", la=(-22, 26), ra=(30, -8)),
    person(350, "Minimal", hat="guard", badge=True, la=(-34, -4), ra=(36, -26)),
    say(350, ["A gets 42. B skips the", "locked one: here is 43."], 290),
    card(450, 192, 110, 26, "SKIP LOCKED", "#fef3c7", size=12),
    seat(588, 262, 42, "#fecaca"), check(606, 228, 11), t(606, GY + 24, "A's seat", 13),
    seat(646, 262, 43, "#fecaca"), check(664, 228, 11), t(664, GY + 24, "B's seat", 13)]), 4)

# 5. a cheat
write("panel-5", "\n  ".join([
    person(100, "Cheater", ra=(40, -6), specs=True, mood="flat"),
    say(100, ["I'll write my own", "order. One cent."], 180),
    card(136, 206, 104, 26, "orders: 1 cent", "#fecaca", size=12),
    person(360, "Minimal", la=(-34, -30), hat="guard", badge=True, mood="flat"),
    stop(292, 192, "403"),
    say(360, ["Buyers can claim a seat.", "Not write orders."], 240),
    database(580, GY - 104, label="Postgres"), lock(608, 232)]), 5)

# 6. the stress test
write("panel-6", "\n  ".join([
    crowd(40, 180), t(158, GY + 24, "2,000 bots", 15),
    person(380, "Minimal", la=(-34, 6), ra=(34, -24), hat="guard", badge=True),
    say(380, ["One line.", "100 seats."], 150),
    board(470, 160, 214, 118, [("seats sold    100 / 100", "#3ddc97"), ("oversold      0", "#3ddc97"),
                               ("cheats blocked 155", "#ffb020"), ("p99 latency   110 ms", "#e8edf4")]),
    t(577, GY + 24, "one recorded run, local", 12)]), 6)

# 7. the post-mortem
write("panel-7", "\n  ".join([
    person(100, antenna=True, la=(-24, 26), ra=(40, -8)), dify_label(100),
    say(100, ["Write the", "post-mortem."], 170),
    person(330, "Minimal", hat="guard", badge=True, la=(-36, -6)),
    clipboard(262, 198),
    card(392, 150, 100, 26, "integrity", "#e0e7ff", size=12), card(500, 150, 100, 26, "latency", "#e0e7ff", size=12),
    card(392, 184, 100, 26, "summary", "#e0e7ff", size=12), card(500, 184, 100, 26, "cheats", "#e0e7ff", size=12),
    t(496, 236, "totals only: no raw rows", 13),
    mark("clickhouse", 640, 150, 1.8, "#c99a00"), database(618, GY - 104, w=84, label="ClickHouse")]), 7)
print("panels written")
