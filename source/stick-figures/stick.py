"""Tiny stick-figure comic toolkit. Every panel is a 720x360 SVG on a warm paper background."""
import base64
from xml.sax.saxutils import escape

import os
HERE = os.path.dirname(os.path.abspath(__file__))
INK = "#0f172a"
FONT = "'Segoe Print','Bradley Hand','Marker Felt','Comic Sans MS',ui-rounded,system-ui,sans-serif"
LB64 = base64.b64encode(open(f"{HERE}/../../assets/logo.png", "rb").read()).decode()
GY = 300  # ground line


def icon_path(name):
    import re
    return re.search(r' d="([^"]+)"', open(f"{HERE}/{name}.svg").read()).group(1)


def t(x, y, s, size=15, anchor="middle", weight="600", fill=INK):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{fill}">{escape(s)}</text>'


def line(x1, y1, x2, y2, w=3, c=INK, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"{d}/>'


def arrow(x1, y1, x2, y2, c=INK, dash="7 6"):
    return line(x1, y1, x2, y2, 2.5, c, dash) + f'<polygon points="{x2},{y2} {x2-9},{y2-6} {x2-9},{y2+6}" fill="{c}"/>'


def person(cx, label=None, la=(-24, 26), ra=(24, 26), mood="smile", antenna=False, hat=None, badge=False, specs=False):
    gy = GY
    sh = gy - 66
    o = [f'<circle cx="{cx}" cy="{gy-92}" r="17" fill="#fff" stroke="{INK}" stroke-width="3"/>',
         line(cx, gy - 75, cx, gy - 38),
         line(cx, gy - 38, cx - 17, gy), line(cx, gy - 38, cx + 17, gy),
         line(cx, sh, cx + la[0], sh + la[1]), line(cx, sh, cx + ra[0], sh + ra[1])]
    ey = gy - 96
    if specs:
        o.append(f'<rect x="{cx-14}" y="{ey-5}" width="28" height="9" rx="3" fill="{INK}"/>')
    else:
        o += [f'<circle cx="{cx-6}" cy="{ey}" r="2.2" fill="{INK}"/>', f'<circle cx="{cx+6}" cy="{ey}" r="2.2" fill="{INK}"/>']
    mouths = {"smile": f"M{cx-7} {gy-86} Q{cx} {gy-79} {cx+7} {gy-86}",
              "flat": f"M{cx-6} {gy-84} H{cx+6}",
              "worried": f"M{cx-7} {gy-82} Q{cx} {gy-89} {cx+7} {gy-82}"}
    if mood == "oh":
        o.append(f'<circle cx="{cx}" cy="{gy-83}" r="3.2" fill="none" stroke="{INK}" stroke-width="2"/>')
    else:
        o.append(f'<path d="{mouths[mood]}" fill="none" stroke="{INK}" stroke-width="2.2" stroke-linecap="round"/>')
    if antenna:
        o += [line(cx, gy - 109, cx, gy - 122, 2.5), f'<circle cx="{cx}" cy="{gy-125}" r="4.5" fill="#f59e0b" stroke="{INK}" stroke-width="2"/>']
    if hat == "guard":
        o.append(f'<path d="M{cx-19} {gy-104} H{cx+19} L{cx+14} {gy-119} H{cx-14} Z" fill="#4f46e5" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>')
    if hat == "hard":
        o.append(f'<path d="M{cx-19} {gy-104} Q{cx} {gy-128} {cx+19} {gy-104} Z" fill="#facc15" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>')
    if badge:
        o.append(f'<circle cx="{cx}" cy="{gy-50}" r="13" fill="#fff" stroke="{INK}" stroke-width="2"/>'
                 f'<image href="data:image/png;base64,{LB64}" x="{cx-10}" y="{gy-60}" width="20" height="20"/>')
    if label:
        o.append(t(cx, gy + 24, label, 15))
    return "\n  ".join(o)


def hand(cx, la_or_ra, side):
    """Absolute hand position for an arm offset."""
    return (cx + la_or_ra[0], GY - 66 + la_or_ra[1])


def database(x, y, w=84, h=104, label="Database"):
    r = w / 2
    o = [f'<path d="M{x} {y+12} V{y+h-12} A{r} 12 0 0 0 {x+w} {y+h-12} V{y+12}" fill="#bfdbfe" stroke="{INK}" stroke-width="3"/>',
         f'<ellipse cx="{x+r}" cy="{y+12}" rx="{r}" ry="12" fill="#dbeafe" stroke="{INK}" stroke-width="3"/>',
         f'<path d="M{x} {y+44} A{r} 12 0 0 0 {x+w} {y+44}" fill="none" stroke="{INK}" stroke-width="2"/>',
         f'<path d="M{x} {y+76} A{r} 12 0 0 0 {x+w} {y+76}" fill="none" stroke="{INK}" stroke-width="2"/>']
    if label:
        o.append(t(x + r, GY + 24, label, 15))
    return "\n  ".join(o)


def key(x, y, rot=0):
    return (f'<g transform="translate({x},{y}) rotate({rot})" fill="none" stroke="#b45309" stroke-width="3" stroke-linecap="round">'
            f'<circle r="8"/><path d="M8 0 H34 M26 0 V8 M32 0 V6"/></g>')


def card(x, y, w, h, s, fill="#fff", c=INK, size=13):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{fill}" stroke="{c}" stroke-width="2.5"/>'
            + t(x + w / 2, y + h / 2 + size * 0.36, s, size))


