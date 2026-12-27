"""RIKA front glass: cut outline + back-face engraving + dead-front paint mask, from one set of shapes.

Positions come from enclosure/nova.scad (panel frame, mm: x right, z up, the body's front face 96 x 64).
Writes enclosure/out/front/:
  rika_front_preview.png      how it looks from the front (with a lit screen), for you / the shop
  rika_front_fit_test.pdf     print at 100 %: lay it in the recess, check the screen + knob line up
  rika_front_SHOP.svg / .dxf  MIRRORED (engraved on the back face): layer CUT (outline + 8 mm knob hole),
                              layer ENGRAVE (lines = vector score, closed shapes = fill engrave)
  rika_front_MASK.svg         MIRRORED: back-paint matte black everything except the screen window (optional)
Run: python tools/front_art.py
"""
import math
import os
import sys

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import OverlapMode, instantiateVariableFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "firmware"))
import ui_assets  # noqa: E402  (Rika's own pixel icons)

OUT = os.path.join(ROOT, "enclosure", "out", "front")

# ---------------------------------------------------------------- nova.scad numbers (panel frame)
W, H = 96, 64
RIM, R = 2.2, 8
ACR = (RIM, RIM, W - RIM, H - RIM)             # acrylic: x0, z0, x1, z1
ACR_R = R - RIM
KNOB, KNOB_HOLE = (69.0, 35.0), 8.0            # 8 mm (was 7.5): no rubbing if the module sits a little off
RING_R = 7 + 5                                 # silver ring outer radius (KNOB_CAP_D/2 + 5)
SCREEN = (19.0, 27.0, 54.0, 47.0)              # the module's dark glass area: x0, z0, x1, z1
OLED = (29.4, 14.7)                            # lit area of the 1.3" panel
WINDOW = (20.0, 28.0, 53.0, 46.0)              # unpainted window in the dead-front mask
PLATE_WIN = (17.0, 25.0, 56.0, 49.0)           # the opening in the printed plate (sliced from rika_shell.stl)
LINE = 0.3                                     # engraved line width

# ---------------------------------------------------------------- shapes
lines, fills = [], []                          # polylines [(x, z)...] / closed polygons [[(x, z)...], ...] (even-odd)


def pl(*pts):
    lines.append(list(pts))


def rrect(x0, z0, x1, z1, r, n=8):
    pts = []
    for cx, cz, a0 in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts + [pts[0]]


def circle(cx, cz, r, n=72):
    return [(cx + r * math.cos(2 * math.pi * i / n), cz + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]


def arc(cx, cz, r, a0, a1, n=24):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def tri(cx, cz, ang, s=1.5):                   # a small arrow pointing along ang (deg)
    a = math.radians(ang)
    tip = (cx + s * math.cos(a), cz + s * math.sin(a))
    l = (cx + s * 0.6 * math.cos(a + 2.3), cz + s * 0.6 * math.sin(a + 2.3))
    r = (cx + s * 0.6 * math.cos(a - 2.3), cz + s * 0.6 * math.sin(a - 2.3))
    fills.append([[tip, l, r, tip]])


def hatch(x, z, n=4, w=1.0, h=2.2, gap=0.8, slant=1.0):    # //// marks
    for i in range(n):
        x0 = x + i * (w + gap)
        fills.append([[(x0, z), (x0 + w, z), (x0 + w + slant, z + h), (x0 + slant, z + h), (x0, z)]])


def cross(cx, cz, s=1.6):
    pl((cx - s, cz), (cx + s, cz))
    pl((cx, cz - s), (cx, cz + s))


def icon(name, cx, cz, px=0.34):               # one of Rika's screen icons, engraved pixel by pixel
    w, h, rows = ui_assets.ICONS[name]
    x0, z1 = cx - w * px / 2, cz + h * px / 2
    for y, row in enumerate(rows):
        for x in range(w):
            if row >> (w - 1 - x) & 1:
                a, b = x0 + x * px, z1 - (y + 1) * px
                fills.append([[(a, b), (a + px, b), (a + px, b + px), (a, b + px), (a, b)]])


class _Flatten(BasePen):
    def __init__(self, gs):
        super().__init__(gs)
        self.contours, self.cur = [], []

    def _moveTo(self, p):
        self.cur = [p]

    def _lineTo(self, p):
        self.cur.append(p)

    def _curveToOne(self, p1, p2, p3):
        p0 = self.cur[-1]
        for i in range(1, 9):
            t = i / 8
            u = 1 - t
            self.cur.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                             u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))

    def _closePath(self):
        if self.cur:
            self.contours.append(self.cur + [self.cur[0]])
        self.cur = []

    _endPath = _closePath


