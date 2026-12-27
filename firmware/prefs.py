# Every user setting, saved on Rika as prefs.json: the single source of truth. The knob (Settings page, Home
# hold, Focus hold) and the Rika Agent's settings window (C lines) both change them; Rika reports them back
# (an R line) so the window stays in step. Pure logic; main.py does the file I/O.
#   bright 0..2 (Low/Medium/High)   mute 0/1   pomo 0..2 (25/50/15 min presets)   form 0..2 (Girl / Curse / Eyes)
#   alerts: <key> limit, <key>_s hold seconds, <key>_on 0/1 for temp / ram / disk / cpu;  cool = minutes between repeats
#   b_vscode / b_claude  react to builds from VS Code / Claude Code     snd_build / snd_alert  beep for them
#   music_on / stats_on  show now-playing / system stats from the agent

BRIGHT = (("Low", 0x10), ("Medium", 0x60), ("High", 0xFF))
POMO = (("25", 25, 5, 15), ("50", 50, 10, 30), ("15", 15, 3, 10))   # label (focus min), focus, break, long break (min)
ALERTS = {"temp": (95, 10), "ram": (90, 30), "disk": (95, 0), "cpu": (95, 120)}   # default limit, hold seconds
LIMIT_RANGE = {"temp": (60, 105), "ram": (50, 99), "disk": (50, 99), "cpu": (50, 100)}
FLAGS = ("b_vscode", "b_claude", "snd_build", "snd_alert", "music_on", "stats_on")
# key -> (min, max) for every C-line setting
RANGES = {"bright": (0, 2), "mute": (0, 1), "pomo": (0, 2), "cool": (1, 240), "form": (0, 2)}
FORM_NAMES = ("Girl", "Curse", "Eyes")
for _k in ALERTS:
    RANGES[_k] = LIMIT_RANGE[_k]
    RANGES[_k + "_s"] = (0, 600)
    RANGES[_k + "_on"] = (0, 1)
for _k in FLAGS:
    RANGES[_k] = (0, 1)


class Prefs:
    def __init__(self, data=None):
        d = data or {}
        self.bright = d.get("bright", 1) % len(BRIGHT)
        self.mute = bool(d.get("mute", False))
        self.pomo = d.get("pomo", 0) % len(POMO)
        self.cool = d.get("cool", 15)
        self.form = d.get("form", 0) % len(FORM_NAMES)
        a = d.get("alerts") or {}
        self.alerts = {k: list(a.get(k) or (lim, hold, 1)) for k, (lim, hold) in ALERTS.items()}
        self.flags = {k: (d.get("flags") or {}).get(k, 1) for k in FLAGS}

    def to_json(self):
        return {"bright": self.bright, "mute": self.mute, "pomo": self.pomo, "cool": self.cool, "form": self.form,
                "alerts": self.alerts, "flags": self.flags}

    def contrast(self):
        return BRIGHT[self.bright][1]

    def pomo_ms(self):
        _, f, b, l = POMO[self.pomo]
        return f * 60_000, b * 60_000, l * 60_000

    def on(self, flag):
        return bool(self.flags[flag])

    def alert(self, key):
        """(limit, hold ms, enabled) for an alert key."""
        lim, hold, on = self.alerts[key]
        return lim, hold * 1000, bool(on)

    def values(self):
        """Right-hand values for the Settings rows (Brightness, Sound, Focus length, Form, Studio, About, Power off, Back)."""
        return (BRIGHT[self.bright][0], "Off" if self.mute else "On", POMO[self.pomo][0] + " min",
                FORM_NAMES[self.form], "", "", "", "")

    def next_pomo(self):
        """Focus page hold: the next length preset."""
        self.pomo = (self.pomo + 1) % len(POMO)

    def activate(self, row, pomo_idle=True):
        """Press on a Settings row. Returns 'bright' | 'mute' | 'pomo' (changed), or 'form' | 'studio' | 'about'
        (open that), 'power' (switch off), or None."""
        if row == 0:
            self.bright = (self.bright + 1) % len(BRIGHT)
            return "bright"
        if row == 1:
            self.mute = not self.mute
            return "mute"
        if row == 2:
            if not pomo_idle:
                return None
            self.pomo = (self.pomo + 1) % len(POMO)
            return "pomo"
        return {3: "form", 4: "studio", 5: "about", 6: "power"}.get(row)

    def get(self, key):
        if key in ("bright", "pomo", "cool", "form"):
            return getattr(self, key)
        if key == "mute":
            return int(self.mute)
        if key in FLAGS:
            return self.flags[key]
        base, _, part = key.partition("_")
        return self.alerts[base][{"": 0, "s": 1, "on": 2}[part]]

    def apply(self, kv):
        """Settings from a C line ({key: "value"}). Unknown keys and bad values are ignored; values are clamped.
        Returns the set of keys that actually changed."""
        changed = set()
        for key, v in kv.items():
            if key not in RANGES:
                continue
            try:
                v = int(v)
            except ValueError:
                continue
            lo, hi = RANGES[key]
            v = max(lo, min(hi, v))
            if self.get(key) == v:
                continue
            if key in ("bright", "pomo", "cool", "form"):
                setattr(self, key, v)
            elif key == "mute":
                self.mute = bool(v)
            elif key in FLAGS:
                self.flags[key] = v
            else:
                base, _, part = key.partition("_")
                self.alerts[base][{"": 0, "s": 1, "on": 2}[part]] = v
            changed.add(key)
        return changed

    def report(self):
        """The R line: every setting, so the agent's window shows exactly what Rika uses."""
        return "R " + " ".join("%s=%d" % (k, self.get(k)) for k in sorted(RANGES))


