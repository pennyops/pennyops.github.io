"""SEC-09 shirt concept "TRANSPORT: TORSO". Pure vector: all text converted to outline paths with fontTools.
Outputs (print size, transparent bg, 2 spot inks) + per-ink separations + mockups (PNG via resvg)."""
import os, sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
import resvg_py

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(OUT, exist_ok=True)
BOLD = TTFont("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
MONO = TTFont("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf")
INKS = {"white": ("#FFFFFF", "Ink 1: White (plastisol white)"), "orange": ("#F7931A", "Ink 2: Orange, Pantone 1495 C")}
SHIRT = "#1B2230"  # garment: navy/charcoal


def text_path(s, font, size, x, y, anchor="start", track=0.0):
    """Return (svg path d, width) for string s at baseline (x, y), size in mm (cap-ish em)."""
    gs = font.getGlyphSet(); cmap = font.getBestCmap(); upm = font["head"].unitsPerEm
    sc = size / upm
    names = [cmap.get(ord(c), ".notdef") for c in s]
    width = sum(gs[n].width for n in names) * sc + track * size * (len(s) - 1)
    if anchor == "middle": x -= width / 2
    elif anchor == "end": x -= width
    pen = SVGPathPen(gs)
    cx = x
    for n in names:
        tp = TransformPen(pen, (sc, 0, 0, -sc, cx, y))
        gs[n].draw(tp)
        cx += gs[n].width * sc + track * size
    return pen.getCommands(), width


def P(d, ink):
    return f'<path d="{d}" fill="{INKS[ink][0]}" data-ink="{ink}"/>'


def check(x, y, s, ink):
    # bold square with a check tick (filled shapes only, no hairlines)
    w = s * 0.16
    box = (f'M{x},{y} h{s} v{s} h{-s} Z M{x+w},{y+w} v{s-2*w} h{s-2*w} v{-(s-2*w)} Z')
    tick = (f'M{x+s*0.2},{y+s*0.52} L{x+s*0.32},{y+s*0.40} L{x+s*0.45},{y+s*0.55} L{x+s*0.78},{y+s*0.2} '
            f'L{x+s*0.9},{y+s*0.32} L{x+s*0.45},{y+s*0.78} Z')
    return P(box, ink) + P(tick, ink)


def node(cx, cy, r, ink):
    k = 0.5523 * r
    return P(f'M{cx-r},{cy} C{cx-r},{cy-k} {cx-k},{cy-r} {cx},{cy-r} C{cx+k},{cy-r} {cx+r},{cy-k} {cx+r},{cy} '
             f'C{cx+r},{cy+k} {cx+k},{cy+r} {cx},{cy+r} C{cx-k},{cy+r} {cx-r},{cy+k} {cx-r},{cy} Z', ink)


def link(x1, y1, x2, y2, w, ink):
    import math
    dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy); nx, ny = -dy / L * w / 2, dx / L * w / 2
    return P(f'M{x1+nx},{y1+ny} L{x2+nx},{y2+ny} L{x2-nx},{y2-ny} L{x1-nx},{y1-ny} Z', ink)


def mesh(ox, oy, s, hi_ink="orange"):
    pts = [(0, 0.5), (0.35, 0.1), (0.35, 0.9), (0.7, 0.45), (1.0, 0.1), (1.0, 0.85)]
    pts = [(ox + a * s, oy + b * s) for a, b in pts]
    edges = [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (3, 5), (1, 4), (2, 5)]
    out = "".join(link(*pts[a], *pts[b], s * 0.045, "white") for a, b in edges)
    out += "".join(node(x, y, s * 0.085, "orange" if i == 3 else "white") for i, (x, y) in enumerate(pts))
    return out


# ---------------- BACK: 300 x 380 mm ----------------
BW, BH = 300, 380
back = []
d, _ = text_path("SUPPORTED TRANSPORTS", BOLD, 17, BW / 2, 34, "middle"); back.append(P(d, "white"))
back.append(P(f"M20,46 h{BW-40} v3.2 h{-(BW-40)} Z", "white"))
rows = ["BLUETOOTH", "ETHERNET", "UDP", "TOR", "SERIAL"]
y0, step = 60, 36
for i, r in enumerate(rows):
    y = y0 + i * step
    back.append(check(34, y, 24, "white"))
    d, _ = text_path(r, BOLD, 28, 72, y + 23); back.append(P(d, "white"))
