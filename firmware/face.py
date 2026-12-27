# Rika's portrait animator: which frame to show right now, given the expression mood.py picked and her form
# (forms.py). Girl Form blinks now and then; Curse Form breathes continuously. Every expression change goes through
# the form's transition (a blink / a glitch), and play() runs a set sequence (emerge, dissolve, the Studio).
#   - 1 px bob (slower while sleepy)
# screens.py places the frame in the portrait column; main.py handles dimming / screen off.
import random

BOB_MS, SLEEPY_BOB_MS = 1200, 2500


def load_frames(path="rika64", names=None):
    """{name: 64x64 FrameBuffer} from <path>.bin/.txt; names = only these (e.g. the Form chooser's faces).
    Reads frame by frame (512 bytes each): the Pico's heap is fragmented after start-up, so one 15 KB block for
    the whole file can fail (MemoryError) even when far more is free."""
    import framebuf                  # here, so the animator logic below also runs (and tests) on a PC
    frames = {}
    with open(path + ".bin", "rb") as f:
        for i, line in enumerate(open(path + ".txt").read().split("\n")):
            if line:
                n = line.split()[0]
                if names is None or n in names:
                    buf = bytearray(512)
                    f.seek(i * 512)
                    f.readinto(buf)
                    frames[n] = framebuf.FrameBuffer(buf, 64, 64, framebuf.MONO_HLSB)
    return frames


class Portrait:
    def __init__(self, form):
        self.form = form
        self.target = None
        self.seq = []                # queued (frame, end_ms): a blink, a transition, a loop cycle or a played sequence
        self.forced = False          # the queue is a play() sequence: don't interrupt it
        self.next_blink = 0

    def _queue(self, frames, now):
        t = now
        self.seq = []
        for name, ms in frames:
            t += ms
            self.seq.append((name, t))

    def play(self, frames, now):
        """Show this sequence through, then go back to the expression (boot emerge, Studio animations)."""
        self._queue(frames, now)
        self.forced = True

    def busy(self):
        return self.forced and bool(self.seq)

    def frame(self, expr, now):
        """-> (frame name, bob 0/1)."""
        while self.seq and now >= self.seq[0][1]:
            self.seq.pop(0)
        if not self.seq:
            self.forced = False
        face = self.form["faces"].get(expr, expr)
        if not self.forced:
            if face != self.target:
                self.target = face
                self._queue(self.form["change"], now)
                self.next_blink = now + random.randint(2000, 6000)
            elif not self.seq and (face in self.form["loop"] or self.form.get("glance")):
                loop = self.form["loop"].get(face)
                if loop is None:
                    from forms import glances
                    loop = glances(face)
                self._queue(loop, now)                           # breathing / glancing: keep cycling
            elif not self.seq and face in self.form["blinks"] and now >= self.next_blink:
                b = self.form["blinks"][face]
                self._queue(b + (b if random.randint(0, 6) == 0 else ()), now)
                self.next_blink = now + random.randint(2000, 6000)
        bob = (now // (SLEEPY_BOB_MS if expr == "sleepy" else BOB_MS)) & 1
        return (self.seq[0][0] if self.seq else self.target), bob


if __name__ == "__main__":   # python firmware/face.py (no framebuf needed for the logic)
    from forms import GIRL, CURSE
    p = Portrait(CURSE)
    assert p.frame("neutral", 0)[0] == "glitch_0"                     # first face: through the glitch
    assert p.frame("neutral", 200)[0] == "idle_0"                     # then she breathes...
    assert p.frame("neutral", 200 + 350)[0] == "idle_1"
    assert p.frame("neutral", 200 + 4 * 350 + 1)[0] == "idle_0"      # ...continuously
    assert p.frame("happy", 3000)[0] == "glitch_0" and p.frame("happy", 3200)[0] == "amused"   # mood -> her face
    p.play(CURSE["emerge"], 4000)
    assert p.frame("angry", 4001)[0] == "emerge_0" and p.busy()      # a played sequence isn't interrupted
    assert p.frame("angry", 4000 + 6 * 110 + 1)[0] == "glitch_0"     # afterwards: on to the new face
    g = Portrait(GIRL)
    assert g.frame("neutral", 0)[0] == "idle_1" and g.frame("neutral", 200)[0] == "neutral"   # Girl Form unchanged
    from forms import EYES
    e = Portrait(EYES)
    assert e.frame("happy", 0)[0] == "closed" and e.frame("happy", 100)[0] == "happy"      # a blink, then the face
    assert e.frame("happy", 100 + 2200 + 90 + 1600 + 1)[0] == "happy@l"                    # it glances around
    print("face ok")
