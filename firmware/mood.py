# Rika's mood: decides WHICH expression to show. Pure logic (no hardware), so it runs and tests on a PC.
# Times are plain ms ints from a monotonic counter that main.py keeps (so ticks_ms wrap-around can't bite).
#
#   no input for 3 min -> bored, 6 min -> sleepy (dimmed), 10 min -> off (screen sleeps)
#   any input wakes her; waking from sleepy/off -> surprised first
#   a pet (touch tap, or a press on Home) -> happy; 5 pets within 10 s -> a big cheerful moment ("pet")
#   other input (turning pages, presses) is just activity: it keeps her awake
#   while awake and left alone she sometimes has a quirk (thinking / smug / happy) every 1-3 min

BORED_MS, SLEEPY_MS, OFF_MS = 180_000, 360_000, 600_000
REACT_MS = 3000          # how long a reaction stays before she settles back
PETS_FOR_CHEER = 5
PET_RESET_MS = 10_000    # petting streak resets after this long without a pet
QUIRKS = ("thinking", "smug", "happy")
QUIRK_MS = (60_000, 180_000)


BUILD_BEEP_GAP_MS = 120_000


def build_beep(ok, source, last_ok, last_beep, now):
    """Should a build result make a sound? Only when the result CHANGES (broke it / fixed it),
    at most once per BUILD_BEEP_GAP_MS, and never for builds Claude Code ran (source 'claude')."""
    if source == "claude" or ok == last_ok:
        return False
    return last_beep is None or now - last_beep >= BUILD_BEEP_GAP_MS


class Mood:
    def __init__(self, now, randint):
        self.randint = randint
        self.last_input = now
        self.react, self.react_until = None, 0
        self.pets, self.last_pet = 0, now
        self.next_quirk = now + randint(*QUIRK_MS)

    def base(self, now, busy=False):
        idle = now - self.last_input
        if busy:                             # focus session running: stay awake, the timer must stay visible
            return "neutral"
        if idle >= OFF_MS:
            return "off"
        if idle >= SLEEPY_MS:
            return "sleepy"
        if idle >= BORED_MS:
            return "bored"
        return "neutral"

    def feel(self, expr, now, ms=REACT_MS):
        self.react, self.react_until = expr, now + ms

    def poke(self, now):
        """Activity that isn't touching her (e.g. a build ran): keeps her awake."""
        self.last_input = now

    def input(self, kind, now):
        """kind: 'pet' (a touch tap / press on Home) or anything else (activity). Returns 'woke' / 'pet' / None."""
        woke = self.base(now) in ("sleepy", "off")
        self.last_input = now
        self.next_quirk = now + self.randint(*QUIRK_MS)
        if woke:
            self.feel("surprised", now)
            return "woke"
        if kind == "pet":
            if now - self.last_pet > PET_RESET_MS:
                self.pets = 0
            self.pets, self.last_pet = self.pets + 1, now
            if self.pets >= PETS_FOR_CHEER:
                self.pets = 0
                self.feel("happy", now, 5000)
                return "pet"
            if now >= self.react_until or self.react != "happy":   # don't cut the big moment short
                self.feel("happy", now)
        return None

    def face(self, now, busy=False):
        """The expression to show right now. busy = focus session running."""
        if self.react and now < self.react_until:
            return self.react
        self.react = None
        b = self.base(now, busy)
        if b == "neutral" and not busy and now >= self.next_quirk:
            self.next_quirk = now + self.randint(*QUIRK_MS)
            self.feel(QUIRKS[self.randint(0, len(QUIRKS) - 1)], now, 2500)
            return self.react
        return b


if __name__ == "__main__":   # self-check on the PC: python firmware/mood.py
    m = Mood(0, lambda a, b: b)                       # deterministic: quirks at the max interval
    assert m.face(1000) == "neutral"
    m.input("nav", 1000); assert m.face(1500) == "neutral"          # turning pages: no face change
    m.input("pet", 5000); assert m.face(5100) == "happy"
    m2 = Mood(0, lambda a, b: b)
    assert [m2.input("pet", 1000 + i * 1500) for i in range(PETS_FOR_CHEER)][-1] == "pet"
    m3 = Mood(0, lambda a, b: b)
    assert [m3.input("pet", i * 11_000) for i in range(PETS_FOR_CHEER)][-1] is None   # too slow: no cheer
    t = 100_000
    assert m.face(t + BORED_MS) == "bored" and m.face(t + SLEEPY_MS) == "sleepy" and m.face(t + OFF_MS) == "off"
    assert m.input("nav", t + OFF_MS) == "woke" and m.face(t + OFF_MS + 10) == "surprised"   # woken up
    assert m.face(t + 2 * OFF_MS, busy=True) == "neutral"     # focusing: never sleeps, no quirks
    m.poke(t + 2 * OFF_MS); assert m.base(t + 2 * OFF_MS + 1) == "neutral"   # a build counts as activity
    m3 = Mood(0, lambda a, b: a)                      # quirk at the min interval, first quirk in the list
    assert m3.face(QUIRK_MS[0]) == "thinking" and m3.face(QUIRK_MS[0] + 3000) == "neutral"  # a quirk, then back
    G = BUILD_BEEP_GAP_MS
    assert build_beep(True, "", None, None, 0)                  # first result ever: one sound
    assert not build_beep(True, "", True, 0, 10 * G)            # pass after pass: silent
    assert not build_beep(False, "", False, 0, 10 * G)          # fail after fail: silent
    assert build_beep(False, "", True, 0, G)                    # broke it
    assert not build_beep(True, "", False, 0, G - 1)            # fixed it, but too soon after a beep
    assert not build_beep(False, "claude", True, None, 10 * G)  # Claude's runs: never a sound
    print("mood ok")
