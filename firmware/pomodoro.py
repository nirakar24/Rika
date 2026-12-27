# Pomodoro timer. Pure logic (no hardware); times are main.py's monotonic ms.
#   press:  idle/ready -> focus | running -> paused | paused -> running
#   cancel: anything active -> idle
#   tick:   focus ends -> break (every 4th break is the long one) ; break ends -> "ready" (waits for a press)
#   lengths come from Settings (prefs.py presets); defaults are 25/5/15 min
# press/cancel/tick return an event name for Rika to react to, or None.

FOCUS_MS, BREAK_MS, LONG_BREAK_MS = 25 * 60_000, 5 * 60_000, 15 * 60_000
FINAL_LAP_MS = 5 * 60_000


class Pomodoro:
    def __init__(self, focus_ms=FOCUS_MS, break_ms=BREAK_MS, long_ms=LONG_BREAK_MS):
        self.lengths = (focus_ms, break_ms, long_ms)
        self.state = "idle"          # idle | focus | break | ready
        self.paused = False
        self.ends = 0
        self.left = 0                # remaining ms while paused
        self.total = 1
        self.done = 0                # focus sessions completed

    def set_lengths(self, focus_ms, break_ms, long_ms):
        self.lengths = (focus_ms, break_ms, long_ms)

    def active(self):
        return self.state in ("focus", "break")

    def _start(self, state, ms, now):
        self.state, self.paused, self.ends, self.total = state, False, now + ms, ms
        self.marks = set()           # milestones already announced this session

    def face(self):
        """Rika's base face for the timer state: headband while working, relaxed on a break."""
        if self.paused:
            return None
        return {"focus": "focused", "break": "relaxed"}.get(self.state)

    def milestone(self, now):
        """'halfway' / 'final' once per focus session (face-only cheers), else None."""
        if self.state != "focus" or self.paused:
            return None
        rem = self.ends - now
        for name, hit in (("final", rem <= min(FINAL_LAP_MS, self.total // 5)), ("halfway", rem <= self.total // 2)):
            if hit and name not in self.marks:
                self.marks.update(("halfway", name))   # reaching "final" also covers a skipped halfway
                return name
        return None

    def press(self, now):
        if self.state in ("idle", "ready"):
            self._start("focus", self.lengths[0], now)
            return "focus_start"
        if self.paused:
            self.paused, self.ends = False, now + self.left
            return "resume"
        self.paused, self.left = True, self.ends - now
        return "pause"

    def cancel(self, now):
        if self.state == "idle":
            return None
        self.state, self.paused = "idle", False
        return "cancel"

    def tick(self, now):
        if self.paused or not self.active() or now < self.ends:
            return None
        if self.state == "focus":
            self.done += 1
            self._start("break", self.lengths[2] if self.done % 4 == 0 else self.lengths[1], now)
            return "focus_end"
        self.state = "ready"
        return "break_end"

    def remaining(self, now):
        return max(0, self.left if self.paused else self.ends - now)


if __name__ == "__main__":   # python firmware/pomodoro.py
    p = Pomodoro()
    assert p.press(0) == "focus_start" and p.remaining(60_000) == FOCUS_MS - 60_000
    assert p.press(60_000) == "pause" and p.tick(10 ** 9) is None              # paused: time stands still
    assert p.press(120_000) == "resume" and p.remaining(120_000) == FOCUS_MS - 60_000
    end = 120_000 + FOCUS_MS - 60_000
    assert p.tick(end - 1) is None and p.tick(end) == "focus_end" and p.state == "break"
    assert p.tick(end + BREAK_MS) == "break_end" and p.state == "ready" and p.tick(end + 10 ** 7) is None
    for _ in range(3):                                                         # sessions 2-4: 4th break is long
        p.tick(p.ends)                                                         # let the break finish -> ready
        t = p.ends + 10 ** 7
        p.press(t); p.tick(t + FOCUS_MS)
    assert p.done == 4 and p.total == LONG_BREAK_MS
    assert p.cancel(0) == "cancel" and p.state == "idle" and p.cancel(0) is None
    q = Pomodoro()
    assert q.face() is None
    q.press(0)
    assert q.face() == "focused" and q.milestone(1000) is None
    assert q.milestone(FOCUS_MS // 2) == "halfway" and q.milestone(FOCUS_MS // 2 + 1) is None
    assert q.milestone(FOCUS_MS - FINAL_LAP_MS) == "final" and q.milestone(FOCUS_MS - 1) is None
    q.press(FOCUS_MS - 10)
    assert q.face() is None                                                    # paused: plain face
    q.press(FOCUS_MS - 10); q.tick(FOCUS_MS)
    assert q.face() == "relaxed" and q.milestone(FOCUS_MS + 1) is None         # breaks have no milestones
    r = Pomodoro(15 * 60_000, 3 * 60_000, 10 * 60_000)                       # the 15/3 preset
    r.press(0)
    assert r.remaining(0) == 15 * 60_000 and r.milestone(15 * 60_000 - 3 * 60_000) == "final"   # final lap = 1/5 of a short session
    r.tick(15 * 60_000)
    assert r.total == 3 * 60_000
    print("pomodoro ok")
