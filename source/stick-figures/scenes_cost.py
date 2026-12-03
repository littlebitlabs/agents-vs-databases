import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from stick import *

B = sys.argv[1]
SLUG = "unwritten-code-stick-figures"


def write(name, body, n):
    d = f"{B}/content/posts/{SLUG}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/{name}.svg", "w").write(panel(n, body))


def tag(x, y, s, fill="#bbf7d0", size=14):
    """A price tag with a string hole."""
    w = 26 + len(s) * 8.5
    return (f'<path d="M{x} {y+16} L{x+16} {y} H{x+w} V{y+32} H{x+16} Z" fill="{fill}" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>'
            f'<circle cx="{x+16}" cy="{y+16}" r="3" fill="#fffdf7" stroke="{INK}" stroke-width="2"/>'
            + t(x + 16 + (w - 10) / 2, y + 21, s, size))


# 1. The meter runs on every line you write
write("panel-1", "\n  ".join([
    person(110, "Engineer", ra=(40, -8)),
    say(110, ["I wrote this", "line once."], 160),
    card(220, 150, 160, 30, "one line of code", "#fff"),
    arrow(388, 165, 430, 165),
    card(444, 120, 180, 28, "year 1: read it  $", "#fef3c7", size=13),
    card(444, 158, 180, 28, "year 2: upgrade it  $", "#fef3c7", size=13),
    card(444, 196, 180, 28, "year 3: audit it  $", "#fef3c7", size=13),
    t(534, 250, "...every year it exists", 14),
    t(534, 274, "the meter keeps running", 14, fill="#b91c1c")]), 1)

# 2. The line you never write, price tag $0
write("panel-2", "\n  ".join([
    person(120, "You", ra=(42, -8)),
    say(120, ["And this line was", "never written."], 200),
    f'<rect x="250" y="150" width="190" height="32" rx="7" fill="#fff" stroke="#94a3b8" stroke-width="2.5" stroke-dasharray="7 6"/>',
    t(345, 171, "(no line here)", 14, fill="#94a3b8"),
    tag(452, 158, "$0 / year"),
    person(600, "CFO", la=(-42, -10), specs=True),
    say(600, ["My favourite", "line."], 150)]), 2)

# 3. Maintenance is most of the bill (rule of thumb)
write("panel-3", "\n  ".join([
    person(120, "CFO", ra=(40, -8), specs=True),
    say(120, ["Most of a system's bill", "is maintenance."], 240),
    card(290, 130, 290, 32, "lifetime cost of software", "#fff"),
    f'<rect x="290" y="184" width="74" height="28" rx="6" fill="#bbf7d0" stroke="{INK}" stroke-width="2.5"/>',
    t(327, 203, "build", 13),
    f'<rect x="290" y="226" width="290" height="28" rx="6" fill="#fecaca" stroke="{INK}" stroke-width="2.5"/>',
    t(435, 245, "maintain: commonly 60-80%", 13),
    t(435, 286, "(industry rule of thumb, not our measurement)", 13, fill="#64748b")]), 3)

# 4. The seed-stage team never posts the plumbing job
write("panel-4", "\n  ".join([
    person(90, "Founder", ra=(36, -6)),
    person(185, "Founder", la=(-20, -34), ra=(20, 26)),
    say(140, ["We never posted", "the plumbing job."], 210),
    card(280, 160, 170, 32, "JOB: API plumbing", "#fff"),
    line(292, 174, 438, 174, 3.5, "#ef4444"),
    t(365, 216, "never hired", 13, fill="#b91c1c"),
    person(520, "Minimal", hat="guard", badge=True, la=(-36, -4)),
    say(520, ["Demo on the real", "database, day one."], 210),
    database(610, GY - 104, w=84)]), 4)

# 5. The pivot: schema churns, nothing to rewrite
write("panel-5", "\n  ".join([
    f'<rect x="60" y="130" width="200" height="130" rx="10" fill="#fff" stroke="{INK}" stroke-width="3"/>',
    t(160, 160, "schema v1", 16),
    line(100, 155, 220, 155, 3, "#ef4444"),
    t(160, 196, "schema v2", 16),
    t(160, 232, "schema v3", 16),
    t(160, 288, "the whiteboard", 14),
    person(380, "You", ra=(40, -8)),
    say(380, ["We pivoted twice", "before it fit."], 190),
    person(600, "Minimal", hat="guard", badge=True, mood="smile"),
    card(520, 108, 160, 28, "migration, yes", "#bbf7d0", size=13),
    card(520, 146, 160, 28, "rewrite, no", "#bbf7d0", size=13)]), 5)

# 6. The CFO likes a predictable roadmap
write("panel-6", "\n  ".join([
    person(130, "CFO", ra=(42, -8), specs=True),
    say(130, ["Expose forty tables.", "When?"], 220),
    person(400, "Engineer", la=(-38, -6), ra=(38, -6)),
    say(400, ["That's a permission", "decision, not a project."], 230),
    clipboard(540, 170),
    card(520, 230, 170, 30, "roadmap: predictable", "#bbf7d0", size=13)]), 6)

# 7. The caveat: the approval queue must stay fast
write("panel-7", "\n  ".join([
    person(90, mood="flat"),
    person(170, mood="flat"),
    person(250, "the queue", mood="worried"),
    say(250, ["Still waiting", "on approval..."], 160),
    arrow(310, 250, 380, 250),
    person(470, "Approver", la=(-40, -16), mood="worried"),
    clipboard(500, 160),
    card(560, 220, 150, 44, "", "#fef3c7"),
    t(635, 238, "slow queue =", 13),
    t(635, 256, "backlog is back", 13)]), 7)

print("panels written")
