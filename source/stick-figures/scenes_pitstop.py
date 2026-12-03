import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from stick import *

B = sys.argv[1]
PS = "pitstop-stick-figures"


def write(name, body, n):
    d = f"{B}/content/posts/{PS}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/{name}.svg", "w").write(panel(n, body))


def sheet(x, y, title="docker-compose.yml"):
    """A paper sheet with a folded corner and a filename."""
    return (f'<path d="M{x} {y} H{x+108} L{x+126} {y+18} V{y+76} H{x} Z" fill="#fff" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>'
            f'<path d="M{x+108} {y} V{y+18} H{x+126}" fill="none" stroke="{INK}" stroke-width="2.5"/>'
            + line(x + 10, y + 34, x + 116, y + 34, 2) + line(x + 10, y + 48, x + 116, y + 48, 2)
            + line(x + 10, y + 62, x + 80, y + 62, 2)
            + t(x + 63, y + 94, title, 12))


def shelf(x, y, hot=None):
    """Two rows of five dataset cards; `hot` is highlighted."""
    ids = ["acme", "crm", "helpdesk", "events", "inventory",
           "expenses", "observability", "education", "clinic", "starter"]
    o = []
    for i, d in enumerate(ids):
        cx = x + (i % 5) * 94
        cy = y + (i // 5) * 34
        fill = "#bbf7d0" if d == hot else "#fff"
        o.append(card(cx, cy, 88, 26, d, fill, size=11))
    return "".join(o)


# 1. One file brings the whole pit crew
write("panel-1", "\n  ".join([
    person(80, "You", la=(-24, 26), ra=(38, -12)),
    say(80, ["One file.", "Everyone, in."], 160),
    sheet(120, 196),
    person(330, "Sign-in", la=(-18, -6), ra=(18, -6), specs=True),
    person(440, "Gateway", mood="smile"), lock(424, 240),
    say(440, ["Pit crew, ready."], 180),
    person(560, "Minimal", hat="guard", badge=True),
    database(630, GY - 104, w=74, label="data"),
    card(620, 150, 76, 28, "/app/", "#bbf7d0")]), 1)

# 2. The IP bouncer at the license server
write("panel-2", "\n  ".join([
    person(130, "Relay", ra=(40, -8), antenna=True),
    say(130, ["Hello, license", "server!"], 170),
    stop(300, 196, "403"),
    person(440, "License server", la=(-18, -6), ra=(18, -6), mood="flat", specs=True),
    say(440, ["Your address", "isn't on the list."], 190),
    clipboard(530, 190),
    card(560, 150, 150, 26, "Relay access list", "#fef3c7", size=12),
    card(560, 230, 150, 26, "Refused addresses", "#fee2e2", size=12),
    t(635, 276, "names who knocked", 12)]), 2)

# 3. The secret goes in silently
write("panel-3", "\n  ".join([
    person(120, "You", la=(-24, 26), ra=(40, -4)),
    say(120, ["I paste the secret.", "Nothing shows."], 220),
    card(166, 200, 210, 28, "read -rs LICENSE_SECRET", "#fef3c7", size=12),
    card(166, 240, 210, 28, "........", "#fff"),
    person(500, "Shell history", la=(-28, -36), ra=(28, -36), mood="smile"),
    say(500, ["Nothing to", "remember."], 150),
    check(640, 210),
    t(640, 250, "out of history", 13)]), 3)

# 4. Pick a dataset before the first start
write("panel-4", "\n  ".join([
    person(70, "You", la=(-24, 26), ra=(36, -10)),
    say(70, ["The crm one,", "please."], 160),
    shelf(140, 150, hot="crm"),
    card(140, 236, 200, 28, "no switcher!", "#fecaca", size=13),
    t(240, 288, "changing later = down -v, a wipe", 13),
    person(655, "Minimal", la=(-36, -8), hat="guard", badge=True),
    say(655, ["Choose now:", "fixed at first start."], 200)]), 4)

# 5. The tour says Done.
write("panel-5", "\n  ".join([
    person(90, "You", la=(-24, 26), ra=(34, -8)),
    say(90, ["Does it work?"], 170),
    person(330, "tour", la=(-40, -4), hat="guard"),
    clipboard(250, 196),
    say(330, ["Done."], 110),
    card(420, 150, 160, 26, "editor reads: 200", "#bbf7d0", size=12),
    card(420, 188, 160, 26, "viewer: 403", "#fecaca", size=12),
    card(420, 226, 160, 26, "MCP door: checked", "#fff", size=12),
    database(620, GY - 104, w=74, label="data"),
    check(600, 150)]), 5)

# 6. The agent installs it, never sees the secret
write("panel-6", "\n  ".join([
    person(100, "Agent", la=(-30, 22), ra=(34, -10), antenna=True, hat="hard"),
    say(100, ["I read the file's path,", "never the secret."], 250),
    card(160, 214, 130, 26, "secret file 0600", "#fef3c7", size=12),
    lock(310, 216),
    person(450, "You", la=(-24, 26), ra=(30, -36)),
    say(450, ["And never print the", "admin password."], 220),
    person(660, "Minimal", la=(-34, -6), hat="guard", badge=True),
    card(470, 244, 150, 26, "IP list: you add it", "#fff", size=12)]), 6)

print("panels written")