_FONTS = {}


def font(weight):
    if weight not in _FONTS:
        f = TTFont(r"C:\Windows\Fonts\bahnschrift.ttf")
        # REMOVE: a variable font's glyphs are built from overlapping parts; merged, they fill (and cut) cleanly
        _FONTS[weight] = instantiateVariableFont(f, {"wght": weight, "wdth": 100}, overlap=OverlapMode.REMOVE)
    return _FONTS[weight]


def text(s, x, z, cap, weight=700, track=0.0, anchor="left"):
    """Text as filled outlines. cap = capital height in mm; track = extra mm between letters."""
    f = font(weight)
    gs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
    k = cap / f["OS/2"].sCapHeight
    adv = [hmtx[cmap[ord(c)]][0] * k + track for c in s]
    width = sum(adv) - track
    x -= {"left": 0, "center": width / 2, "right": width}[anchor]
    for c, a in zip(s, adv):
        pen = _Flatten(gs)
        gs[cmap[ord(c)]].draw(pen)
        if pen.contours:
            fills.append([[(x + px * k, z + py * k) for px, py in ct] for ct in pen.contours])
        x += a
    return width


# ---------------------------------------------------------------- the design (as seen from the front)
sx0, sz0, sx1, sz1 = SCREEN
kx, kz = KNOB

# screen bezel: drawn right on the plate opening's edge (hides that edge), chamfered corners, a left bracket
bx0, bz0, bx1, bz1 = PLATE_WIN
pl((bx0 + 2.5, bz1), (bx1 - 1.2, bz1), (bx1, bz1 - 1.2), (bx1, bz0 + 1.2), (bx1 - 1.2, bz0),
   (bx0, bz0), (bx0, bz1 - 2.5), (bx0 + 2.5, bz1))
pl((bx0 + 6, bz1 + 1.4), (bx0 - 1.4, bz1 + 1.4), (bx0 - 1.4, bz1 - 6))             # outer bracket, top-left
pl((bx0 - 1.4, bz0 + 5), (bx0 - 1.4, bz0 - 1.4), (bx0 + 4, bz0 - 1.4))             # outer bracket, bottom-left

# Rika's pages under the screen, in turning order
PAGE_ICONS = ("home", "timer", "note", "game", "cpu", "bars", "gear")
cx_mid, gap = (sx0 + sx1) / 2, 5.0
for i, n in enumerate(PAGE_ICONS):
    icon(n, cx_mid + (i - 3) * gap, bz0 - 4.4)

# the knob dial: ticks + arcs on the right, arrows up / right / down
for a in (-60, -30, 0, 30, 60):
    r0, r1 = RING_R + 1.0, RING_R + (2.2 if a == 0 else 1.6)
    t = math.radians(a)
    pl((kx + r0 * math.cos(t), kz + r0 * math.sin(t)), (kx + r1 * math.cos(t), kz + r1 * math.sin(t)))
lines.append(arc(kx, kz, RING_R + 3.2, 12, 72))
lines.append(arc(kx, kz, RING_R + 3.2, -72, -12))
tri(kx, kz + RING_R + 4.2, 90)
tri(kx, kz - RING_R - 4.2, -90)
tri(kx + RING_R + 4.6, kz, 0)

