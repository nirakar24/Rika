# Rika's navigation: the pages you turn through and what press / hold / touch do on each.
# Pure state machine (no hardware, no MicroPython gaps): Nav.handle() and Nav.tick() return actions that
# main.py carries out. Self-test on the PC and on the Pico: python firmware/nav.py
#
#   turn   next / previous page (no wrap: a bump at the ends); in the Settings list: move; in skip mode: skip
#   press  the page's action          hold  its second action          touch tap  pet / dismiss / step back
#   Home     press: chat (also a pet)       hold: mute
#   Focus    press: start/pause/resume      hold: change length (idle) / cancel (running)
#   Music    press: play/pause (skip mode too) hold: skip mode (turn = next/prev track; hold again ends it, else 30 s after the last turn)
#   Play     press: start Bug Hunt (game.py) -> while playing, every input goes to the game
#   System, Stats                           (bump)
#   Settings press: open the list -> press changes the row -> last row "Back"; hold or tap leaves the list
#            Form / Animation studio rows open a sub-screen: turn = pick / step, press = switch / play,
#            tap or hold = back to the list

PAGES = ("home", "focus", "music", "play", "system", "stats", "settings")
FULL = ("music", "play", "system", "stats", "settings")  # full-width pages: no portrait
SETTINGS_ROWS = 8                                       # Brightness, Sound, Focus length, Form, Studio, About, Power off, Back
BACK_ROW = SETTINGS_ROWS - 1
SKIP_MS = 30_000
IDLE_HOME_MS = 30_000                                   # Stats / Settings go back Home when left alone
STUDIO_IDLE_MS = 60_000


class Nav:
    def __init__(self):
        self.page, self.sel, self.skip_until, self.at = 0, None, None, 0
        self.sub, self.pick, self.count = None, 0, 0             # "form" / "studio" (Settings), "game" (Play)

    def open_sub(self, sub, pick=0, count=2):
        """Form chooser (pick = the current form) or Studio (count = how many items)."""
        self.sub, self.pick, self.count = sub, pick, count

    @property
    def name(self):
        return PAGES[self.page]

    def skipping(self, now):
        return self.skip_until is not None and now < self.skip_until

    def go(self, i):
        """Jump to page i (e.g. Home when she dozes off). Returns the page-change action, if any."""
        if i == self.page:
            return []
        old, self.page, self.sel, self.skip_until, self.sub = self.page, i, None, None, None
        return [("page", old, i)]

    def handle(self, kind, arg, now, card=False, pomo="idle"):
        """kind/arg from controls ("turn", +-1), ("press", _), ("long", _), ("tap", _), ("long", "touch").
        card: a notification / alert is on screen (a press or tap dismisses it; "call" = a ringing call: press answers, hold declines). pomo: Pomodoro state."""
        self.at = now
        if self.sub == "game":              # playing: the knob and the touch pad are the game's
            return [("game_input", kind, arg)]
        if self.sub:
            if kind == "tap" or kind == "long":
                self.sub = None
                return [("sub_off",)]
            if kind == "turn":
                new = max(0, min(self.count - 1, self.pick + arg))
                if new == self.pick:
                    return [("bump",)]
                self.pick = new
                return [("look", new)]
            if kind == "press":
                if self.sub == "form":
                    self.sub = None
                    return [("form_pick", self.pick)]
                return [("studio_play", self.pick)]
            return []
        skipping = self.skipping(now)
        if kind == "tap":
            if self.sel is not None:
                self.sel = None
                return [("list_off",)]
            if skipping:
                self.skip_until = None
                return [("skip_off",)]
            return [("dismiss",), ("pet",)] if card else [("pet",)]
        if kind == "long" and arg == "touch":
            return [("mute",)]
        if kind == "turn":
            if self.sel is not None:
                new = max(0, min(SETTINGS_ROWS - 1, self.sel + arg))
                if new == self.sel:
                    return [("bump",)]
                self.sel = new
                return []
            if skipping:
                self.skip_until = now + SKIP_MS
                return [("music", "next" if arg > 0 else "prev")]
            if not 0 <= self.page + arg < len(PAGES):
                return [("bump",)]
            return self.go(self.page + arg)
        page = self.name
        if kind == "press":
            if card == "call":              # a phone call is ringing: press answers it (on the phone)
                return [("answer",)]
            if card:
                return [("dismiss",)]
            if page == "home":
                return [("chat",)]
            if page == "focus":
                return [("pomo_press",)]
            if page == "music":
                if skipping:
                    self.skip_until = now + SKIP_MS     # play/pause counts as using it: 30 s more
                return [("music", "play")]
            if page == "play":
                self.sub = "game"
                return [("game_start",)]
            if page == "settings":
                if self.sel is None:
                    self.sel = 0
                    return [("list_on",)]
                if self.sel == BACK_ROW:
                    self.sel = None
                    return [("list_off",)]
                return [("set", self.sel)]
            return [("bump",)]
        if kind == "long":
            if card == "call":              # a phone call is ringing: hold declines it
                return [("decline",)]
            if page == "home":
                return [("mute",)]
            if page == "focus":
                return [("pomo_length",)] if pomo == "idle" else [("pomo_cancel",)]
            if page == "music":
                if skipping:                # hold again: done skipping, turns change pages again
                    self.skip_until = None
                    return [("skip_off",)]
                self.skip_until = now + SKIP_MS
                return [("skip_on",)]
            if page == "settings" and self.sel is not None:
                self.sel = None
                return [("list_off",)]
            return [("bump",)]
        return []

    def tick(self, now):
        """Timeouts: skip mode ends 30 s after the last turn; Stats / Settings go Home after 30 s alone."""
        acts = []
        if self.skip_until is not None and now >= self.skip_until:
            self.skip_until = None
            acts.append(("skip_off",))
        if self.name in ("stats", "settings") and now - self.at >= (STUDIO_IDLE_MS if self.sub == "studio" else IDLE_HOME_MS):
            acts += self.go(0)
        return acts


