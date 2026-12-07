"""Inside the Auth Stack comics. Run: python3 source/stick-figures/scenes_auth_stack.py <repo root>.

Recurring cast: Passport office (identity provider), Doorman (gateway), ID checker (resolver),
Ledger (Postgres), Librarian (engine), Agent (caller).
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from stick import *

B = sys.argv[1]


def write(slug, n, body):
    d = f"{B}/content/posts/{slug}-stick-figures"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/panel-{n}.svg", "w").write(panel(n, "\n  ".join(body)))


# ---------------------------------------------------------------- cast
def agent(cx, label="Agent", **kw):
    return person(cx, label, antenna=True, **kw)


def doorman(cx, **kw):
    gy_cap = GY - 104
    hat = (f'<path d="M{cx-19} {gy_cap} H{cx+19} L{cx+14} {gy_cap-15} H{cx-14} Z" fill="#b91c1c" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>'
           f'<rect x="{cx-24}" y="{gy_cap-3}" width="48" height="5" rx="2" fill="{INK}"/>')
    return person(cx, "Doorman", **kw) + hat


def checker(cx, **kw):
    return person(cx, "ID checker", specs=True, **kw)


def librarian(cx, **kw):
    bun = f'<circle cx="{cx}" cy="{GY-114}" r="8" fill="#a16207" stroke="{INK}" stroke-width="2.5"/>'
    return bun + person(cx, "Librarian", **kw)


def ledger(x, label="Ledger"):
    return database(x, GY - 104, w=84, label=label)


def books(x, y):
    cols = ["#f87171", "#60a5fa", "#34d399", "#fbbf24"]
    return "".join(f'<rect x="{x+i*14}" y="{y}" width="12" height="44" rx="2" fill="{c}" stroke="{INK}" stroke-width="2"/>'
                   for i, c in enumerate(cols))


def booth(x, label="Passport office", sign="Okta", clerk=True, closed=False):
    """A stall 170 wide: sign on top, clerk behind the counter."""
    cx = x + 85
    o = [f'<rect x="{x}" y="90" width="170" height="210" rx="8" fill="#fef9c3" stroke="{INK}" stroke-width="3"/>',
         f'<rect x="{x+20}" y="102" width="130" height="28" rx="6" fill="#fff" stroke="{INK}" stroke-width="2.5"/>',
         t(cx, 122, sign, 14)]
    if clerk:
        o.append(person(cx, None, la=(-26, 14), ra=(26, 14)))
    o.append(f'<rect x="{x}" y="236" width="170" height="64" fill="#fde68a" stroke="{INK}" stroke-width="3"/>')
    if closed:
        o.append(card(x + 35, 160, 100, 32, "CLOSED", "#fecaca", size=15))
    o.append(t(cx, GY + 24, label, 15))
    return "\n  ".join(o)


def passport(x, y, s="passport", w=86):
    return card(x, y, w, 26, s, "#fde68a", size=12)


def door(x, open_=True):
    o = [f'<rect x="{x}" y="120" width="70" height="180" rx="4" fill="#e2e8f0" stroke="{INK}" stroke-width="3"/>']
    if open_:
        o.append(f'<path d="M{x} 120 L{x+40} 132 V288 L{x} 300 Z" fill="#a16207" stroke="{INK}" stroke-width="2.5"/>')
    else:
        o.append(f'<rect x="{x+6}" y="126" width="58" height="168" fill="#a16207" stroke="{INK}" stroke-width="2.5"/>')
    return "".join(o)


def strike(x1, x2, y):
    return line(x1, y, x2, y, 2, "#dc2626")


def booth_say(x, lines, w):
    """Speech from the clerk in a booth at x, bubble to the right of the booth."""
    return bubble(x + 125, 96, w, lines, (x + 104, 194))


def cross(x, y, r=14):
    return line(x - r, y - r, x + r, y + r, 4, "#dc2626") + line(x - r, y + r, x + r, y - r, 4, "#dc2626")


def lines_card(x, y, w, rows, fill="#fff", size=12):
    h = 12 + 18 * len(rows)
    o = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{fill}" stroke="{INK}" stroke-width="2.5"/>']
    for i, r in enumerate(rows):
        o.append(t(x + 12, y + 22 + 18 * i, r, size, "start"))
    return "".join(o)


# ================================================================ 1. overview
S = "inside-the-auth-stack"
write(S, 1, [agent(110, ra=(30, -26)), say(110, ["I'd like Acme's", "orders, please."], 190),
             librarian(600, la=(-30, -20)), books(500, 256), say(600, ["Lovely. Who's asking?", "Prove it first."], 220)])
write(S, 2, [agent(110, ra=(40, -8)), say(110, ["Who am I? Ask Okta."], 220),
             booth(380), passport(250, 198, "passport: viewer", 130)])
write(S, 3, [agent(130, la=(-24, 26), ra=(34, -14), mood="oh"),
             card(160, 196, 130, 26, "X-User-Roles: owner", "#fecaca", size=11), strike(170, 280, 209),
             say(130, ["I wrote myself", "a badge!"], 170),
             door(560), doorman(470, la=(-40, -12)),
             say(470, ["Badges you wrote", "yourself stay outside."], 230)])
write(S, 4, [doorman(120, ra=(40, -10)), passport(150, 196),
             say(120, ["Is this one real?"], 190),
             checker(390, la=(-34, -4)), clipboard(410, 196),
             say(390, ["Okta's stamp. Not expired.", "Acme is in the book.", "Role: viewer."], 260),
             ledger(600)])
write(S, 5, [doorman(110, ra=(40, -10)), card(146, 196, 110, 26, "acme · viewer", "#bbf7d0", size=12),
             say(110, ["Checked and", "stamped."], 150),
             librarian(420, la=(-30, -6), ra=(30, -8)), books(470, 256), table_icon(330, 200),
             say(420, ["Viewers may read orders.", "Here you go."], 240),
             agent(640, la=(-30, -20)), check(640, 120)])
write(S, 6, [agent(100, mood="worried"), passport(40, 250, "expired", 86),
             checker(320, la=(-34, -30)), stop(270, 184, "401"),
             say(320, ["Expired. That's a", "401, invalid_token."], 220),
             librarian(580, mood="flat"), books(616, 256),
             say(580, ["I never even", "heard about it."], 170)])

# ================================================================ 2. identity provider
S = "auth-stack-identity-provider"
write(S, 1, [agent(110, ra=(40, -10)), say(110, ["I need to prove", "who I am."], 170),
             booth(240), booth_say(240, ["Sign in here,", "with us. Not at", "the library."], 160),
             librarian(640, mood="smile"), books(560, 256)])
write(S, 2, [booth(40), lines_card(250, 110, 230, ["issuer: acme.okta.com", "audience: api://default",
                                                  "groups: minimal-viewers", "signed by Okta"], "#fde68a"),
             agent(600, la=(-50, -26)), say(600, ["A passport,", "signed."], 140),
             t(365, 218, "Four things Minimal reads", 14, fill="#b45309")])
write(S, 3, [booth(40), checker(380, la=(-60, -12)), key(250, 205, 180),
             say(380, ["Your public signing", "keys, please. I'll", "keep a copy."], 210)])
write(S, 4, [checker(120, ra=(36, -8)), clipboard(150, 196),
             say(120, ["My role map."], 160),
             lines_card(300, 120, 270, ["minimal-viewers  ->  viewer", "minimal-editors  ->  editor",
                                        "anything else  ->  nothing"], "#fff", 13),
             agent(640, la=(-24, 26)), check(640, 120)])
write(S, 5, [booth(40, clerk=False, closed=True), checker(380, la=(-30, -30), ra=(30, -30), mood="worried"),
             stop(470, 180, "503"),
             say(380, ["No keys cached, nothing", "to compare. Nobody", "gets in."], 240),
             agent(620, mood="flat")])
write(S, 6, [booth(40), booth_say(40, ["Passwords", "stay with me."], 140),
             librarian(470), books(500, 256),
             say(470, ["And I never", "see one."], 130),
             agent(620), say(620, ["I just carry", "the passport."], 150)])

# ================================================================ 3. gateway
S = "auth-stack-gateway"
write(S, 1, [door(320), doorman(240, ra=(40, -30)),
             say(240, ["One door. Everyone", "comes through me."], 210),
             t(540, 160, "Behind the door:", 14, "start"),
             t(540, 184, "ID checker,", 14, "start"), t(540, 206, "Ledger, Librarian.", 14, "start"),
             t(540, 230, "No other way in.", 14, "start", fill="#b45309")])
write(S, 2, [agent(110, mood="oh"), card(140, 196, 130, 26, "X-User-Roles: owner", "#fecaca", size=11),
             say(110, ["But I'm owner!", "It says so."], 160),
             doorman(400, la=(-60, -12)), strike(150, 260, 209),
             say(400, ["You wrote that yourself.", "It stays here."], 240),
             door(560)])
write(S, 3, [doorman(150, ra=(40, -20)), card(196, 160, 210, 26, "workspace: acme (from the address)", "#bbf7d0", size=11),
             card(196, 196, 210, 26, "client address: the real one", "#bbf7d0", size=11),
             say(150, ["I write these.", "Not you."], 150),
             agent(560, mood="flat")])
write(S, 4, [agent(80), passport(110, 196),
             doorman(300, ra=(44, -24)), say(300, ["Checker, is this", "passport real?"], 180),
             checker(540, la=(-40, -20)), clipboard(560, 196),
             say(540, ["Checking. Same", "rules for everyone."], 200)])
write(S, 5, [agent(110, mood="worried"), passport(40, 250, "expired", 86),
             doorman(350, la=(-34, -30)), stop(300, 184, "401"),
             say(350, ["Refused: invalid_token.", "The Librarian never", "hears about you."], 240),
             door(560, open_=False)])
write(S, 6, [doorman(160, la=(-30, -30), ra=(30, -30), mood="worried"),
             say(160, ["No answer from the", "checker? Then the", "door stays shut."], 200),
             f'<rect x="360" y="200" width="70" height="100" rx="6" fill="#e2e8f0" stroke="{INK}" stroke-width="2.5"/>',
             t(395, 186, "checker: out", 14, fill="#64748b"),
             door(560, open_=False)])

# ================================================================ 4. resolver
S = "auth-stack-resolver"
write(S, 1, [checker(130, ra=(36, -8)), clipboard(160, 196),
             say(130, ["Same checks, same", "order, every time."], 210),
             lines_card(330, 96, 320, ["1  too many calls from here?", "2  which workspace?", "3  whose stamp is this?",
                                       "4  signature real?", "5  expired? made for us?", "6  which role?"], "#fff", 13)])
write(S, 2, [checker(130, la=(-24, 26), ra=(40, -14)), passport(180, 180),
             say(130, ["Does the stamp match", "Okta's public keys?"], 220),
             key(380, 200), t(450, 205, "=", 28), passport(480, 192, "signature"),
             check(620, 205)])
write(S, 3, [checker(120, ra=(36, -6)),
             card(260, 120, 230, 30, "issuer exactly Acme's Okta", "#fff", size=13), check(520, 135),
             card(260, 166, 230, 30, "not expired", "#fff", size=13), check(520, 181),
             card(260, 212, 230, 30, "audience: api://default", "#fff", size=13), check(520, 227),
             say(120, ["Exact, fresh,", "made for us."], 160)])
write(S, 4, [checker(130, ra=(44, -10)), say(130, ["Is acme in", "the book?"], 140),
             ledger(330), card(440, 160, 150, 30, "acme · active", "#bbf7d0", size=13),
             t(515, 214, "workspace ids come", 12), t(515, 230, "from here, not the token", 12)])
write(S, 5, [checker(130, ra=(44, -10)), card(180, 196, 120, 26, "200 · viewer", "#bbf7d0", size=13),
             say(130, ["minimal-viewers", "maps to viewer."], 190),
             doorman(460, la=(-40, -8)), say(460, ["Then in", "it goes."], 120)])
write(S, 6, [checker(110, la=(-30, -30), ra=(30, -30)),
             say(110, ["Every no", "has a name."], 140),
             stop(270, 120, "401", r=22), t(305, 126, "invalid_token", 13, "start"),
             stop(270, 176, "403", r=22), t(305, 182, "no_role_in_workspace", 13, "start"),
             stop(500, 120, "429", r=22), t(535, 126, "rate_limited", 13, "start"),
             stop(500, 176, "503", r=22), t(535, 182, "verifier_unavailable", 13, "start"),
             t(450, 240, "In doubt? The answer is no.", 15, fill="#b45309")])

# ================================================================ 5. workspace store
S = "auth-stack-workspace-store"
write(S, 1, [checker(130, ra=(44, -10)), say(130, ["Is acme in", "the book?"], 140),
             ledger(330), lines_card(450, 130, 190, ["acme      active", "globex    suspended"], "#fff", 13)])
write(S, 2, [ledger(80), card(220, 130, 180, 30, "workspaces", "#dbeafe", size=14),
             card(220, 176, 180, 30, "token hashes", "#dbeafe", size=14),
             card(440, 130, 200, 30, "passwords", "#fecaca", size=14), strike(470, 610, 145),
             card(440, 176, 200, 30, "raw tokens", "#fecaca", size=14), strike(470, 610, 191),
             t(380, 250, "What the Ledger keeps, and what it never keeps", 14)])
write(S, 3, [person(120, "Admin", ra=(40, -16)), card(160, 180, 130, 26, "mk_7f2c…  viewer", "#fde68a", size=12),
             say(120, ["Shown once.", "Copy it now."], 150),
             arrow(310, 240, 430, 240),
             ledger(470), card(580, 196, 110, 26, "sha256: a3f9…", "#dbeafe", size=11)])
write(S, 4, [agent(100, label="Globex agent"), passport(130, 196),
             checker(360, la=(-34, -30)), stop(310, 184, "403"),
             say(360, ["globex is suspended.", "workspace_suspended."], 240),
             ledger(560)])
write(S, 5, [checker(160, la=(-30, -30), ra=(30, -30), mood="worried"),
             stop(260, 180, "503"),
             say(160, ["The Ledger isn't", "answering. So: no."], 210),
             ledger(450), t(492, 140, "z z z", 18, fill="#64748b")])

# ================================================================ 6. engine
S = "auth-stack-minimal-engine"
write(S, 1, [librarian(200, la=(-30, -20), ra=(30, -20)), books(260, 256),
             say(200, ["I don't check", "passports. Never have."], 230),
             f'<rect x="420" y="150" width="240" height="120" rx="10" fill="#fff" stroke="{INK}" stroke-width="2.5"/>',
             t(540, 182, "No password code.", 14), t(540, 208, "No token code.", 14), t(540, 234, "Just roles and rules.", 14)])
write(S, 2, [doorman(120, ra=(44, -10)), lines_card(160, 170, 170, ["X-Org-ID: acme", "X-User-ID: 00u…", "X-User-Roles: viewer"], "#bbf7d0", 11),
             librarian(470, la=(-40, -12)), books(510, 256),
             say(470, ["A slip from the Doorman.", "That I trust."], 240)])
write(S, 3, [agent(100, mood="oh"), say(100, ["Is there a", "side door?"], 140),
             f'<rect x="260" y="120" width="70" height="180" rx="4" fill="#e2e8f0" stroke="{INK}" stroke-width="3"/>',
             f'<rect x="266" y="126" width="58" height="168" fill="#475569" stroke="{INK}" stroke-width="2.5"/>',
             lock(281, 200), t(295, 112, "private", 13),
             librarian(530, mood="flat"), say(530, ["No. Only the front", "door reaches me."], 200)])
write(S, 4, [librarian(150, ra=(44, -8)), books(40, 256), table_icon(196, 200),
             say(150, ["Viewers may read orders.", "Here they are."], 240),
             agent(460, la=(-40, -12)), check(460, 120)])
write(S, 5, [agent(120, ra=(30, -26), mood="oh"), say(120, ["Delete an order?"], 180),
             librarian(420, la=(-34, -30), mood="flat"), stop(370, 184, "403"),
             say(420, ["Not for a viewer."], 180), books(470, 256)])
write(S, 6, [person(110, "Developer", ra=(40, -14)), card(150, 190, 150, 26, "curl -H X-User-Roles", "#fde68a", size=11),
             t(225, 236, "development", 13, fill="#b45309"),
             librarian(380), say(380, ["Dev: you write the slip.", "Production: only", "the checker does."], 230),
             checker(600)])

# ================================================================ 7. non-human callers
S = "auth-stack-non-human-callers"
write(S, 1, [agent(110), person(330, "CI job", hat="hard"), person(550, "Script", la=(-24, 26), ra=(24, 26), mood="flat"),
             say(330, ["None of us can", "type a password."], 200)])
write(S, 2, [agent(120, ra=(40, -8)), passport(160, 196),
             say(120, ["Mine comes from", "Acme's Okta."], 180),
             booth(420), check(620, 120)])
write(S, 3, [person(130, "CI job", hat="hard", ra=(40, -10)), card(170, 196, 160, 26, "repo: acme/orders", "#fde68a", size=12),
             say(130, ["My platform mints a", "token each run.", "Nothing stored."], 220),
             checker(520, la=(-40, -10)), say(520, ["Your repo maps", "to editor. In."], 170)])
write(S, 4, [person(130, "Other CI job", hat="hard", ra=(40, -10), mood="oh"), card(170, 196, 160, 26, "repo: someone/else", "#fecaca", size=12),
             checker(470, la=(-34, -30)), stop(420, 184, "403"),
             say(470, ["Not your repo.", "no_role_in_workspace."], 230)])
write(S, 5, [person(110, "Admin", ra=(40, -14)), card(150, 190, 150, 26, "mk_… viewer · 90 days", "#fde68a", size=11),
             person(400, "Script", la=(-40, -10)), say(400, ["One fixed header.", "Smallest role."], 190),
             ledger(570, label="Ledger"), card(560, 120, 120, 26, "hash only", "#dbeafe", size=12)])
write(S, 6, [agent(80, ra=(30, -20)), say(80, ["Over MCP too?"], 150),
             doorman(250), checker(420), librarian(590),
             arrow(110, 286, 220, 286), arrow(280, 286, 390, 286), arrow(450, 286, 560, 286),
             t(420, 86, "Same door, same checks.", 15, fill="#b45309")])
write(S, 7, [agent(90), person(230, "CI job", hat="hard"), person(370, "Script", mood="smile"),
             card(40, 70, 380, 30, "each holds a token, never a DB password", "#bbf7d0", size=13),
             ledger(560, label="Database"), lock(588, 232)])
print("auth stack panels written")
