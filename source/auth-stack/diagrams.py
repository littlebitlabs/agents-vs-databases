"""Diagrams for the Inside the Auth Stack series. Run: python3 source/auth-stack/diagrams.py <repo root>.

Facts come from minimal-auth-resolver docs/architecture.md and internal/httpapi/verify.go.
Every SVG has its own light background, so it reads the same in light and dark mode.
"""
import os
import sys
from xml.sax.saxutils import escape

ROOT = sys.argv[1]
INK, MUTED, LINE = "#0f172a", "#64748b", "#94a3b8"
HI_FILL, HI_STROKE = "#fef3c7", "#d97706"
FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif"

POSTS = {
    "overview": "inside-the-auth-stack",
    "idp": "auth-stack-identity-provider",
    "gateway": "auth-stack-gateway",
    "resolver": "auth-stack-resolver",
    "store": "auth-stack-workspace-store",
    "engine": "auth-stack-minimal-engine",
    "caller": "auth-stack-non-human-callers",
}


def t(x, y, s, size=13, anchor="middle", weight="400", fill=INK):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{fill}">{escape(s)}</text>'


def svg(w, h, title, desc, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t d" font-family="{FONT}">\n'
            f'  <title id="t">{escape(title)}</title>\n  <desc id="d">{escape(desc)}</desc>\n'
            f'  <defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0 0 L10 5 L0 10 z" fill="{MUTED}"/></marker></defs>\n'
            f'  <rect width="{w}" height="{h}" rx="14" fill="#f8fafc"/>\n  ' + "\n  ".join(body) + "\n</svg>\n")


def save(key, name, text):
    d = f"{ROOT}/content/posts/{POSTS[key]}"
    os.makedirs(d, exist_ok=True)
    open(f"{d}/{name}", "w").write(text)


def path(d, label=None, lx=0, ly=0, anchor="start", dash=False):
    da = ' stroke-dasharray="6 5"' if dash else ""
    o = f'<path d="{d}" fill="none" stroke="{MUTED}" stroke-width="1.8"{da} marker-end="url(#a)"/>'
    return o + (t(lx, ly, label, 12, anchor, fill="#334155") if label else "")


# ------------------------------------------------------------------ overview
BOXES = {  # key: x, y, w, h, title, subtitle
    "idp": (40, 90, 200, 64, "Identity provider", "Okta, Auth0, Clerk, Cognito…"),
    "caller": (40, 270, 200, 64, "Caller", "AI agent at Acme"),
    "gateway": (290, 270, 160, 64, "Gateway", "the only public port"),
    "resolver": (520, 90, 170, 64, "Resolver", "who is calling?"),
    "store": (740, 90, 190, 64, "Postgres", "workspaces, token hashes"),
    "engine": (640, 270, 200, 64, "Minimal engine", "no sign-in code"),
}
NAMES = {"idp": "the identity provider", "caller": "the caller", "gateway": "the gateway",
         "resolver": "the resolver", "store": "the workspace store in Postgres", "engine": "the Minimal engine"}


def overview(hi=None):
    o = []
    for x, w, label in ((20, 240, "Outside: the internet"), (270, 200, "Edge"), (500, 440, "Private network: never exposed")):
        o.append(f'<rect x="{x}" y="40" width="{w}" height="330" rx="12" fill="none" stroke="#cbd5e1" stroke-width="1.5" stroke-dasharray="6 5"/>')
        o.append(t(x + 12, 60, label, 12, "start", "600", MUTED))
    for k, (x, y, w, h, title, sub) in BOXES.items():
        on, off = k == hi, hi is not None and k != hi
        fill = HI_FILL if on else "#fff"
        stroke, sw = (HI_STROKE, 3) if on else (("#cbd5e1", 1.5) if off else ("#64748b", 1.5))
        col = MUTED if off else INK
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
        o.append(t(x + w / 2, y + 27, title, 15, weight="700", fill=col))
        o.append(t(x + w / 2, y + 47, sub, 12, fill=col))
        if on:
            o.append(t(x + w / 2, y - 10, "this post", 12, weight="700", fill=HI_STROKE))
    o += [
        path("M140 268 V156", "1 · sign in,", 150, 208, dash=True),
        t(162, 224, "get a token", 12, "start", fill="#334155"),
        path("M242 302 H288", None),
        t(282, 356, "2 · request + token", 12, "start", fill="#334155"),
        path("M330 268 V122 H518", "3 · POST /auth/verify", 340, 200),
        path("M520 106 H242", "4 · signing keys, cached", 380, 98, "middle", dash=True),
        f'<line x1="690" y1="122" x2="740" y2="122" stroke="{MUTED}" stroke-width="1.8"/>',
        path("M605 156 V212 H420 V268", "5 · 200 + identity headers,", 430, 230),
        t(430, 246, "or a named refusal", 12, "start", fill="#334155"),
        path("M452 302 H638", "6 · request + headers", 570, 292, "middle"),
        t(480, 400, "A refusal at step 5 goes straight back to the caller. The engine never sees that request.", 13, fill="#334155"),
    ]
    return o


