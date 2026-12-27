# Drawing primitives for Rika's UI, on any framebuf-like object (pixel / fill_rect / rect / hline / vline / line).
# Pure Python + generated assets, so it also runs on the PC (tools/ui_preview.py) for checking screens.
from ui_assets import FONT, ICONS, DIGITS

LINE_H = 9          # 6 px caps + 2 descender + 1 gap


def _glyph(ch):
    return FONT.get(ch) or FONT["?"]


def text_w(s, bold=False):
    if not s:
        return 0
    return sum(_glyph(ch)[0] + 1 + (1 if bold else 0) for ch in s) - 1


def text(fb, x, y, s, c=1, bold=False):
    """y = top of the capitals."""
    for ch in s:
        w, rows = _glyph(ch)
        for ry, row in enumerate(rows):
            if row:
                for rx in range(w):
                    if row >> (w - 1 - rx) & 1:
                        fb.pixel(x + rx, y + ry, c)
                        # bold thickens to the right but never fills a 1 px gap inside a letter (m, w)
                        if bold and not (rx + 2 < w and row >> (w - 3 - rx) & 1):
                            fb.pixel(x + rx + 1, y + ry, c)
        x += w + 1 + (1 if bold else 0)
    return x


def bitmap(fb, x, y, w, rows, c=1):
    for ry, row in enumerate(rows):
        if row:
            for rx in range(w):
                if row >> (w - 1 - rx) & 1:
                    fb.pixel(x + rx, y + ry, c)


def icon(fb, name, x, y, c=1):
    w, h, rows = ICONS[name]
    bitmap(fb, x, y, w, rows, c)
    return w


def big_digits(fb, s, x, y, gap=2):
    for ch in s:
        bitmap(fb, x, y, 10, DIGITS[int(ch)])
        x += 10 + gap


def rbox(fb, x, y, w, h, fill=False, c=1):
    """Rectangle with 2 px rounded corners."""
    if fill:
        fb.fill_rect(x, y, w, h, c)
    else:
        fb.rect(x, y, w, h, c)
    bg = 0 if c else 1
    for cx, cy, dx, dy in ((x, y, 1, 1), (x + w - 1, y, -1, 1), (x, y + h - 1, 1, -1), (x + w - 1, y + h - 1, -1, -1)):
        fb.pixel(cx, cy, bg)
        fb.pixel(cx + dx, cy, bg)
        fb.pixel(cx, cy + dy, bg)
        fb.pixel(cx + dx, cy + dy, c)


def tri_down(fb, x, y, w, c=1):     # filled triangle pointing down, top edge at y
    for i in range((w + 1) // 2):
        fb.hline(x + i, y + i, w - 2 * i, c)


def tri_up(fb, x, y, w, c=1):       # pointing up, bottom edge at y
    for i in range((w + 1) // 2):
        fb.hline(x + i, y - i, w - 2 * i, c)


def tri_right(fb, x, y, c=1):       # small "play" arrow pointing right, 3 wide x 6 tall, top-left at (x, y)
    for i, w in enumerate((1, 2, 3, 3, 2, 1)):
        fb.hline(x, y + i, w, c)


def dotted(fb, x, y, n, step, c=1):
    for i in range(n):
        fb.pixel(x + i * step, y, c)


def fit(s, width, bold=False):
    """Cut s with ".." so it fits `width` px (same rule as the mockups' fit())."""
    if text_w(s, bold) <= width:
        return s
    while s and text_w(s + "..", bold) > width:
        s = s[:-1]
    return s.rstrip() + ".."


def wrap(s, width):
    """Split into lines that fit `width` px (words longer than a line are split)."""
    out, cur = [], ""
    for word in s.split():
        while text_w(word) > width:                 # break an over-long word
            cut = len(word)
            while cut > 1 and text_w(word[:cut]) > width:
                cut -= 1
            if cur:
                out.append(cur)
                cur = ""
            out.append(word[:cut])
            word = word[cut:]
        t = cur + " " + word if cur else word
        if text_w(t) <= width:
            cur = t
        else:
            out.append(cur)
            cur = word
    if cur:
        out.append(cur)
    return out


if __name__ == "__main__":   # python firmware/gfx.py (from the repo root: python -c ...)
    assert text_w("A") == 4 and text_w("AA") == 9 and text_w("A", bold=True) == 5
    assert wrap("It works! Told you.", 55) == ["It works!", "Told you."]
    assert all(text_w(l) <= 30 for l in wrap("supercalifragilistic word", 30))
    assert fit("The Weeknd", 60) == "The Weeknd" and text_w(fit("Blinding Lights", 40, True), True) <= 40
    assert fit("Blinding Lights", 40, True).endswith("..")
    print("gfx ok")
