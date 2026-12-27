"""Stand-in for MicroPython's `framebuf` (just what Rika's UI uses) + a tiny PNG writer. PC tools only."""
import struct
import sys
import types
import zlib

MONO_HLSB = 1


class FrameBuffer:
    def __init__(self, buf, w, h, fmt=None):
        self.w, self.h = w, h
        self.px = [[0] * w for _ in range(h)]
        if buf is not None and fmt == MONO_HLSB:
            stride = (w + 7) // 8
            for y in range(h):
                for x in range(w):
                    self.px[y][x] = (buf[y * stride + x // 8] >> (7 - x % 8)) & 1

    def pixel(self, x, y, c=None):
        if 0 <= x < self.w and 0 <= y < self.h:
            if c is None:
                return self.px[y][x]
            self.px[y][x] = c
        return 0

    def fill(self, c):
        for row in self.px:
            row[:] = [c] * self.w

    def fill_rect(self, x, y, w, h, c):
        for yy in range(max(0, y), min(self.h, y + h)):
            row = self.px[yy]
            for xx in range(max(0, x), min(self.w, x + w)):
                row[xx] = c

    def rect(self, x, y, w, h, c):
        self.hline(x, y, w, c)
        self.hline(x, y + h - 1, w, c)
        self.vline(x, y, h, c)
        self.vline(x + w - 1, y, h, c)

    def hline(self, x, y, w, c):
        self.fill_rect(x, y, w, 1, c)

    def vline(self, x, y, h, c):
        self.fill_rect(x, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.pixel(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def blit(self, src, x, y, key=-1):
        for yy in range(src.h):
            for xx in range(src.w):
                v = src.px[yy][xx]
                if v != key:
                    self.pixel(x + xx, y + yy, v)

    def scroll(self, dx, dy):
        old = [row[:] for row in self.px]
        for y in range(self.h):
            for x in range(self.w):
                sx, sy = x - dx, y - dy
                if 0 <= sx < self.w and 0 <= sy < self.h:
                    self.px[y][x] = old[sy][sx]


def install():
    sys.modules["framebuf"] = types.SimpleNamespace(FrameBuffer=FrameBuffer, MONO_HLSB=MONO_HLSB)


def png(path, px, scale=4):
    h, w = len(px), len(px[0])
    raw = b"".join(bytes([0]) + bytes(v for x in range(w) for v in [255 if px[y][x] else 12] * scale)
                   for y in range(h) for _ in range(scale))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(bytes([0x89]) + b"PNG\r\n" + bytes([0x1A]) + b"\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB", w * scale, h * scale, 8, 0, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
