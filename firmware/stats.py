# Today's numbers for the Today page and card: focus time, coding time, finished sessions, builds run,
# and the last build. Resets when the date changes. Pure logic; main.py saves/loads it as JSON.
#   focus time  = time a Pomodoro focus session is running (not paused)
#   coding time = time in the WORKING state (a build/test seen in the last WORKING_MS)

WORKING_MS = 5 * 60_000
SAVE_EVERY_MS = 5 * 60_000   # flash wear: save at most this often (plus on session end / new day)


class Stats:
    def __init__(self, data=None):
        d = data or {}
        self.day = d.get("day")
        self.focus_ms = d.get("focus", 0)
        self.code_ms = d.get("code", 0)
        self.sessions = d.get("sessions", 0)
        self.builds = d.get("builds", 0)
        self.last_build = None           # (ok, when_ms, source): this boot only
        self.dirty_since = None

    def to_json(self):
        return {"day": self.day, "focus": self.focus_ms, "code": self.code_ms, "sessions": self.sessions, "builds": self.builds}

    def _touch(self, now):
        if self.dirty_since is None:
            self.dirty_since = now

    def new_day(self, day):
        """day = 'YYYY-MM-DD' or None if the clock isn't known. Returns True if it rolled over."""
        if day and day != self.day:
            rolled = self.day is not None
            self.day, self.focus_ms, self.code_ms, self.sessions, self.builds = day, 0, 0, 0, 0
            return rolled
        return False

    def working(self, now):
        return self.last_build is not None and now - self.last_build[1] < WORKING_MS

    def tick(self, now, dt, focusing):
        if focusing:
            self.focus_ms += dt
            self._touch(now)
        if self.working(now):
            self.code_ms += dt
            self._touch(now)

    def build(self, ok, now, source):
        self.last_build = (ok, now, source)
        self.builds += 1
        self._touch(now)

    def session_done(self, now):
        self.sessions += 1
        self._touch(now)

    def should_save(self, now, force=False):
        if self.dirty_since is not None and (force or now - self.dirty_since >= SAVE_EVERY_MS):
            self.dirty_since = None
            return True
        return False


def hm(ms):
    """'1h15m' / '45m' / '0m'."""
    m = ms // 60_000
    return "%dh%02dm" % (m // 60, m % 60) if m >= 60 else "%dm" % m


def ago(ms):
    s = ms // 1000
    if s < 60:
        return "just now"
    if s < 3600:
        return "%d min ago" % (s // 60)
    return "%d h ago" % (s // 3600)


if __name__ == "__main__":   # python firmware/stats.py
    s = Stats()
    assert not s.new_day("2026-12-01") and s.day == "2026-12-01"
    s.tick(0, 60_000, focusing=True)
    assert s.focus_ms == 60_000 and s.code_ms == 0
    s.build(True, 100_000, "vscode")
    assert s.builds == 1 and Stats(s.to_json()).builds == 1
    s.tick(110_000, 10_000, focusing=False)
    assert s.code_ms == 10_000 and s.working(110_000) and not s.working(100_000 + WORKING_MS)
    s.session_done(120_000)
    assert s.sessions == 1
    assert not s.should_save(130_000) and s.should_save(130_000, force=True) and not s.should_save(130_001)
    t = Stats(s.to_json())
    assert (t.day, t.focus_ms, t.code_ms, t.sessions) == ("2026-12-01", 60_000, 10_000, 1)
    assert t.new_day("2026-12-02") and t.sessions == 0 and t.focus_ms == 0
    assert hm(75 * 60_000) == "1h15m" and hm(45 * 60_000) == "45m" and hm(0) == "0m"
    assert ago(30_000) == "just now" and ago(120_000) == "2 min ago" and ago(7_200_000) == "2 h ago"
    print("stats ok")