DESC = ("The caller, an AI agent at Acme, signs in at the identity provider and gets a token (step 1). "
        "It sends its request with the token to the gateway, the only public port (step 2). "
        "The gateway asks the resolver, POST /auth/verify (step 3). The resolver fetches the provider's signing keys, cached (step 4), "
        "and looks up workspaces and token hashes in Postgres. It answers 200 with identity headers, or a named refusal (step 5). "
        "On 200 the gateway forwards the request with those headers to the Minimal engine (step 6). "
        "The resolver, Postgres and the engine sit on a private network.")

save("overview", "overview.svg", svg(960, 420, "One request through the auth stack", DESC, overview()))
for k in ("idp", "gateway", "resolver", "store", "engine", "caller"):
    save(k, "overview.svg", svg(960, 420, f"The auth stack, with {NAMES[k]} highlighted",
                                DESC + f" In this picture {NAMES[k]} is highlighted.", overview(k)))

# ------------------------------------------------------------------ sequence
LANES = [("Agent", 90), ("Gateway", 270), ("Resolver", 470), ("Identity provider", 670), ("Minimal engine", 860)]
X = dict(LANES)


def msg(a, b, y, s, dash=False, color=MUTED):
    x1, x2 = X[a], X[b]
    x2a = x2 - 4 if x2 > x1 else x2 + 4
    da = ' stroke-dasharray="6 5"' if dash else ""
    return (f'<line x1="{x1}" y1="{y}" x2="{x2a}" y2="{y}" stroke="{color}" stroke-width="1.8"{da} marker-end="url(#a)"/>'
            + t((x1 + x2) / 2, y - 7, s, 12, fill="#334155"))


def note(a, y, s, w=260):
    x = X[a]
    return (f'<rect x="{x - w / 2}" y="{y - 16}" width="{w}" height="26" rx="6" fill="#fff" stroke="#cbd5e1"/>'
            + t(x, y + 2, s, 12, fill="#334155"))


seq = []
for name, x in LANES:
    seq.append(f'<rect x="{x - 75}" y="24" width="150" height="38" rx="8" fill="#fff" stroke="#64748b" stroke-width="1.5"/>')
    seq.append(t(x, 48, name, 13, weight="700"))
    seq.append(f'<line x1="{x}" y1="62" x2="{x}" y2="610" stroke="#cbd5e1" stroke-width="1.5" stroke-dasharray="4 4"/>')
seq += [
    msg("Agent", "Gateway", 100, "GET orders · Authorization: Bearer <token>"),
    note("Gateway", 136, "strip identity headers, set workspace + address", 300),
    msg("Gateway", "Resolver", 180, "POST /auth/verify"),
    msg("Resolver", "Identity provider", 220, "signing keys (first time, then cached)", dash=True),
    msg("Identity provider", "Resolver", 256, "keys", dash=True),
    note("Resolver", 296, "signature, issuer, expiry, audience, workspace, roles", 340),
    '<rect x="20" y="320" width="920" height="170" rx="8" fill="#f0fdf4" stroke="#86efac" stroke-dasharray="6 4"/>',
    t(34, 340, "accepted", 12, "start", "700", "#15803d"),
    msg("Resolver", "Gateway", 368, "200 + X-Org-ID, X-User-ID, X-User-Roles…"),
    msg("Gateway", "Minimal engine", 412, "request + identity headers"),
    msg("Minimal engine", "Agent", 462, "the orders, if the viewer role may read them", dash=True),
    '<rect x="20" y="500" width="920" height="100" rx="8" fill="#fef2f2" stroke="#fca5a5" stroke-dasharray="6 4"/>',
    t(34, 520, "refused", 12, "start", "700", "#b91c1c"),
    msg("Resolver", "Gateway", 546, "401 / 403 / 429 / 503 + named reason"),
    msg("Gateway", "Agent", 584, "the same refusal · the engine is never called"),
]
SEQ_DESC = ("A sequence across five lanes: Agent, Gateway, Resolver, Identity provider and Minimal engine. "
            "The agent sends GET orders with a bearer token to the gateway. The gateway strips identity headers and sets the workspace and client address, "
            "then posts to the resolver's auth verify endpoint. The resolver fetches the provider's signing keys the first time and caches them, "
            "then checks signature, issuer, expiry, audience, workspace and roles. If accepted, it answers 200 with X-Org-ID, X-User-ID and X-User-Roles; "
            "the gateway forwards the request with those headers to the engine, and the agent gets the orders if its viewer role may read them. "
            "If refused, the resolver answers 401, 403, 429 or 503 with a named reason, the gateway returns the same refusal, and the engine is never called.")
