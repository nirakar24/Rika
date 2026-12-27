# Screen transitions on the SH1106's MONO_VLSB buffer: 8 rows ("pages") of 128 bytes, one byte = 8 pixels
# stacked vertically. A horizontal slide is then just a few slice copies per row: fast even on the Pico.
# Pure (bytearrays in, bytearray out), so it's tested on the PC too: python firmware/anim.py

SLIDE = (84, 40, 12)        # px the new screen still has to travel in each in-between frame: fast in, slow out
COLUMN = 54                 # portrait pages slide only the content column (Rika stays put)


def copy(dst, src, x0=0, x1=128, p0=0, p1=8):
    """Copy a rectangle (x0..x1, rows p0..p1) from src to dst."""
    for p in range(p0, p1):
        b = p * 128
        dst[b + x0:b + x1] = src[b + x0:b + x1]


def slide(dst, old, new, o, d, x0=0, x1=128, p0=0, p1=8):
    """One in-between frame: new slides in from the right (d > 0) or the left (d < 0) and is still o px away;
    old is pushed out the other side."""
    w = x1 - x0
    o = max(0, min(w, o))
    for p in range(p0, p1):
        b = p * 128
        if d > 0:
            dst[b + x0:b + x0 + o] = old[b + x1 - o:b + x1]
            dst[b + x0 + o:b + x1] = new[b + x0:b + x1 - o]
        else:
            dst[b + x0:b + x1 - o] = new[b + x0 + o:b + x1]
            dst[b + x1 - o:b + x1] = old[b + x0:b + x0 + o]


def toward(cur, want):
    """Next contrast step for a smooth fade (a few frames from any level to any level)."""
    if cur == want:
        return cur
    step = max(8, abs(want - cur) // 3)
    return min(want, cur + step) if want > cur else max(want, cur - step)


if __name__ == "__main__":
    old, new = bytearray(1024), bytearray(1024)        # (MicroPython has no bytearray * int)
    for i in range(1024):
        old[i], new[i] = i % 256, 255 - (i % 256)
    dst = bytearray(1024)
    slide(dst, old, new, 0, 1)
    assert dst == new                                         # arrived
    slide(dst, old, new, 128, -1)
    assert dst == old                                         # not started
    slide(dst, old, new, 30, 1)
    assert dst[0:30] == old[98:128] and dst[30:128] == new[0:98]       # old leaving left, new coming from right
    slide(dst, old, new, 30, -1)
    assert dst[0:98] == new[30:128] and dst[98:128] == old[0:30]
    dst = bytearray(1024)
    slide(dst, old, new, 10, 1, x0=COLUMN, p0=2)
    assert dst[:256] == bytearray(256) and dst[256:256 + COLUMN] == bytearray(COLUMN)   # outside: untouched
    assert dst[256 + COLUMN:256 + COLUMN + 10] == old[256 + 118:256 + 128]
    copy(dst, new, 0, COLUMN)
    assert dst[0:COLUMN] == new[0:COLUMN]
    f, steps = 0x04, 0
    while f != 0x60:
        f, steps = toward(f, 0x60), steps + 1
    assert 3 <= steps <= 8 and toward(0xFF, 0x04) < 0xFF and toward(9, 9) == 9
    print("anim ok")
