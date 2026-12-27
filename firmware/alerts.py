# System heads-ups from the Rika Agent's metrics. Pure logic (no hardware), so it runs on the PC too.
# Limits, hold times, on/off and the repeat interval come from prefs (set from the agent's settings window):
#   defaults  CPU temp >= 95 C for 10 s   RAM >= 90 % for 30 s   C: >= 95 %   CPU >= 95 % for 2 min   once per 15 min
# A gap in the metrics (agent stopped) restarts the "for" timers.

GAP_MS = 10_000

#        key     icon    value index   card text (line 1 % value, line 2)
RULES = (("temp", "temp", 3, ("CPU at %d\xb0", "Let it cool?")),
         ("ram", "ram", 1, ("RAM at %d%%", "Free some up?")),
         ("disk", "disk", 2, ("C: at %d%%", "Tidy up a bit?")),
         ("cpu", "cpu", 0, ("CPU at %d%%", "Busy, huh?")))


class Alerts:
    def __init__(self, prefs):
        self.prefs = prefs
        self.since, self.last, self.at = {}, {}, None

    def check(self, m, now):
        """m = (cpu, ram, disk, temp|None). Returns (icon, line1, line2) for a new heads-up, else None."""
        if self.at is not None and now - self.at > GAP_MS:
            self.since.clear()
        self.at = now
        cool = self.prefs.cool * 60_000
        for key, icon, i, (l1, l2) in RULES:
            limit, hold, on = self.prefs.alert(key)
            v = m[i]
            if not on or v is None or v < limit:
                self.since.pop(key, None)
                continue
            start = self.since.setdefault(key, now)
            if now - start >= hold and (key not in self.last or now - self.last[key] >= cool):
                self.last[key] = now
                return icon, l1 % v, l2
        return None


if __name__ == "__main__":   # python firmware/alerts.py
    from prefs import Prefs
    COOLDOWN_MS = 15 * 60_000
    pr = Prefs()
    pr.apply({"temp": "85"})                                     # these checks use an 85 C limit
    a = Alerts(pr)
    assert a.check((10, 50, 50, 60), 0) is None
    assert a.check((10, 50, 96, None), 2000) == ("disk", "C: at 96%", "Tidy up a bit?")      # immediate
    assert a.check((10, 50, 96, None), 4000) is None                                            # cooldown
    t = 6000
    while a.check((10, 92, 50, None), t) is None:                                               # RAM needs 30 s
        t += 2000
    assert t - 6000 == 30_000, t
    for t in range(60_000, 70_000, 2000):
        a.check((99, 50, 50, None), t)
    assert a.check((99, 50, 50, None), 200_000) is None             # gap: the CPU "for 2 min" timer restarts
    assert a.check((10, 50, 50, 88), 202_000) is None and a.check((10, 50, 50, 88), 212_000)[1] == "CPU at 88\xb0"
    assert a.check((10, 50, 97, None), 2000 + COOLDOWN_MS)[0] == "disk"                         # cooldown over
    b = Alerts(Prefs())
    assert b.check((10, 50, 50, 90), 0) is None and b.check((10, 50, 50, 90), 20_000) is None   # default 95 C
    pr2 = Prefs()
    pr2.apply({"disk_on": "0"})
    assert Alerts(pr2).check((10, 50, 99, None), 0) is None                                     # switched off
    pr3 = Prefs()
    pr3.apply({"cool": "1"})
    c = Alerts(pr3)
    assert c.check((10, 50, 99, None), 0) and c.check((10, 50, 99, None), 60_000)              # 1 min repeat
    print("alerts ok")
