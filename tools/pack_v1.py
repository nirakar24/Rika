"""Pack the v1 sprites for the Pico, unchanged, plus a per-expression draw offset.

Each v1 sprite was cropped separately, so the head sits 1-3 px off between expressions. We don't touch the
art: we measure the shift that lines each sprite's hair up with neutral's, and the firmware draws it there.

Output: firmware/rika48.bin (12 x 288 bytes, MONO_HLSB) and firmware/rika48.txt ("name dx dy" per line)
Run:    python -I tools/pack_v1.py
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "rika_production_sprites_v1"))
import rika_sprites  # noqa: E402

S, MAX_SHIFT = 48, 3
FACE = (13, 19, 37, 45)  # ignored when aligning: that's the part that's supposed to change


def grid(b):
    return [[(b[y * 6 + x // 8] >> (7 - x % 8)) & 1 for x in range(S)] for y in range(S)]


def at(g, x, y):
    return g[y][x] if 0 <= x < S and 0 <= y < S else 0


def best_shift(g, ref):
    def cost(dx, dy):
        return sum(at(g, x - dx, y - dy) != ref[y][x] for y in range(S) for x in range(S)
                   if not (FACE[0] <= x < FACE[2] and FACE[1] <= y < FACE[3]))
    return min((cost(dx, dy), dx, dy) for dx in range(-MAX_SHIFT, MAX_SHIFT + 1)
               for dy in range(-MAX_SHIFT, MAX_SHIFT + 1))[1:]


names = list(rika_sprites.RIKA_SPRITES)
ref = grid(rika_sprites.RIKA_SPRITES["neutral"])
lines = []
for n in names:
    dx, dy = best_shift(grid(rika_sprites.RIKA_SPRITES[n]), ref)
    lines.append("%s %d %d" % (n, dx, dy))
    print(lines[-1])
open(os.path.join(ROOT, "firmware", "rika48.bin"), "wb").write(b"".join(rika_sprites.RIKA_SPRITES[n] for n in names))
open(os.path.join(ROOT, "firmware", "rika48.txt"), "w").write("\n".join(lines) + "\n")

# self-check: neutral must not move, and offsets stay small
assert lines[names.index("neutral")] == "neutral 0 0"
