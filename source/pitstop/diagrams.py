"""Before and after pictures for two Pitstop posts. Run: python3 source/pitstop/diagrams.py <repo root>.

Tiers, box names and colours follow Pitstop's own tier-by-tier picture
(docs/architecture/pitstop-architecture-tiers.svg in minimal-pitstop). Green is what changes.
"""
import sys
from xml.sax.saxutils import escape

ROOT = sys.argv[1]
W, H = 800, 584
FOUR = [(26, 131), (167, 131), (308, 131), (449, 131)]  # x, width of four boxes in a row

STYLE = """
.zone{fill:#FFF7F0;stroke:#F0C9A8;stroke-width:1.5}
.out{fill:#F4F4F5;stroke:#A1A1AA;stroke-width:1.5;stroke-dasharray:6 4}
.box{fill:#fff;stroke:#E8731A;stroke-width:1.5}
.gate{fill:#FFE8D2;stroke:#E8731A;stroke-width:2}
.db{fill:#EEF3FA;stroke:#7A93B8;stroke-width:1.5}
.cli{fill:#fff;stroke:#A1A1AA;stroke-width:1.5}
.ghost{fill:#fff;stroke:#A1A1AA;stroke-width:1.5;stroke-dasharray:6 4}
.new{fill:#ECFDF3;stroke:#15803D;stroke-width:2.5}
.t{font-size:14px;font-weight:700;fill:#1F2937;text-anchor:middle}
.s{font-size:12px;fill:#4B5563;text-anchor:middle}
.g{font-size:12px;font-weight:700;fill:#15803D;text-anchor:middle}
.z{font-size:11px;font-weight:700;fill:#9A4B0F;letter-spacing:.05em}
.zg{font-size:11px;font-weight:700;fill:#6B7280;letter-spacing:.05em}
.l{font-size:12px;fill:#374151;font-style:italic}
.ar{stroke:#374151;stroke-width:1.8;fill:none;marker-end:url(#a)}
.ar2{stroke:#374151;stroke-width:1.8;fill:none;marker-end:url(#a);marker-start:url(#a)}
.arg{stroke:#15803D;stroke-width:2.2;fill:none;marker-end:url(#g)}
"""


def text(x, y, s, cls):
    return f'<text class="{cls}" x="{x}" y="{y}">{escape(s)}</text>'


def rect(x, y, w, h, cls, r=8):
    return f'<rect class="{cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/>'


def arrow(d, cls="ar"):
    return f'<path class="{cls}" d="{d}"/>'


def box(x, y, w, h, cls, title, grey=(), green=()):
    """A bold title with short lines under it, centred in the box."""
    lines = [(s, "s") for s in grey] + [(s, "g") for s in green]
    top = y + (h - 14 - 17 * len(lines)) / 2 + 12
    parts = [rect(x, y, w, h, cls), text(x + w / 2, top, title, "t")]
    parts += [text(x + w / 2, top + 17 * i, s, c) for i, (s, c) in enumerate(lines, 1)]
    return "".join(parts)


def people_and_edge(people):
    o = [rect(16, 64, 574, 88, "out", 12), text(28, 82, "PEOPLE AND TOOLS — OUTSIDE THE STACK", "zg")]
    o += [box(x, 88, w, 58, *b) for (x, w), b in people]
    o += [arrow("M303 152 V173"), text(314, 167, "HTTPS on port 80 or 443: the only way in", "l"),
          rect(16, 176, 574, 86, "zone", 12), text(28, 194, "EDGE TIER — THE ONLY TIER REACHABLE FROM OUTSIDE", "z"),
          box(60, 202, 170, 54, "box", "Caddy", ["HTTPS and certificates"]),
          arrow("M232 229 H270"),
          box(272, 202, 274, 54, "gate", "APISIX gateway", ["drops forged identity headers,", "rate-limits every call"])]
    return o


def control(x, resolver, zitadel):
    return [rect(x, 292, 282, 126, "zone", 12), text(x + 12, 310, "CONTROL TIER — WHO ARE YOU?", "z"),
            box(x + 10, 320, 126, 88, *resolver), box(x + 146, 320, 126, 88, *zitadel)]


def application(x, core):
    return [rect(x, 292, 282, 126, "zone", 12), text(x + 12, 310, "APPLICATION TIER — THE WORK", "z"),
            box(x + 10, 320, 96, 88, "box", "App, relay", ["sample app,", "license relay"]),
            box(x + 116, 320, 156, 88, *core)]


def middle(resolver, zitadel, core, control_on_right=False):
    """Control and application tiers, with the arrows in and out of them."""
    cx, ax = (308, 16) if control_on_right else (16, 308)
    o = [arrow(f"M{cx + 100} 264 V290", "ar2"), text(cx + 110, 282, "who is this?", "l"),
         arrow(f"M{ax + 100} 262 V290"), text(ax + 110, 282, "verified call", "l")]
    o += control(cx, resolver, zitadel) + application(ax, core)
    return o + [arrow("M157 418 V446"), arrow("M449 418 V446")]


def data(core_db):
    o = [rect(16, 448, 574, 96, "zone", 12), text(28, 466, "DATA TIER — PRIVATE NETWORK", "z")]
    boxes = [("db", "Workspace tokens", ["pg-resolver"]), ("db", "Identity", ["pg-zitadel"]),
             core_db, ("db", "Sample data", ["pg-app (acme)"])]
    return o + [box(x, 476, w, 60, *b) for (x, w), b in zip(FOUR, boxes)]


