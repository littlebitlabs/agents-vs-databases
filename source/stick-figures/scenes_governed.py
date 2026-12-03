import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from stick import *

B = sys.argv[1]
GP = "governed-path-stick-figures"


def write(name, body, n):
    d = f"{B}/content/posts/{GP}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/{name}.svg", "w").write(panel(n, body))


def door(x, label="Official door"):
    o = [f'<rect x="{x}" y="{GY-130}" width="78" height="130" rx="4" fill="#e2e8f0" stroke="{INK}" stroke-width="3"/>',
         f'<rect x="{x+10}" y="{GY-118}" width="58" height="50" rx="3" fill="none" stroke="{INK}" stroke-width="2"/>',
         f'<circle cx="{x+64}" cy="{GY-62}" r="4" fill="{INK}"/>']
    if label:
        o.append(t(x + 39, GY + 24, label, 15))
    return "\n  ".join(o)


def window(x, y, sealed=False, label=None):
    o = [f'<rect x="{x}" y="{y}" width="64" height="64" rx="4" fill="#eff6ff" stroke="{INK}" stroke-width="3"/>',
         line(x + 32, y, x + 32, y + 64, 2), line(x, y + 32, x + 64, y + 32, 2)]
    if sealed:
        o += [line(x - 6, y + 14, x + 70, y + 42, 7, "#b45309"),
              line(x - 6, y + 50, x + 70, y + 22, 7, "#b45309")]
    if label:
        o.append(t(x + 32, y + 86, label, 13))
    return "\n  ".join(o)


def book(x, y, label=None):
    o = [f'<rect x="{x}" y="{y}" width="46" height="58" rx="4" fill="#fff" stroke="{INK}" stroke-width="2.5"/>',
         f'<rect x="{x}" y="{y}" width="9" height="58" rx="2" fill="#4f46e5" stroke="{INK}" stroke-width="2"/>',
         line(x + 16, y + 14, x + 38, y + 14, 2), line(x + 16, y + 24, x + 38, y + 24, 2),
         line(x + 16, y + 34, x + 38, y + 34, 2), line(x + 16, y + 44, x + 30, y + 44, 2)]
    if label:
        o.append(t(x + 23, y + 80, label, 13))
    return "\n  ".join(o)


# 1. The queue at the official door, the open window
write("panel-1", "\n  ".join([
    door(40),
    card(30, 128, 120, 26, "ticket, sprint...", "#fef3c7", size=12),
    person(200, mood="flat", la=(-20, 30), ra=(20, 30)),
    person(265, mood="worried", la=(-20, 30), ra=(20, 30)),
    person(330, "the queue", mood="flat", la=(-20, 30), ra=(20, 30)),
    say(265, ["Still waiting for", "the endpoint."], 190),
    window(560, 140),
    person(650, la=(-44, -28), ra=(24, 26), mood="smile"),
    card(560, 250, 64, 26, "CSV", "#fef3c7"),
    say(650, ["I'll just", "export it."], 130)]), 1)

# 2. The rogue path, fully grown
write("panel-2", "\n  ".join([
    person(110, "Analyst", la=(-24, 26), ra=(36, -2)),
    say(110, ["It's just a copy."], 180),
    card(170, 212, 140, 28, "CSV on a laptop", "#fef3c7", size=12),
    card(330, 212, 182, 28, "cron → spreadsheet", "#fef3c7", size=12),
    clipboard(380, 128),
    line(372, 124, 422, 180, 4, "#b91c1c"), line(422, 124, 372, 180, 4, "#b91c1c"),
    t(397, 100, "no audit trail", 14, fill="#b91c1c"),
    person(590, "You", mood="worried", la=(-24, -34), ra=(24, -34)),
    say(590, ["Who else", "has this?"], 140)]), 2)

# 3. The governed door opens instantly
write("panel-3", "\n  ".join([
    person(100, "Analyst", la=(-24, 26), ra=(40, -6)),
    say(100, ["May I read", "orders?"], 140),
    person(350, "Minimal", la=(-38, 6), hat="guard", badge=True),
    clipboard(272, 200),
    say(350, ["Allowed.", "Here you go."], 170),
    card(398, 240, 176, 28, "a decision, not a project", "#bbf7d0", size=12),
    window(600, 104, sealed=True, label="unused"),
    database(590, GY - 104, w=84, label=None),
    t(632, GY + 24, "Database", 13)]), 3)

# 4. Who touched this record?
write("panel-4", "\n  ".join([
    person(120, "Auditor", specs=True, la=(-24, 26), ra=(38, -4)),
    say(120, ["Who touched", "this record?"], 170),
    person(390, "Minimal", la=(-44, -18), hat="guard", badge=True),
    book(320, 196, "audit book"),
    say(390, ["One query."], 150),
    card(460, 150, 160, 28, "one row per call", "#bbf7d0", size=13),
    database(600, GY - 104, w=84)]), 4)

# 5. The missing check
write("panel-5", "\n  ".join([
    t(150, 100, "hand-written", 15, fill="#b91c1c"),
    card(60, 118, 180, 30, "/users  auth ✓", size=12),
    card(60, 160, 180, 30, "/orders  auth ✓", size=12),
    card(60, 202, 180, 30, "/table-61  no check!", "#fecaca", size=12),
    t(150, 262, "one forgot", 14, fill="#b91c1c"),
    person(420, "Minimal", la=(-34, -24), hat="guard", badge=True),
    check(368, 180),
    say(420, ["Same check,", "every table."], 180),
    database(600, GY - 104, w=84)]), 5)

# 6. The security questionnaire
write("panel-6", "\n  ".join([
    person(130, "Reviewer", specs=True, la=(-36, 10), ra=(36, -2), mood="flat"),
    clipboard(78, 216),
    say(130, ["How is data", "access controlled?"], 210),
    person(430, "You", la=(-24, 26), ra=(30, -34)),
    say(430, ["One layer. Per-table rules.", "An audit row per call."], 290),
    person(620, "Minimal", hat="guard", badge=True),
    check(662, 180)]), 6)

# 7. The honest caveat
write("panel-7", "\n  ".join([
    person(150, "Minimal", hat="guard", badge=True, mood="flat", la=(-34, -10), ra=(34, -10)),
    say(150, ["One wrong template", "covers many tables."], 230),
    lock(100, 240), lock(140, 240), lock(180, 240),
    card(310, 150, 170, 28, "review the rules", "#fef3c7", size=13),
    card(310, 192, 170, 28, "keep approvals fast", "#fef3c7", size=13),
    person(590, "You", specs=True, la=(-40, -16), ra=(24, 26)),
    say(590, ["The new", "critical skill."], 150),
    clipboard(528, 212)]), 7)

print("panels written")
