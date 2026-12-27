"""Curse Form frames, traced from the user's reference sheet (art/curse_ref/reference_sheet.png): the exact art,
not a redraw. Each expression tile on the sheet is a 128x64 OLED screen drawn at ~1.6x; scaling it back to 128x64
and thresholding recovers the original 1-bit pixels. A 64x64 window around her head becomes the portrait frame
(the firmware shows its x 8..59, y 0..57 in the portrait slot).

The sheet's animation strips are too small to trace, so the animations are generated from the traced frames:
  idle_0..3      breathing: her tendrils sway (the firmware adds its usual 1 px bob)
  glitch_0..1    expression-change transition: slices of the frame shoved sideways, scan lines
  emerge_0..5    boot / waking: she materializes out of darkness (Bayer-dithered reveal + glitch)
  dissolve_0..5  falling asleep: she breaks up and drifts away into darkness
  roar_0..5      (round 2) wind-up, the jaw drops, the screen shakes, she settles enraged
  prowl_0..5     (round 2) a slow lurk from side to side, tendrils swaying (a loop)
  lunge_0..5     (round 2) she pulls back, then strikes at the glass (a zoom) and recoils

Writes art/curse_ref/<name>.png (128x64 traces), art/review/curse_exact_board.png (every frame, as the OLED crops
them) and firmware/curse64.bin + .txt (MONO_HLSB, 512 bytes a frame; "name ms" per line, like rika64).
Run (repo root): python tools/trace_curse.py
"""
import math
import os
import random

from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
REF = os.path.join(ROOT, "art", "curse_ref")
# tile borders on the reference sheet (bright frame lines, found by scanning the sheet)
XS = [(418, 627), (643, 853), (871, 1077), (1095, 1306), (1323, 1533), (1550, 1761)]
ROWS = [(103, 209), (256, 359)]
NAMES = ["neutral", "focused", "alert", "roar", "aggressive", "enraged",
         "intrigued", "amused", "observing", "prowling", "glitch", "dormant"]
# where her crest sits in each traced tile (found by white density; roar set by hand from its ASCII trace: the open jaw fooled it)
CREST = {"neutral": (91, 25), "focused": (87, 23), "alert": (84, 25), "roar": (78, 24), "aggressive": (87, 22),
         "enraged": (80, 20), "intrigued": (78, 21), "amused": (85, 23), "observing": (91, 24),
         "prowling": (101, 40), "glitch": (84, 21), "dormant": (91, 44)}