# wordmark, bottom-left
text("RIKA", 7.0, 9.4, 5.2, weight=700, track=0.5)
text("DESK COMPANION", 7.2, 5.6, 1.5, weight=350, track=0.45)

# bottom rail: a line that dips under the page dots, then the model plate
pl((35, 6.6), (40, 6.6), (42, 4.6), (64, 4.6), (66, 6.6), (72, 6.6))
for i in range(7):                                                                    # page dots (first = here)
    c = (45 + i * 2.6, 6.4)
    if i == 0:
        lines.append(circle(*c, 0.55, 24))
    else:
        fills.append([circle(*c, 0.32, 16)])
pl((74.2, 8.6), (85.6, 8.6), (85.6, 4.2), (72.6, 4.2), (72.6, 7.0), (74.2, 8.6))     # plate, chamfered corner
text("RK-01", 79.1, 5.4, 1.9, weight=500, track=0.25, anchor="center")
hatch(86.8, 4.2, n=3, w=0.9, h=2.0, gap=0.7, slant=0.9)

# top: hatch + rail top-left, bracket + crosshair top-right, crosshair + bracket lower corners
hatch(6.2, 56.8, n=4, w=0.9, h=2.0, gap=0.7, slant=0.9)
pl((14.2, 57.8), (34, 57.8), (35.5, 59.3), (48, 59.3))
pl((80, 59.3), (87.5, 59.3), (90.6, 56.2), (90.6, 50))
cross(87.4, 53.0, 1.3)
cross(6.4, 19.6, 1.3)
pl((90.6, 22), (90.6, 12.5), (89.0, 10.9))

# ---------------------------------------------------------------- cut + mask
cut = [rrect(*ACR, ACR_R), circle(kx, kz, KNOB_HOLE / 2)]
mask_window = rrect(*WINDOW, 1.0, 4)


# ---------------------------------------------------------------- output helpers
def mirror(p):
    return (W - p[0], p[1])


def svg_path(contours, flip):
    out = []
    for c in contours:
        pts = [mirror(p) if flip else p for p in c]
        out.append("M" + " L".join("%.3f,%.3f" % (x, H - z) for x, z in pts) + " Z")
    return " ".join(out)


def svg(fn, flip, cut_layer=True, engrave=True, mask=False, title=""):
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" width="%dmm" height="%dmm" viewBox="0 0 %d %d">' % (W, H, W, H),
         '<title>%s</title>' % title]
    if mask:
        o.append('<g id="MASK_paint_black"><path fill="#000" fill-rule="evenodd" d="%s %s"/></g>'
                 % (svg_path([cut[0]], flip), svg_path([mask_window], flip)))
    if engrave:
        o.append('<g id="ENGRAVE_LINES" fill="none" stroke="#0000ff" stroke-width="%.2f" stroke-linejoin="round" '
                 'stroke-linecap="round">' % LINE)
        for l in lines:
            pts = [mirror(p) if flip else p for p in l]
            o.append('<polyline points="%s"/>' % " ".join("%.3f,%.3f" % (x, H - z) for x, z in pts))
        o.append('</g><g id="ENGRAVE_FILL" fill="#000" fill-rule="evenodd" stroke="none">')
        for f in fills:
            o.append('<path d="%s"/>' % svg_path(f, flip))
        o.append('</g>')
    if cut_layer:
        o.append('<g id="CUT" fill="none" stroke="#ff0000" stroke-width="0.1">')
        for c in cut:
            o.append('<path d="%s"/>' % svg_path([c], flip))
        o.append('</g>')
    o.append('</svg>')
    open(os.path.join(OUT, fn), "w", encoding="utf-8").write("\n".join(o))


HATCH = 0.1          # mm between fill lines: under "line engraving" they merge into a solid fill