def outside(y, h, yours):
    """The dashed column on the right: the thing that is yours."""
    return [rect(620, y, 168, h, "out", 12), text(632, y + 18, "YOURS, OUTSIDE", "zg"),
            box(628, y + 26, 152, h - 34, *yours)]


def save(slug, name, title, subtitle, desc, body):
    after = name == "after.svg"
    legend = "Orange: Pitstop. Blue: its databases. Dashed grey: outside the stack."
    legend += " Green: what changes." if after else ""
    markers = "".join(
        f'<marker id="{i}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" '
        f'orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="{c}"/></marker>'
        for i, c in (("a", "#374151"), ("g", "#15803D")))
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
            f'font-family="-apple-system, \'Segoe UI\', Helvetica, Arial, sans-serif">\n'
            f"<title>{escape(title)}</title><desc>{escape(desc)}</desc>\n<defs>{markers}<style>{STYLE}</style></defs>\n"
            f'<rect width="{W}" height="{H}" rx="14" fill="#fff"/>\n'
            f'<text x="16" y="30" font-size="20" font-weight="700" fill="#1F2937">{escape(title)}</text>\n'
            f'<text x="16" y="50" font-size="13" fill="#4B5563">{escape(subtitle)}</text>\n')
    foot = f'\n<text x="16" y="568" font-size="12" fill="#6B7280">{escape(legend)}</text>\n</svg>\n'
    with open(f"{ROOT}/content/posts/{slug}/{name}", "w") as f:
        f.write(head + "\n".join(body) + foot)


# ------------------------------------------------------------ make it yours: your database
RESOLVER = ("box", "Resolver", ["checks the token,", "names your role"])


def database(after):
    people = [("cli", "Browser", ["sample app"]), ("cli", "API tools", ["curl, code"]),
              ("cli", "AI assistants", ["over MCP"]), ("cli", "Minimal Studio", ["optional"])]
    zitadel = ("box", "Zitadel", ["sign-in: passwords,", "second factor"])
    core = ("gate", "Minimal Core", ["REST and MCP,", "applies your role"])
    core_db = ("db", "Core definitions", ["pg-core"])
    yours = ("ghost", "Your database", ["not connected"])
    extra = []
    if after:
        people[2] = ("cli", "AI assistants", ["over MCP"], ["your tables: locked"])
        people[3] = ("new", "Minimal Studio", [], ["you set it up here"])
        zitadel = ("new", "Zitadel", ["sign-in"], ["demo admin off,", "authenticator on"])
        core = ("new", "Minimal Core", ["REST and MCP,", "applies your role"], ["+ your rules", "+ your endpoint"])
        core_db = ("new", "Core definitions", ["pg-core"], ["+ your connection"])
        yours = ("new", "Your PostgreSQL", ["public schema,", "stays where it is"])
        extra = [arrow("M580 364 H758 V472", "arg"), text(620, 386, "your tables and", "l"), text(620, 402, "your endpoint", "l")]
    return (people_and_edge(zip(FOUR, people)) + middle(RESOLVER, zitadel, core)
            + data(core_db) + outside(448, 96, yours) + extra)


# ------------------------------------------------------------ bring your own sign-in
def sign_in(after):
    people = [((26, 272), ("cli", "People", ["browser, Minimal Studio"])),
              ((308, 272), ("cli", "Scripts and agents", ["a workspace token, no sign-in page"]))]
    zitadel = ("box", "Zitadel", ["keeps users and", "passwords, issues", "the token"])
    yours = ("ghost", "Your provider", ["not connected"])
    extra = []
    if after:
        zitadel = ("new", "Zitadel", [], ["+ your provider", "③ its own token", "you grant a role"])
        yours = ("new", "Your provider", ["Okta, Entra ID,", "SAML, Google"], ["completed: Google only"])
        extra = [arrow("M582 348 H626", "arg"), text(598, 342, "①", "l"),
                 arrow("M628 384 H584", "arg"), text(598, 378, "②", "l")]
    core = ("gate", "Minimal Core", ["REST and MCP,", "applies your role"])
    return (people_and_edge(people) + middle(RESOLVER, zitadel, core, control_on_right=True)
            + data(("db", "Core definitions", ["pg-core"])) + outside(292, 126, yours) + extra)


MINE, SIGN = "pitstop-make-it-yours", "pitstop-bring-your-own-identity"
save(MINE, "before.svg", "Before: Pitstop as installed", "Minimal serves the sample database.",
     "Callers reach Pitstop only through Caddy and the APISIX gateway. The resolver and Zitadel say who is calling. "
     "Minimal Core applies the role and serves the sample database. Your database is not connected.", database(False))
save(MINE, "after.svg", "After: your database, your rules", "The same stack. Your database stays outside it.",
     "You set things up in Minimal Studio. Minimal Core also reaches your PostgreSQL database, with your rules and your "
     "endpoint. The connection is stored with Core's definitions. The demo administrator is off, your sign-in uses an "
     "authenticator, and AI assistants stay locked out of your tables.", database(True))
save(SIGN, "before.svg", "Before: Pitstop holds the sign-in", "People sign in with accounts kept inside Pitstop.",
     "Zitadel, Pitstop's identity service, keeps the users and passwords and issues the token that the gateway and "
     "resolver check. No outside provider is connected.", sign_in(False))
save(SIGN, "after.svg", "After: your provider signs people in", "Pitstop still issues the token the stack checks.",
     "Zitadel's sign-in page offers your provider. The sign-in goes there (1), your provider sends the person back (2) "
     "and Zitadel issues its own token (3). The gateway, resolver and Minimal do not change. A new person has no role "
     "until you grant one.", sign_in(True))
print("4 diagrams written")