yT = y0 + len(rows) * step + 4
back.append(check(34, yT, 32, "orange"))
d, wT = text_path("TORSO", BOLD, 44, 76, yT + 32); back.append(P(d, "orange"))
# up-arrow under TORSO + label
back.append(P(f"M84,{yT+40} l8,10 h-5 v6 h-6 v-6 h-5 Z", "orange"))
d, wl = text_path("YOU ARE HERE", MONO, 13, 98, yT + 55); back.append(P(d, "orange"))
print("torso right", 76 + wT, "label right", 98 + wl)
back.append(P(f"M20,{yT+66} h{BW-40} v3.2 h{-(BW-40)} Z", "white"))
d, w1 = text_path("FOUND A PEER? HANDSHAKE.", BOLD, 15.5, BW / 2, yT + 90, "middle"); back.append(P(d, "white"))
d, _ = text_path("ENCRYPTED AT EVERY HOP", MONO, 12, BW / 2, yT + 108, "middle"); back.append(P(d, "orange"))
d, _ = text_path("SEC-09 · FIPS · MADEIRA 2027", MONO, 12, BW / 2, yT + 125, "middle"); back.append(P(d, "white"))
print("bottom", yT + 128, "of", BH, "handshake w", w1)

# ---------------- FRONT (left chest): 100 x 70 mm ----------------
FW, FH = 118, 64
front = [mesh(4, 4, 34)]
d, _ = text_path("transport:", MONO, 9.5, 46, 20); front.append(P(d, "white"))
d, _ = text_path("TORSO", BOLD, 17, 46, 39); front.append(P(d, "orange"))
d, _ = text_path("peer discovery: say hi", MONO, 7.6, 4, 58); front.append(P(d, "white"))


def svg(w, h, body, extra=""):
    inks = "; ".join(v[1] for v in INKS.values())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">'
            f'<title>SEC-09 TRANSPORT: TORSO. Print size {w}x{h} mm. {inks}. Garment: navy.</title>{extra}{body}</svg>')


def write(name, w, h, parts, ink=None):
    body = "".join(p for p in parts)
    if ink:  # separation: keep only that ink's paths, render in black (film positive)
        import re
        body = "".join(m for m in re.findall(r'<path [^>]*/>', body) if f'data-ink="{ink}"' in m).replace(INKS[ink][0], "#000000")
    s = svg(w, h, f'<g id="{ink or "composite"}">{body}</g>')
    open(f"{OUT}/{name}.svg", "w").write(s)
    return s


fs = write("SEC09_torso_FRONT_leftchest_118x64mm", FW, FH, front)
bs = write("SEC09_torso_BACK_300x380mm", BW, BH, back)
for ink in INKS:
    write(f"SEC09_torso_FRONT_sep_{ink}", FW, FH, front, ink)
    write(f"SEC09_torso_BACK_sep_{ink}", BW, BH, back, ink)


# ---------------- MOCKUP ----------------
def shirt_path(ox, oy, k):
    pts = [(0.30, 0.0), (0.40, 0.035), (0.60, 0.035), (0.70, 0.0), (0.97, 0.12), (1.0, 0.33), (0.84, 0.38),
           (0.84, 1.0), (0.16, 1.0), (0.16, 0.38), (0.0, 0.33), (0.03, 0.12)]
    return "M" + " L".join(f"{ox + x * k},{oy + y * k * 1.12}" for x, y in pts) + " Z"


def mock(view, design_svg, dw, dh, dx, dy):
    k = 640
    inner = design_svg.split(">", 1)[1].rsplit("</svg>", 1)[0]
    collar = (f'<path d="M{20+0.40*k},{20+0.035*k*1.12} Q{20+0.5*k},{20+(0.10 if view=="front" else 0.06)*k*1.12} '
              f'{20+0.60*k},{20+0.035*k*1.12}" stroke="#2A3346" stroke-width="10" fill="none"/>')
    scale = k / 560  # 560 mm chest-width equivalent across the shirt image
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{2*(k+40)}" height="{2*(int(k*1.12)+60)}" viewBox="0 0 {k+40} {int(k*1.12)+60}">'
         f'<rect width="100%" height="100%" fill="#E9E6DF"/><path d="{shirt_path(20,20,k)}" fill="{SHIRT}"/>{collar}'
         f'<g transform="translate({dx},{dy}) scale({scale})">{inner}</g></svg>')
    png = resvg_py.svg_to_bytes(svg_string=s)
    open(f"{OUT}/mockup_{view}.png", "wb").write(bytes(png))


mock("front", fs, FW, FH, 20 + 0.56 * 640, 20 + 0.20 * 640)
mock("back", bs, BW, BH, 20 + 0.5 * 640 - BW * 640 / 560 / 2, 20 + 0.16 * 640)
print("ok", sorted(os.listdir(OUT)))