def bubble(x, y, w, lines, tail, size=15):
    h = 16 + 21 * len(lines)
    tx, ty = tail
    bx = min(max(tx, x + 22), x + w - 22)
    by = y + h if ty > y else y
    sgn = 1 if ty > y else -1
    o = [f'<polygon points="{bx-9},{by} {bx+9},{by} {tx},{ty}" fill="#fff" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>',
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#fff" stroke="{INK}" stroke-width="2.5"/>',
         f'<line x1="{bx-8}" y1="{by}" x2="{bx+8}" y2="{by}" stroke="#fff" stroke-width="4"/>']
    for i, s in enumerate(lines):
        o.append(t(x + w / 2, y + 26 + 21 * i, s, size))
    return "\n  ".join(o)


def say(cx, lines, w, size=15):
    """Speech bubble just above a person at cx, tail to the head."""
    h = 16 + 21 * len(lines)
    x = min(max(cx - w / 2, 24), 704 - w)
    return bubble(x, GY - 150 - h, w, lines, (cx, GY - 107), size)


def stop(x, y, s="403", r=24):
    import math
    pts = " ".join(f"{x + r*math.cos(math.radians(22.5 + 45*i)):.1f},{y + r*math.sin(math.radians(22.5 + 45*i)):.1f}" for i in range(8))
    return f'<polygon points="{pts}" fill="#ef4444" stroke="{INK}" stroke-width="2.5"/>' + t(x, y + 6, s, 16, fill="#fff", weight="700")


def lock(x, y):
    return (f'<path d="M{x+6} {y} V{y-9} A8 8 0 0 1 {x+22} {y-9} V{y}" fill="none" stroke="{INK}" stroke-width="3"/>'
            f'<rect x="{x}" y="{y}" width="28" height="22" rx="4" fill="#fde68a" stroke="{INK}" stroke-width="2.5"/>'
            f'<circle cx="{x+14}" cy="{y+11}" r="3" fill="{INK}"/>')


def check(x, y, r=13):
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="#22c55e" stroke="{INK}" stroke-width="2.5"/>'
            f'<path d="M{x-6} {y} L{x-1} {y+5} L{x+7} {y-5}" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>')


def table_icon(x, y, w=46, h=34):
    o = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="#fff" stroke="{INK}" stroke-width="2.5"/>']
    for i in (1, 2):
        o.append(line(x, y + i * h / 3, x + w, y + i * h / 3, 2))
    o.append(line(x + w / 2, y, x + w / 2, y + h, 2))
    return "".join(o)


def clipboard(x, y):
    return (f'<rect x="{x}" y="{y}" width="34" height="44" rx="4" fill="#fff" stroke="{INK}" stroke-width="2.5"/>'
            f'<rect x="{x+10}" y="{y-4}" width="14" height="8" rx="2" fill="{INK}"/>'
            + line(x + 7, y + 16, x + 27, y + 16, 2) + line(x + 7, y + 25, x + 27, y + 25, 2) + line(x + 7, y + 34, x + 20, y + 34, 2))


def panel(n, body, tag_fill=INK):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 360" role="img" aria-labelledby="t" font-family="{FONT}">\n'
            f'  <title id="t">Panel {n}</title>\n'
            f'  <rect x="3" y="3" width="714" height="354" rx="16" fill="#fffdf7" stroke="{INK}" stroke-width="4"/>\n'
            f'  {line(30, GY, 690, GY, 2.5, "#cbd5e1")}\n'
            f'  <circle cx="34" cy="34" r="17" fill="{tag_fill}"/>{t(34, 40, str(n), 17, fill="#fff", weight="700")}\n'
            f'  {body}\n</svg>\n')