if __name__ == "__main__":   # python firmware/prefs.py
    p = Prefs()
    assert p.values() == ("Medium", "On", "25 min", "Girl", "", "", "", "") and p.pomo_ms() == (25 * 60_000, 5 * 60_000, 15 * 60_000)
    assert p.activate(0) == "bright" and p.values()[0] == "High" and p.activate(0) and p.values()[0] == "Low"
    assert p.activate(1) == "mute" and p.mute and p.values()[1] == "Off"
    assert p.activate(2, pomo_idle=False) is None and p.pomo == 0          # can't change mid-session
    assert p.activate(2) == "pomo" and p.values()[2] == "50 min"
    assert p.activate(3) == "form" and p.activate(4) == "studio" and p.activate(5) == "about" and p.activate(6) == "power"
    assert p.activate(7) is None
    f = Prefs()
    assert f.apply({"form": "1"}) == {"form"} and f.values()[3] == "Curse" and "form=1" in f.report()
    assert Prefs(f.to_json()).form == 1 and Prefs({"form": 7}).form in (0, 1, 2)
    assert f.apply({"form": "2"}) == {"form"} and f.values()[3] == "Eyes"
    q = Prefs(p.to_json())
    assert q.to_json() == p.to_json()
    assert Prefs({"bright": 99}).bright in range(3)                         # bad file values can't crash
    r = Prefs()
    assert r.alert("temp") == (95, 10_000, True) and r.on("b_claude")
    assert r.apply({"temp": "90", "temp_s": "5", "ram_on": "0", "b_claude": "0", "bright": "2"}) == \
        {"temp", "temp_s", "ram_on", "b_claude", "bright"}
    assert r.alert("temp") == (90, 5000, True) and not r.alert("ram")[2] and not r.on("b_claude") and r.bright == 2
    assert r.apply({"temp": "999", "nope": "1", "cool": "x", "mute": "1"}) == {"temp", "mute"} and r.alerts["temp"][0] == 105
    assert r.apply({"temp": "105"}) == set()                                # no change, no report needed
    rep = r.report()
    assert rep.startswith("R ") and "temp=105" in rep and "b_claude=0" in rep and "mute=1" in rep
    assert Prefs(r.to_json()).report() == rep                               # survives a save / load
    print("prefs ok")