seq_svg = svg(960, 630, "One request, in order", SEQ_DESC, seq)
save("overview", "one-request.svg", seq_svg)
save("resolver", "one-request.svg", seq_svg)

# ------------------------------------------------------------------ resolver checks, in code order
CHECKS = [
    ("Is this client address under its limit?", "429 rate_limited"),
    ("Did the gateway name a workspace?", "400 missing_slug"),
    ("Is there a credential in a header?", "401 no_credential"),
    ("Does the workspace exist, and is it active?", "401 unknown_workspace · 403 workspace_suspended"),
    ("Is the token's issuer one we trust?", "401 unknown_issuer"),
    ("Does that provider serve this workspace?", "403 workspace_not_bound"),
    ("Is the signature good (signing keys)?", "401 invalid_token · 503 verifier_unavailable"),
    ("Exact issuer, and not expired?", "401 invalid_token"),
    ("Is the audience your API?", "401 invalid_token"),
    ("Does the tenant match this workspace?", "403 no_role_in_workspace"),
    ("Is there a usable user id?", "401 invalid_token"),
    ("Does a provider role map to a Minimal role?", "403 no_role_in_workspace"),
]
c = [t(40, 40, "The resolver's checks, in the order the code runs them (a JWT from Okta)", 15, "start", "700"),
     t(40, 62, "The first check that fails answers. Nothing after it runs.", 12, "start", fill=MUTED)]
for i, (q, no) in enumerate(CHECKS):
    y = 84 + i * 40
    c.append(f'<rect x="40" y="{y}" width="430" height="30" rx="7" fill="#fff" stroke="#64748b" stroke-width="1.3"/>')
    c.append(t(56, y + 20, f"{i + 1}. {q}", 13, "start"))
    c.append(f'<line x1="472" y1="{y + 15}" x2="520" y2="{y + 15}" stroke="#fca5a5" stroke-width="1.6" stroke-dasharray="5 4" marker-end="url(#a)"/>')
    c.append(f'<rect x="524" y="{y}" width="396" height="30" rx="7" fill="#fef2f2" stroke="#fca5a5" stroke-width="1.3"/>')
    c.append(t(540, y + 20, no, 12.5, "start", "600", "#b91c1c"))
yy = 84 + len(CHECKS) * 40
c.append(f'<rect x="40" y="{yy}" width="430" height="34" rx="7" fill="#f0fdf4" stroke="#22c55e" stroke-width="1.6"/>')
c.append(t(255, yy + 22, "All passed: 200 + identity headers", 13.5, weight="700", fill="#15803d"))
c.append(t(40, yy + 62, "Store down: 503 verifier_unavailable. A workspace token (mk_…) skips 5 to 12 and is looked up by its hash instead.", 12, "start", fill=MUTED))
CHECK_DESC = ("Twelve checks in order, each with the refusal it gives. 1 client address under its limit, else 429 rate_limited. "
              "2 gateway named a workspace, else 400 missing_slug. 3 a credential in a header, else 401 no_credential. "
              "4 workspace exists and is active, else 401 unknown_workspace or 403 workspace_suspended. 5 issuer trusted, else 401 unknown_issuer. "
              "6 provider serves this workspace, else 403 workspace_not_bound. 7 signature good, else 401 invalid_token, or 503 verifier_unavailable when no keys can be fetched. "
              "8 exact issuer and not expired, else 401 invalid_token. 9 audience is your API, else 401 invalid_token. "
              "10 tenant matches, else 403 no_role_in_workspace. 11 usable user id, else 401 invalid_token. "
              "12 a provider role maps to a Minimal role, else 403 no_role_in_workspace. All passed: 200 with identity headers.")
save("resolver", "resolver-checks.svg", svg(960, yy + 84, "The resolver's checks, in order", CHECK_DESC, c))
print("diagrams written")