FX, FY = 34, 24          # where the crest centre lands in the 64x64 frame
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def trace(i):
    sheet = Image.open(os.path.join(REF, "reference_sheet.png"))
    black = Image.new("RGBA", sheet.size, (0, 0, 0, 255))
    flat = Image.alpha_composite(black, sheet).convert("L")
    (x0, x1), (y0, y1) = XS[i % 6], ROWS[i // 6]
    tile = flat.crop((x0 + 3, y0 + 3, x1 - 2, y1 - 2)).resize((128, 64), Image.LANCZOS)
    bw = tile.point(lambda v: 255 if v >= 140 else 0)
    px = bw.load()
    for x in range(128):                      # leftovers of the tile frame along the edges
        px[x, 0] = px[x, 63] = 0
    for y in range(64):
        px[0, y] = px[1, y] = px[126, y] = px[127, y] = 0
    return bw


def portrait(tile, name):
    cx, cy = CREST[name]
    x0 = max(0, min(64, cx - FX))
    dy = max(0, cy - FY)                      # head low in the tile (prowling, dormant): lift it into view
    out = Image.new("L", (64, 64), 0)
    out.paste(tile.crop((x0, dy, x0 + 64, min(64, dy + 64))), (0, 0))
    return out


def grid(img):
    px = img.load()
    return [[1 if px[x, y] else 0 for x in range(64)] for y in range(64)]


def image(g):
    img = Image.new("L", (64, 64), 0)
    px = img.load()
    for y in range(64):
        for x in range(64):
            if g[y][x]:
                px[x, y] = 255
    return img


def sway(g, phase):
    """Tendrils sway: rows left of her head slide sideways along a wave; the head stays put."""
    out = [row[:] for row in g]
    for y in range(64):
        dx = round(1.3 * math.sin(y / 6.0 + phase))
        row = g[y]
        for x in range(0, 24):
            sx = x - dx
            out[y][x] = row[sx] if 0 <= sx < 64 else 0
    return out


def glitch(g, seed, strength):
    """Slices shoved sideways + a few scan lines (the reference's glitch look)."""
    r = random.Random(seed)
    out = [row[:] for row in g]
    y = 0
    while y < 64:
        h = r.randint(2, 7)
        dx = r.choice((-1, 1)) * r.randint(1, strength) if r.random() < 0.6 else 0
        for yy in range(y, min(64, y + h)):
            out[yy] = [g[yy][x - dx] if 0 <= x - dx < 64 else 0 for x in range(64)]
        y += h
    for _ in range(strength // 2):
        yy, x0 = r.randrange(64), r.randrange(0, 40)
        for x in range(x0, min(64, x0 + r.randint(6, 22))):
            out[yy][x] = 1
    return out


def dither(g, level):
    """Keep a pixel where the 4x4 Bayer threshold is below `level` (0..16): a dithered fade."""
    return [[g[y][x] if BAYER[y % 4][x % 4] < level else 0 for x in range(64)] for y in range(64)]


def shift(g, dx, dy):
    """Move the whole frame; what slides in from the edge is darkness."""
    out = [[0] * 64 for _ in range(64)]
    for y in range(64):
        sy = y - dy
        if 0 <= sy < 64:
            row = g[sy]
            for x in range(64):
                sx = x - dx
                if 0 <= sx < 64:
                    out[y][x] = row[sx]
    return out


def zoom(g, f):
    """Nearest-neighbour zoom about her crest (FX, FY): she lunges at the glass."""
    out = [[0] * 64 for _ in range(64)]
    for y in range(64):
        for x in range(64):
            sx, sy = round(FX + (x - FX) / f), round(FY + (y - FY) / f)
            if 0 <= sx < 64 and 0 <= sy < 64:
                out[y][x] = g[sy][sx]
    return out


def lift(g, n):
    return g[n:] + [[0] * 64 for _ in range(n)]


def pack(g):
    out = bytearray(512)
    for y in range(64):
        for x in range(64):
            if g[y][x]:
                out[y * 8 + (x >> 3)] |= 0x80 >> (x & 7)
    return bytes(out)


def main():
    frames = []                               # (name, ms, grid)
    tiles = {}
    for i, n in enumerate(NAMES):
        tiles[n] = trace(i)
        tiles[n].convert("1").save(os.path.join(REF, n + ".png"))
        frames.append((n, 0, grid(portrait(tiles[n], n))))
    base = frames[0][2]
    for k in range(4):
        frames.append(("idle_%d" % k, 350, sway(base, k * math.pi / 2)))
    frames.append(("glitch_0", 60, glitch(base, 11, 6)))
    frames.append(("glitch_1", 80, glitch(base, 23, 9)))
    for k in range(6):                        # out of darkness: dither in, glitch calming down
        frames.append(("emerge_%d" % k, 110, glitch(dither(base, round(16 * (k + 1) / 6)), 40 + k, max(1, 8 - k * 2))))
    for k in range(6):                        # into darkness: dither out while drifting up
        frames.append(("dissolve_%d" % k, 130, lift(dither(base, round(16 * (5 - k) / 6)), k)))

    # round 2: built from the traced expressions (the sheet's own keyframe strips are too small to trace)
    face = {n: g for n, _, g in frames[:len(NAMES)]}
    roar = [("roar_0", 140, shift(face["aggressive"], 0, 1)),            # wind-up: she sinks a little
            ("roar_1", 90, shift(face["roar"], -1, -1)),                   # the jaw drops: shake
            ("roar_2", 90, shift(face["roar"], 1, 0)),
            ("roar_3", 90, shift(face["roar"], -1, 1)),
            ("roar_4", 500, face["roar"]),                                 # hold the roar
            ("roar_5", 300, face["enraged"])]
    prowl = [("prowl_%d" % k, 260, shift(sway(face["prowling"], k * math.pi / 3), round(2 * math.sin(k * math.pi / 3)), 0))
             for k in range(6)]                                            # a slow lurk, left and right
    lunge = [("lunge_0", 160, shift(face["aggressive"], -3, 1)),          # pull back
             ("lunge_1", 120, shift(face["aggressive"], -2, 0)),
             ("lunge_2", 70, zoom(face["roar"], 1.15)),                    # strike at the glass
             ("lunge_3", 110, glitch(zoom(face["roar"], 1.3), 77, 4)),
             ("lunge_4", 140, zoom(face["enraged"], 1.12)),               # recoil
             ("lunge_5", 260, face["enraged"])]
    frames += roar + prowl + lunge

    with open(os.path.join(ROOT, "firmware", "curse64.bin"), "wb") as f:
        for _, _, g in frames:
            f.write(pack(g))
    with open(os.path.join(ROOT, "firmware", "curse64.txt"), "w", newline="\n") as f:
        f.write("".join("%s %d\n" % (n, ms) for n, ms, _ in frames))

    # the same frames as pxl sprites (c_<name>), so art/ui.px.js mockups show the exact Curse Form
    with open(os.path.join(ROOT, "art", "curse_frames.px.js"), "w", newline="\n") as f:
        f.write("// GENERATED by tools/trace_curse.py from art/curse_ref/reference_sheet.png: do not edit by hand.\n")
        f.write("// Curse Form frames as 64x64 sprites (w = lit). Included by art/ui.px.js for the mockups.\n")
        f.write('pal({ w: "#ffffff", k: "#000000" })\n')
        for n, _, g in frames:
            rows = "\n".join("".join("w" if v else "k" for v in row) for row in g)
            f.write('sprite("c_%s", `\n%s`)\n' % (n, rows))

    # review board: every frame as the OLED shows it (x 8..59, y 0..57), 8 per row, labelled by position
    cols = 8
    rows = (len(frames) + cols - 1) // cols
    board = Image.new("L", (cols * 56, rows * 62), 70)
    for i, (n, _, g) in enumerate(frames):
        board.paste(image(g).crop((8, 0, 60, 58)), ((i % cols) * 56 + 2, (i // cols) * 62 + 2))
    os.makedirs(os.path.join(ROOT, "art", "review"), exist_ok=True)
    board.resize((board.width * 3, board.height * 3), Image.NEAREST).save(
        os.path.join(ROOT, "art", "review", "curse_exact_board.png"))
    print("%d frames -> firmware/curse64.bin (%d bytes)" % (len(frames), 512 * len(frames)))
    print("order:", " ".join(n for n, _, _ in frames))


if __name__ == "__main__":
    main()
