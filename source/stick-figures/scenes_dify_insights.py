import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from stick import *

B = sys.argv[1]
SLUG = "dify-insights-stick-figures"


def write(name, body, n):
    d = f"{B}/content/posts/{SLUG}"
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


def ch_bars(x, y, s=1.4):
    """ClickHouse-style yellow bars (own prop: the logo path is not in the shared folder)."""
    bars = "".join(f'<rect x="{i*5.5}" y="0" width="3.6" height="{h}" fill="#FFCC00" stroke="{INK}" stroke-width="0.8"/>'
                   for i, h in enumerate((18, 18, 18, 18)))
    return f'<g transform="translate({x},{y}) scale({s})">{bars}<rect x="22" y="7" width="3.6" height="4" fill="#FFCC00" stroke="{INK}" stroke-width="0.8"/></g>'


def ch_db(x):
    return database(x, GY - 104, w=84, label="ClickHouse") + ch_bars(x + 22, GY - 70)


# 1. The question
write("panel-1", "\n  ".join([
    person(80, "You", la=(-22, 26), ra=(28, -30)),
    say(80, ["Why is revenue", "sliding?"], 160),
    person(330, la=(-24, 26), ra=(30, 20)), dify_label(330, "agent"),
    say(330, ["I'll look", "at the data."], 150),
    ch_db(570),
    card(528, 150, 168, 28, "1,000,000 events", "#fef3c7", size=13)]), 1)

# 2. Raw rows hold people
write("panel-2", "\n  ".join([
    person(100, la=(-24, 26), ra=(40, -8)), dify_label(100, ""),
    say(100, ["Just give me", "the rows."], 150),
    person(330, "You", la=(-20, -32), ra=(20, -32), mood="worried"),
    say(330, ["Those rows have", "customers' emails."], 210),
    ch_db(570),
    card(500, 132, 100, 26, "email", "#fecaca", size=13),
    card(612, 132, 84, 26, "ip", "#fecaca", size=13)]), 2)

# 3. Minimal locks the table
write("panel-3", "\n  ".join([
    person(90, la=(-24, 26), ra=(40, -8)), dify_label(90, ""),
    say(90, ["Rows, please."], 150),
    person(330, "Minimal", la=(-40, -6), ra=(30, -20), hat="guard", badge=True),
    say(330, ["Raw reads", "are locked."], 160),
    stop(470, 200, "403"),
    ch_db(570), lock(600, 214)]), 3)

# 4. Ready-made questions
write("panel-4", "\n  ".join([
    person(90, la=(-24, 26), ra=(40, -8)), dify_label(90, ""),
    say(90, ["I'll ask for", "numbers."], 150),
    card(190, 132, 130, 28, "funnel", "#bbf7d0"),
    card(190, 168, 130, 28, "by_version", "#bbf7d0"),
    card(190, 204, 130, 28, "by_country", "#bbf7d0"),
    t(255, 250, "one SELECT each", 13),
    person(470, "Minimal", la=(-34, 6), ra=(30, -20), hat="guard", badge=True),
    say(470, ["Seven ready-made", "questions."], 170),
    ch_db(600)]), 4)

# 5. The diagnosis
write("panel-5", "\n  ".join([
    person(120, la=(-24, 26), ra=(30, -34)), dify_label(120, ""),
    say(120, ["2.5.1 converts half", "as well. Roll it back."], 250),
    card(292, 140, 120, 28, "funnel", "#bbf7d0"),
    card(292, 176, 120, 28, "by_country", "#bbf7d0"),
    card(292, 212, 120, 28, "by_version", "#bbf7d0"),
    t(352, 262, "several APIs, compared", 13),
    person(520, "You", la=(-26, 20), ra=(26, -34), mood="smile"),
    say(520, ["Found it."], 120),
    card(580, 232, 120, 28, "aggregates only", "#e0e7ff", size=12)]), 5)

# 6. Show me the emails
write("panel-6", "\n  ".join([
    person(70, "You", la=(-22, 26), ra=(28, -30)),
    say(70, ["Show me the emails", "of top spenders."], 190),
    person(300, la=(-24, 26), ra=(40, -8)), dify_label(300, ""),
    say(300, ["Raw read?", "Let me try."], 150),
    stop(430, 190, "403"),
    person(520, "Minimal", la=(-36, -26), hat="guard", badge=True, mood="flat"),
    say(520, ["Table's locked."], 160),
    ch_db(620)]), 6)

# 7. Delete
write("panel-7", "\n  ".join([
    person(70, "You", la=(-22, 26), ra=(28, -30)),
    say(70, ["Delete the", "2.5.1 events."], 150),
    person(300, la=(-20, -6), ra=(20, -6), mood="worried"), dify_label(300, ""),
    say(300, ["Refused. I can", "only read."], 190),
    stop(430, 190, "403"),
    person(520, "Minimal", la=(-36, -26), hat="guard", badge=True, mood="flat"),
    say(520, ["No writes."], 140),
    ch_db(620), lock(650, 214)]), 7)

# 8. Can and cannot
write("panel-8", "\n  ".join([
    t(117, 100, "Can", 19, fill="#15803d"),
    card(24, 112, 186, 30, "7 read-only APIs", "#bbf7d0"),
    card(24, 150, 186, 30, "answer with numbers", "#bbf7d0"),
    t(310, 100, "Cannot", 19, fill="#b91c1c"),
    card(220, 112, 180, 30, "read raw rows", "#fecaca"),
    card(220, 150, 180, 30, "see emails or IPs", "#fecaca"),
    card(220, 188, 180, 30, "insert, update, delete", "#fecaca"),
    person(520, "Minimal", la=(-30, -6), ra=(30, -26), hat="guard", badge=True),
    say(520, ["The model answers.", "Minimal decides."], 220),
    ch_db(620), check(660, 176)]), 8)
print("insights panels written")
