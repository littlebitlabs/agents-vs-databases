import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from stick import *

B = sys.argv[1]
SLUG = "decoupling-stick-figures"


def write(name, body, n):
    d = f"{B}/content/posts/{SLUG}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/{name}.svg", "w").write(panel(n, body))


def pile(x, y, labels, w=120, step=28):
    return "\n  ".join(card(x, y + i * step, w, 24, s, "#fff", size=12) for i, s in enumerate(labels))


def grid(x, y, cols, rows, bad=()):
    o = []
    for r in range(rows):
        for c in range(cols):
            isbad = (r, c) in bad
            o.append(f'<rect x="{x+c*17}" y="{y+r*17}" width="13" height="13" rx="2" fill="{"#fecaca" if isbad else "#e2e8f0"}" stroke="{INK}" stroke-width="1"/>')
            if isbad:
                o.append(f'<path d="M{x+c*17+3} {y+r*17+3} l7 7 M{x+c*17+10} {y+r*17+3} l-7 7" stroke="#b91c1c" stroke-width="2"/>')
    return "".join(o)


def pager(x, y):
    return (f'<rect x="{x}" y="{y}" width="56" height="34" rx="6" fill="#0f172a"/>'
            f'<rect x="{x+6}" y="{y+6}" width="44" height="16" rx="3" fill="#86efac"/>'
            + t(x + 28, y + 19, "3:00", 11, weight="700"))


def moon(x, y):
    return (f'<circle cx="{x}" cy="{y}" r="18" fill="#fde68a" stroke="{INK}" stroke-width="2.5"/>'
            f'<circle cx="{x+9}" cy="{y-5}" r="15" fill="#fffdf7"/>')


def basket(x, y):
    o = [f'<ellipse cx="{x+21}" cy="{y-10}" rx="8" ry="11" fill="#fff" stroke="{INK}" stroke-width="2.2"/>',
         f'<ellipse cx="{x+38}" cy="{y-12}" rx="8" ry="11" fill="#fff" stroke="{INK}" stroke-width="2.2"/>',
         f'<ellipse cx="{x+55}" cy="{y-10}" rx="8" ry="11" fill="#fff" stroke="{INK}" stroke-width="2.2"/>',
         f'<path d="M{x} {y} H{x+76} L{x+63} {y+30} H{x+13} Z" fill="#d6a964" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>']
    return "\n  ".join(o)


def yaml_card(x, y):
    return (f'<rect x="{x}" y="{y}" width="170" height="84" rx="8" fill="#0f172a"/>'
            + t(x + 14, y + 26, "+ invoices:", 13, "start", fill="#86efac")
            + t(x + 14, y + 50, "+   read: ok", 13, "start", fill="#86efac")
            + t(x + 14, y + 74, "+   write: ask", 13, "start", fill="#86efac"))


# 1. The handler factory
write("panel-1", "\n  ".join([
    person(120, "Backend dev", mood="worried", la=(-24, 26), ra=(40, -2)),
    say(120, ["A new table?", "That's six new piles", "of code. Every time."], 240),
    pile(430, 96, ["routes", "handlers", "DTOs", "validations", "tests", "docs"]),
    t(490, 288, "...for every table", 13),
    database(600, GY - 104)]), 1)

# 2. The one engine
write("panel-2", "\n  ".join([
    person(120, "You", ra=(42, -6)),
    say(120, ["New table:", "invoices."], 160),
    person(380, "Minimal", hat="guard", badge=True, la=(-38, 4)),
    say(380, ["Noted. Who may read it?", "That is the whole decision."], 270),
    table_icon(490, 228), check(552, 242),
    database(600, GY - 104)]), 2)

# 3. The shrunken PR
write("panel-3", "\n  ".join([
    person(110, "Reviewer", specs=True, ra=(40, -4)),
    say(110, ["I can read this one", "before my coffee cools."], 240),
    pile(300, 104, ["routes", "handlers", "DTOs", "valid.", "tests", "docs"], w=110),
    t(355, 288, "the old PR", 13),
    yaml_card(480, 140),
    check(672, 150),
    t(565, 252, "the new PR", 13)]), 3)

# 4. 400 handlers vs one rulebook
write("panel-4", "\n  ".join([
    grid(58, 90, 12, 5, bad={(1, 3), (3, 8)}),
    t(160, 200, "the same bug, fixed 400 times", 13),
    person(400, "Minimal", hat="guard", badge=True, la=(-40, 0)),
    say(400, ["One rulebook.", "A bug is fixed once,", "for every table."], 220),
    clipboard(495, 210), check(556, 228),
    database(610, GY - 104)]), 4)

# 5. The pager at 3 a.m.
write("panel-5", "\n  ".join([
    moon(660, 62),
    person(130, "On call", mood="oh", la=(-30, 18), ra=(36, -10)),
    pager(168, 206),
    say(130, ["BEEP. 3 a.m.", "Which of the 900", "handlers is this?"], 200),
    person(420, "Minimal", hat="guard", badge=True),
    say(420, ["One code path.", "One place to look."], 210),
    database(600, GY - 104)]), 5)

# 6. All eggs, one basket
write("panel-6", "\n  ".join([
    person(150, "Minimal", hat="guard", badge=True, ra=(40, 8)),
    basket(196, 246),
    say(150, ["All the eggs, one basket —", "so we watch this basket", "very carefully."], 260),
    person(430, "You", mood="flat", la=(-36, 0)),
    say(430, ["Fewer, bigger", "failure modes. Noted."], 215),
    card(548, 150, 128, 28, "one engine", "#e0e7ff"),
    database(600, GY - 104)]), 6)

# 7. What it buys
write("panel-7", "\n  ".join([
    person(140, "You, the dev", ra=(44, -8)),
    say(140, ["The plumbing is off my desk.", "I build the product now."], 280),
    card(300, 150, 150, 30, "your product", "#bbf7d0"),
    check(270, 165),
    person(490, "Minimal", hat="guard", badge=True),
    say(490, ["I'll mind the tables."], 190),
    database(610, GY - 104)]), 7)

print("panels written to", f"{B}/content/posts/{SLUG}")
