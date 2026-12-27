# Rika's little effects (sparkles, sweat drop, shock lines, drifting z's, music notes), drawn over her portrait.
# Authored with pixelfx in art/fx/, exported to 1-bit frames by tools/export_fx.mjs -> fx.bin + fx.txt.
# Two slots: a one-shot (a reaction, plays once and wins while it lasts) and a loop (a mood: z's, notes).
import framebuf


class Fx:
    def __init__(self, path="fx"):
        self.lib = {}           # name -> (frame count, x, y, frame_ms, w, h, file offset, frame bytes)
        self.shot = self.loop = None
        try:
            lines = open(path + ".txt").read().split("\n")
            self.f = open(path + ".bin", "rb")      # frames are read when drawn: ~22 KB of RAM left free
        except OSError:
            return              # no effects on the board: Rika still works, just without them
        big = 0
        for line in lines:
            if not line.strip():
                continue
            name, w, h, x, y, n, ms, _, off = line.split()
            w, h = int(w), int(h)
            size = ((w + 7) // 8) * h
            big = max(big, size)
            self.lib[name] = (int(n), int(x), int(y), int(ms), w, h, int(off), size)
        self.buf = bytearray(big)

    def play(self, name, now):
        if name in self.lib:
            self.shot = (name, now)

    def keep(self, name, now):
        """Run this loop (None = no loop). Calling it again with the same name keeps it going."""
        if name is None or name not in self.lib:
            self.loop = None
        elif not self.loop or self.loop[0] != name:
            self.loop = (name, now)

    def current(self, now):
        """(name, frame index) to draw now, or None. Part of main.py's redraw key."""
        if self.shot:
            name, t0 = self.shot
            n, _, _, ms = self.lib[name][:4]
            i = (now - t0) // ms
            if i < n:
                return (name, i)
            self.shot = None
        if self.loop:
            name, t0 = self.loop
            n, _, _, ms = self.lib[name][:4]
            return (name, (now - t0) // ms % n)
        return None

    def draw(self, fb, cur):
        if cur:
            _, x, y, _, w, h, off, size = self.lib[cur[0]]
            self.f.seek(off + cur[1] * size)
            self.f.readinto(memoryview(self.buf)[:size])
            fb.blit(framebuf.FrameBuffer(self.buf, w, h, framebuf.MONO_HLSB), x, y, 0)   # key 0: lit pixels only


if __name__ == "__main__":   # python firmware/fx.py (needs fx.bin / fx.txt in the current folder)
    f = Fx()
    assert {"sparkle", "sweat", "shock", "zzz", "notes"} <= set(f.lib), sorted(f.lib)
    f.keep("zzz", 0)
    assert f.current(0) == ("zzz", 0) and f.current(10_000)[0] == "zzz"          # a loop never ends
    f.play("sparkle", 1000)
    assert f.current(1000) == ("sparkle", 0)                                      # a one-shot wins...
    assert f.current(1000 + 20 * 83)[0] == "zzz" and f.shot is None              # ...then the loop is back
    f.keep(None, 0)
    assert f.current(5000) is None
    assert Fx("missing").current(0) is None                                       # no files: no effects
    print("fx ok")
