import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from stick import *

B = sys.argv[1]
MS = "minimal-setup-stick-figures"


def write(name, body, n):
    d = f"{B}/content/posts/{MS}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/{name}.svg", "w").write(panel(n, body))


def file_card(x, y, s, fill="#fef3c7"):
    """A little file: card with a folded corner."""
    return (card(x, y, 196, 28, s, fill, size=12)
            + f'<path d="M{x+196-12} {y} l12 12 v-12 z" fill="#fde68a" stroke="{INK}" stroke-width="2"/>')


# 1. Your data already lives in a database
write("panel-1", "\n  ".join([
    person(130, "You", la=(-24, 26), ra=(34, -18)),
    say(130, ["My data already lives", "in a database. I need", "an API around it."], 240),
    database(330, GY - 104),
    person(590, "Agent", antenna=True, la=(-30, -24), ra=(24, 26)),
    say(590, ["And I need tools,", "not a password."], 200)]), 1)

# 2. The license portal: sign in, two files
write("panel-2", "\n  ".join([
    person(120, "You", la=(-24, 26), ra=(38, -10)),
    say(120, ["Sign in with Google", "or GitHub. Download", "two files."], 220),
    f'<rect x="360" y="110" width="300" height="140" rx="12" fill="#fffbeb" stroke="{INK}" stroke-width="2.5"/>',
    t(510, 136, "License portal", 15),
    file_card(412, 150, "minimal-license-you.json"),
    file_card(412, 188, "minimal-license-secret-you.json"),
    key(380, 180, rot=45),
    t(510, 278, "license.littlebitlabs.com", 13)]), 2)

# 3. The bouncer: relay heartbeat, not on the list, 403
write("panel-3", "\n  ".join([
    person(150, "Relay", antenna=True, la=(-24, 26), ra=(40, -14), mood="oh"),
    say(150, ["Heartbeat! It's me,", "calling from my IP."], 220),
    person(460, "license server", hat="guard", la=(-38, -20), ra=(18, 26), mood="flat"),
    stop(400, 180, "403"),
    say(460, ["Your address is not", "on the Relay access list."], 270),
    clipboard(540, 190),
    t(640, 262, "nothing becomes", 13),
    t(640, 280, "ready", 13)]), 3)

# 4. Add the IP, and the door opens
write("panel-4", "\n  ".join([
    person(130, "You", la=(-24, 26), ra=(36, -24)),
    say(130, ["One curl shows my public", "IP. I add it in the portal,", "under Relay access."], 270),
    card(360, 180, 180, 30, "Relay access: + your IP", "#bbf7d0", size=12),
    check(560, 195),
    person(640, "license server", hat="guard", la=(-30, 10), ra=(30, 10)),
    say(640, ["Listed. In", "you go."], 130)]), 4)

# 5. Five commands, three containers
write("panel-5", "\n  ".join([
    person(110, "You", la=(-24, 26), ra=(38, -16)),
    say(110, ["Five commands.", "That's the whole", "install."], 190),
    card(260, 128, 170, 28, "setup.sh", "#fef3c7", size=12),
    card(260, 164, 170, 28, "fetch-binaries.sh", "#fef3c7", size=12),
    t(345, 216, "SHA-256 checked", 12),
    card(260, 226, 170, 28, "docker compose up", "#fef3c7", size=12),
    card(450, 128, 110, 34, "minimal", "#e0e7ff", size=13),
    card(450, 176, 110, 34, "postgres", "#dbeafe", size=13),
    card(450, 224, 110, 34, "relay", "#fef9c3", size=13),
    t(505, 282, "three containers", 13),
    person(660, "Agent", antenna=True, la=(-24, 26), ra=(24, 26)),
    say(660, ["Ten minutes?"], 130)]), 5)

# 6. The pong
write("panel-6", "\n  ".join([
    person(140, "You", la=(-24, 26), ra=(40, -10)),
    say(140, ["curl the ping", "endpoint..."], 160),
    card(330, 150, 230, 44, '"message":"pong"', "#bbf7d0", size=16),
    check(585, 172),
    t(445, 230, "Minimal is up, 40 tables loaded,", 14),
    t(445, 252, "and only 127.0.0.1 is published", 14),
    database(630, GY - 104, w=74, label="your data")]), 6)

# 7. The agent gets 116 tools, under rules
write("panel-7", "\n  ".join([
    person(130, "Agent", antenna=True, la=(-24, 26), ra=(34, -26)),
    say(130, ["116 tools for me?"], 200),
    person(400, "Minimal", hat="guard", badge=True, la=(-34, -20), ra=(30, 8)),
    say(400, ["Exactly what your token", "allows. Every call", "goes in the book."], 250),
    clipboard(470, 190),
    database(620, GY - 104, w=84),
    lock(650, 232)]), 7)

print("panels written")