if __name__ == "__main__":   # python firmware/nav.py  (also run on the Pico by tools/device_test.py)
    n = Nav()
    assert n.handle("turn", -1, 0) == [("bump",)] and n.name == "home"                 # no wrap
    assert n.handle("press", "psh", 0) == [("chat",)]
    assert n.handle("long", "psh", 0) == [("mute",)]
    assert n.handle("turn", 1, 0) == [("page", 0, 1)] and n.name == "focus"
    assert n.handle("press", "psh", 0) == [("pomo_press",)]
    assert n.handle("long", "psh", 0, pomo="idle") == [("pomo_length",)]
    assert n.handle("long", "psh", 0, pomo="focus") == [("pomo_cancel",)]
    assert n.handle("turn", 1, 0) == [("page", 1, 2)] and n.name == "music"
    assert n.handle("press", "psh", 0) == [("music", "play")]
    assert n.handle("long", "psh", 1000) == [("skip_on",)] and n.skipping(1000)
    assert n.handle("turn", 1, 2000) == [("music", "next")] and n.name == "music"     # skip mode: turns skip
    assert n.handle("turn", -1, 4500) == [("music", "prev")]                          # each turn restarts 30 s
    assert n.tick(34000) == [] and n.tick(34500) == [("skip_off",)] and not n.skipping(34500)
    assert n.handle("long", "psh", 5000) == [("skip_on",)]
    assert n.handle("press", "psh", 5500) == [("music", "play")] and n.skipping(5500)  # play/pause, still skipping
    assert n.handle("long", "psh", 6000) == [("skip_off",)] and not n.skipping(6000)  # hold again: off
    assert n.handle("turn", 1, 8000) == [("page", 2, 3)] and n.name == "play"        # turning pages again
    assert n.handle("press", "psh", 8000) == [("game_start",)] and n.sub == "game"
    assert n.handle("turn", 1, 8000) == [("game_input", "turn", 1)] and n.name == "play"   # the game has the knob
    assert n.handle("long", "psh", 8000) == [("game_input", "long", "psh")]
    n.sub = None                                                                     # (main.py: the game quit)
    assert n.tick(8000 + 10 * IDLE_HOME_MS) == [] and n.name == "play"              # Play doesn't time out
    n.handle("turn", 1, 8000)
    assert n.handle("press", "psh", 8000) == [("bump",)] and n.name == "system"      # System has no action
    n.handle("turn", 1, 8000)
    n.handle("turn", 1, 8000)
    assert n.name == "settings" and n.handle("turn", 1, 8000) == [("bump",)]          # last page
    assert n.handle("press", "psh", 9000) == [("list_on",)] and n.sel == 0
    assert n.handle("press", "psh", 9000) == [("set", 0)]
    assert n.handle("turn", 1, 9000) == [] and n.sel == 1 and n.name == "settings"   # turns move the list
    for _ in range(BACK_ROW - 1):
        n.handle("turn", 1, 9000)
    assert n.sel == BACK_ROW and n.handle("press", "psh", 9000) == [("list_off",)] and n.sel is None
    n.handle("press", "psh", 9000)
    assert n.handle("tap", "touch", 9000) == [("list_off",)]                          # tap steps out
    assert n.tick(9000 + IDLE_HOME_MS) == [("page", 6, 0)] and n.name == "home"      # left alone: back Home
    assert n.handle("tap", "touch", 0) == [("pet",)]
    assert n.handle("tap", "touch", 0, card=True) == [("dismiss",), ("pet",)]
    assert n.handle("press", "psh", 0, card=True) == [("dismiss",)]
    assert n.handle("long", "psh", 0, card="call") == [("decline",)]
    assert n.handle("press", "psh", 0, card="call") == [("answer",)]
    assert n.handle("tap", "touch", 0, card="call") == [("dismiss",), ("pet",)]
    assert n.handle("long", "touch", 0) == [("mute",)]
    n.go(2)
    n.handle("long", "psh", 0)
    assert n.handle("tap", "touch", 100) == [("skip_off",)]                           # tap ends skip mode
    s = Nav()
    s.go(6)
    s.open_sub("form", pick=0)
    assert s.handle("turn", -1, 0) == [("bump",)] and s.handle("turn", 1, 0) == [("look", 1)]
    assert s.handle("press", "psh", 0) == [("form_pick", 1)] and s.sub is None and s.name == "settings"
    s.open_sub("studio", count=19)
    assert s.handle("turn", 1, 0) == [("look", 1)] and s.handle("press", "psh", 0) == [("studio_play", 1)]
    assert s.tick(30_000) == [] and s.tick(60_000) == [("page", 6, 0)] and s.sub is None     # the Studio waits 60 s
    s.go(6)
    s.open_sub("form")
    assert s.handle("long", "psh", 0) == [("sub_off",)] and s.sub is None                   # hold: back to the list
    print("nav ok")