def hatch_lines(f, pitch=HATCH):
    """Even-odd scanline fill of one shape (its contours) -> horizontal segments [(x0, z), (x1, z)]."""
    zs = [p[1] for c in f for p in c]
    out, z = [], min(zs) + pitch / 2
    while z < max(zs):
        xs = []
        for c in f:
            for (x0, z0), (x1, z1) in zip(c, c[1:]):
                if (z0 <= z) != (z1 <= z):
                    xs.append(x0 + (z - z0) * (x1 - x0) / (z1 - z0))
        xs.sort()
        out += [[(xs[i], z), (xs[i + 1], z)] for i in range(0, len(xs) - 1, 2)]
        z += pitch
    return out


def dxf(fn, flip, cut_only=False):
    """R12 DXF. Laser shops (HyperFabs) assign the job BY COLOUR, so each kind gets its own:
    red = CUT (outline + knob hole), blue = LINE engrave (thin lines), black = AREA/fill engrave (text, icons)."""
    o = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]

    def poly(pts, layer, closed, color):
        o.extend(["0", "POLYLINE", "8", layer, "62", str(color), "66", "1", "70", "1" if closed else "0"])
        for p in pts:
            x, z = mirror(p) if flip else p
            o.extend(["0", "VERTEX", "8", layer, "62", str(color), "10", "%.4f" % x, "20", "%.4f" % z])
        o.extend(["0", "SEQEND", "8", layer])
    for c in cut:
        poly(c[:-1], "CUT", True, 1)                    # red
    for l in ([] if cut_only else lines):
        poly(l, "ENGRAVE_LINES", False, 5)              # blue
    for f in ([] if cut_only else fills):               # black: outline + hatch = a solid fill by line engraving
        for c in f:
            poly(c[:-1], "ENGRAVE_FILL", True, 250)
        for seg in hatch_lines(f):
            poly(seg, "ENGRAVE_FILL", False, 250)
    o.extend(["0", "ENDSEC", "0", "EOF"])
    open(os.path.join(OUT, fn), "w").write("\n".join(o) + "\n")


def preview(fn, s=12):
    """Front view as it'll look: smoked glass, frosted engraving, a lit screen, the knob."""
    from PIL import Image, ImageChops, ImageDraw
    pad = 30
    im = Image.new("RGB", (W * s + 2 * pad, H * s + 2 * pad), (232, 232, 232))
    d = ImageDraw.Draw(im)
    P = lambda p: (pad + p[0] * s, pad + (H - p[1]) * s)                                   # noqa: E731
    d.rounded_rectangle([pad, pad, pad + W * s, pad + H * s], R * s, fill=(10, 10, 12))
    d.polygon([P(p) for p in cut[0]], fill=(17, 18, 21))
    eng = (150, 154, 162)
    for l in lines:
        d.line([P(p) for p in l], fill=eng, width=max(1, round(LINE * s)), joint="curve")
    for f in fills:
        m = Image.new("1", im.size, 0)
        for c in f:
            one = Image.new("1", im.size, 0)
            ImageDraw.Draw(one).polygon([P(p) for p in c], fill=1)
            m = ImageChops.logical_xor(m, one)
        im.paste(eng, (0, 0), m)
    scr = Image.open(os.path.join(ROOT, "tools", "out", "r01_home.png")).convert("L")
    scr = scr.resize((round(OLED[0] * s), round(OLED[1] * s)), Image.NEAREST).point(lambda v: 255 if v > 128 else 0)
    lit = Image.new("RGB", scr.size, (17, 18, 21))
    lit.paste((205, 222, 255), (0, 0), scr)
    c = ((sx0 + sx1) / 2 - OLED[0] / 2, (sz0 + sz1) / 2 + OLED[1] / 2)
    im.paste(lit, tuple(round(v) for v in P(c)))
    kxy = P(KNOB)
    for r, col in ((RING_R, (178, 181, 188)), (RING_R - 1.6, (60, 62, 66)), (7, (32, 32, 35))):
        d.ellipse([kxy[0] - r * s, kxy[1] - r * s, kxy[0] + r * s, kxy[1] + r * s], fill=col)
    im.save(os.path.join(OUT, fn))


