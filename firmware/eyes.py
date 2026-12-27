# Eyes Form: two big rounded eyes, drawn from numbers (no frame file). draw() fits them into any box: the whole
# display on Home, the portrait slot elsewhere, a 14 px game sprite. Frame names are "<shape>" or "<shape>@<look>",
# so face.Portrait animates them exactly like Girl / Curse frames (forms.EYES lists the loops: blinks, glances).
# Drawn row by row with hline only (works on the device and on fbshim).

# shape: (width, height, lid_inner, lid_outer, happy, dy), right eye = (same...) or None for a mirror.
#   width/height  x the base eye size        lid_*  how far the top lid comes down (0..1 of the eye), at the
#   happy  how deep the bottom is cut by an arc (^ ^)                        inner corner (nose side) / outer
#   dy     shift down (x eye height)
_N = (1.0, 1.0, 0, 0, 0, 0)
SHAPES = {
    "neutral": (_N, None),
    "happy": ((1.0, 1.0, 0, 0, 0.75, 0), None),
    "sad": ((0.95, 0.85, 0, 0.5, 0, 0.1), None),
    "angry": ((1.0, 0.95, 0.55, 0, 0, 0.03), None),
    "surprised": ((0.85, 1.2, 0, 0, 0, -0.05), None),
    "sleepy": ((1.05, 1.0, 0.6, 0.6, 0, 0.12), None),
    "bored": ((1.0, 1.0, 0.45, 0.45, 0, 0.08), None),
    "smug": ((1.0, 1.0, 0.35, 0.35, 0.4, 0), (1.0, 1.0, 0.15, 0.15, 0.4, 0)),
    "wink": (_N, (1.0, 1.0, 0, 0, 1.3, 0)),
    "cool": ((1.0, 1.0, 0.3, 0.3, 0, 0), None),
    "thinking": (_N, (1.0, 1.0, 0.35, 0.1, 0, 0)),
    "focused": ((0.9, 1.0, 0.3, 0.2, 0, 0), None),
    "relaxed": ((1.0, 1.0, 0.15, 0.15, 0.5, 0), None),
    "half": ((1.0, 1.0, 0.5, 0.5, 0, 0.05), None),
    "closed": ((1.05, 0.1, 0, 0, 0, 0.1), None),
}
LOOKS = {"l": (-1, 0), "r": (1, 0), "u": (0, -1), "d": (0, 1), "ul": (-1, -1), "ur": (1, -1)}


def valid(name):
    shape, _, look = name.partition("@")
    return shape in SHAPES and (not look or look in LOOKS)


class Names:
    """Stands in for a frame dict: Eyes frames are their own names (screens.py draws them)."""
    def get(self, name, default=None):
        return name if name and valid(name) else default


def _isqrt(n):
    return int(n ** 0.5) if n > 0 else 0


def _eye(fb, x0, y0, w, h, r, lid_l, lid_r, happy):
    """One eye, top-left (x0, y0): rounded rectangle, a lid line from lid_l (left edge) to lid_r (right edge) in
    rows, and a bottom arc cut out (happy, x h)."""
    if h <= 3:                                  # closed: a flat line
        fb.fill_rect(x0, y0 + h // 2, w, 2, 1)
        return
    ecx, ecy = 2 * x0 + w, 2 * (y0 + h) + h        # the arc's centre, half an eye below (doubled: half pixels)
    ea, eb = w * 0.9 * 2, (0.5 + 0.7 * happy) * h * 2      # its top reaches 70 % x happy up the eye
    for row in range(h):
        if row < r:
            d = r - row - 0.5
        elif row >= h - r:
            d = row - (h - r) + 0.5
        else:
            d = 0
        inset = r - _isqrt(r * r - d * d) if d else 0
        a, b = x0 + inset, x0 + w - inset       # the span [a, b)
        if lid_l != lid_r:                      # a slanted lid: cut where the row is above the line
            xc = x0 + (row + 0.5 - lid_l) * w / (lid_r - lid_l)
            if lid_r > lid_l:
                b = min(b, int(xc))
            else:
                a = max(a, int(xc + 0.999))
        elif row < lid_l:
            continue
        if b <= a:
            continue
        fb.hline(a, y0 + row, b - a, 1)
        if happy:
            dy = (2 * (y0 + row) + 1 - ecy) / eb if eb else 2
            if -1 < dy < 1:
                ex = ea * (1 - dy * dy) ** 0.5
                ca, cb = max(a, int((ecx - ex) / 2 + 0.5)), min(b, int((ecx + ex) / 2 + 0.5))
                if cb > ca:
                    fb.hline(ca, y0 + row, cb - ca, 0)


def draw(fb, name, bx, by, bw, bh, bob=0):
    """Both eyes, fitted into the box (bx, by, bw, bh)."""
    shape, _, look = name.partition("@")
    left, right = SHAPES.get(shape, SHAPES["neutral"])
    lx, ly = LOOKS.get(look, (0, 0))
    ew = bw * 0.34
    eh = min(bh * 0.75, ew * 1.1)
    off = bw * 0.24
    room = bw / 2 - off - ew * 1.05 / 2 - 1                 # a glance stays 1 px inside the box
    cx, cy = bx + bw / 2 + max(-room, min(room, lx * ew * 0.4)), by + bh / 2 + ly * eh * 0.15 + bob
    for side in (-1, 1):
        p = left if side < 0 or right is None else right
        w, h, lin, lout, happy, dy = p
        w, h = max(2, int(ew * w + 0.5)), max(2, int(eh * h + 0.5))
        r = max(1, min(w, h) * 3 // 10)
        x0 = int(cx + side * off - w / 2 + 0.5)
        y0 = int(cy - h / 2 + eh * dy + 0.5)
        inner, outer = lin * h, lout * h        # lid rows at the nose side / the outer side
        lid_l, lid_r = (outer, inner) if side < 0 else (inner, outer)
        _eye(fb, x0, y0, w, h, r, lid_l, lid_r, happy)


if __name__ == "__main__":   # python firmware/eyes.py: draws every shape into tools/out/eyes_*.png
    import os
    import sys
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.join(root, "tools"))
    from fbshim import FrameBuffer, MONO_HLSB, png
    out = os.path.join(root, "tools", "out")
    for n in list(SHAPES) + ["neutral@l", "neutral@ur"]:
        assert valid(n) and Names().get(n) == n
        fb = FrameBuffer(bytearray(1024), 128, 64, MONO_HLSB)
        draw(fb, n, 0, 0, 128, 64)
        lit = sum(map(sum, fb.px))
        assert lit > 60, (n, lit)               # something visible in every shape
        assert not any(row[0] or row[127] for row in fb.px), n      # and never touching the edges
        png(os.path.join(out, "eyes_%s.png" % n.replace("@", "_")), fb.px)
        draw(FrameBuffer(bytearray(1024), 128, 64, MONO_HLSB), n, 1, 2, 52, 58)    # the portrait slot
    assert not valid("nope") and not valid("neutral@x") and Names().get("nope") is None
    print("eyes ok")