def fit_pdf(fn):
    """1:1 on A4: the front view (not mirrored) + where the screen and knob must land + a scale check."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(os.path.join(OUT, fn), pagesize=A4)
    ox, oy = (A4[0] / mm - W) / 2, 150
    T = lambda p: ((ox + p[0]) * mm, (oy + p[1]) * mm)                                     # noqa: E731

    def path(pts, close=False):
        p = c.beginPath()
        p.moveTo(*T(pts[0]))
        for q in pts[1:]:
            p.lineTo(*T(q))
        if close:
            p.close()
        return p
    c.setLineWidth(0.25 * mm)
    for l in lines:
        c.drawPath(path(l), stroke=1, fill=0)
    for f in fills:
        p = c.beginPath()
        for ct in f:
            p.moveTo(*T(ct[0]))
            for q in ct[1:]:
                p.lineTo(*T(q))
            p.close()
        c.drawPath(p, stroke=0, fill=1, fillMode=0)                                       # 0 = even-odd
    c.setStrokeColorRGB(1, 0, 0)
    c.setLineWidth(0.2 * mm)
    for ct in cut:
        c.drawPath(path(ct), stroke=1, fill=0)
    c.setDash(2, 2)
    c.setStrokeColorRGB(0, 0.4, 1)
    olx, olz = (sx0 + sx1) / 2 - OLED[0] / 2, (sz0 + sz1) / 2 - OLED[1] / 2
    c.drawPath(path([(olx, olz), (olx + OLED[0], olz), (olx + OLED[0], olz + OLED[1]), (olx, olz + OLED[1])], True),
               stroke=1, fill=0)
    c.setDash()
    c.setStrokeColorRGB(0, 0, 0)
    c.setFillColorRGB(0, 0, 0)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(20 * mm, 280 * mm, "RIKA front glass - FIT TEST (print at 100% / actual size, no 'fit to page')")
    c.setFont("Helvetica", 9)
    for i, s in enumerate((
            "1. Check the scale bar below measures exactly 50 mm.",
            "2. Cut along the red outline and the red knob hole. Lay it in the front recess, knob shaft through the hole.",
            "3. Power Rika on: the lit screen must sit inside the blue dashed box, with the bezel frame around it.",
            "4. If it's off, measure how far (mm, which way) and send it back: the files get shifted, nothing reprinted.",
            "This sheet shows the design as seen from the FRONT. The shop file (rika_front_SHOP) is mirrored on purpose.")):
        c.drawString(20 * mm, (272 - i * 5) * mm, s)
    c.setLineWidth(0.3 * mm)
    c.line(20 * mm, 130 * mm, 70 * mm, 130 * mm)
    for x in (20, 70):
        c.line(x * mm, 128 * mm, x * mm, 132 * mm)
    c.drawString(20 * mm, 124 * mm, "50 mm")
    c.save()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    svg("rika_front_SHOP.svg", flip=True, title="RIKA front glass - MIRRORED for back-face engraving")
    svg("rika_front_view.svg", flip=False, title="RIKA front glass - as seen from the front (reference only)")
    svg("rika_front_MASK.svg", flip=True, engrave=False, mask=True, title="Back-paint mask, MIRRORED")
    dxf("rika_front_SHOP.dxf", flip=True)
    dxf("rika_front_CUT_ONLY.dxf", flip=False, cut_only=True)     # plain glass: outline + knob hole, nothing else
    preview("rika_front_preview.png")
    fit_pdf("rika_front_fit_test.pdf")
    print("%d lines, %d filled shapes -> %s" % (len(lines), len(fills), OUT))
