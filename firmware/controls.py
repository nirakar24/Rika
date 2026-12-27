# Knob + buttons + touch -> events:
#   ("turn", +1/-1) per detent   ("press", name) on release   ("long", name) after LONG_MS held
#   ("tap", "touch") a touch released before TOUCH_LONG_MS   ("long", "touch") a touch held that long
# Pins per WIRING.md. Encoder decoded in an IRQ (4 raw steps per detent, clockwise = +).
# In the enclosure the knob (PSH) and the TTP223 touch pad (GP12, under the top) are reachable; BAK/CON stay
# mapped for bench use: CON = press, BAK = tap. No double-press: a press fires the moment the knob is released.
# ButtonLogic / TouchLogic are pure (no hardware) so the timing is tested on the PC: python firmware/controls.py

STEPS_PER_DETENT = 4
DEBOUNCE_MS = 25
LONG_MS = 700
TOUCH_LONG_MS = 2000
TOUCH_PIN = 12
_TABLE = (0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0)   # gray-code transitions; bounce = 0


class ButtonLogic:
    """Feed it the raw level every tick; it returns press / long events. `down` = the level while pressed."""

    def __init__(self, name, down=0, long_ms=LONG_MS, short="press"):
        self.name, self.down, self.long_ms, self.short = name, down, long_ms, short
        self.level, self.changed = 1 - down, -DEBOUNCE_MS
        self.down_at, self.long_fired = 0, False

    def feed(self, v, now):
        ev = []
        if v != self.level and now - self.changed >= DEBOUNCE_MS:
            self.level, self.changed = v, now
            if v == self.down:
                self.down_at, self.long_fired = now, False
            elif not self.long_fired:
                ev.append((self.short, self.name))
        if self.level == self.down and not self.long_fired and now - self.down_at >= self.long_ms:
            self.long_fired = True
            ev.append(("long", self.name))
        return ev


def TouchLogic():
    """TTP223: high while touched. A short touch is a tap, a long one fires once while still touching."""
    return ButtonLogic("touch", down=1, long_ms=TOUCH_LONG_MS, short="tap")


class Controls:
    def __init__(self):
        from machine import Pin
        self.a, self.b = Pin(3, Pin.IN, Pin.PULL_UP), Pin(2, Pin.IN, Pin.PULL_UP)   # TRA=GP3, TRB=GP2
        self.raw = 0
        self.state = self.a.value() << 1 | self.b.value()
        self.detents = 0
        for p in (self.a, self.b):
            p.irq(self._edge, Pin.IRQ_RISING | Pin.IRQ_FALLING)
        up = Pin.PULL_UP
        self.touch_vcc = Pin(13, Pin.OUT, value=1)   # TTP223 power (draws microamps), so its 3 wires sit on pins 16-18
        self.inputs = [(Pin(4, Pin.IN, up), ButtonLogic("psh")), (Pin(6, Pin.IN, up), ButtonLogic("con")),
                       (Pin(5, Pin.IN, up), ButtonLogic("bak", short="tap")),
                       (Pin(TOUCH_PIN, Pin.IN, Pin.PULL_DOWN), TouchLogic())]   # pull-down: no sensor = silent

    def _edge(self, _):
        now = self.a.value() << 1 | self.b.value()
        self.raw += _TABLE[self.state << 2 | now]
        self.state = now

    def poll(self, now):
        ev = []
        d = self.raw // STEPS_PER_DETENT
        while self.detents != d:
            step = 1 if d > self.detents else -1
            self.detents += step
            ev.append(("turn", step))
        for pin, logic in self.inputs:
            ev += logic.feed(pin.value(), now)
        return ev


if __name__ == "__main__":   # timing self-test on the PC
    def run(logic, script, until):
        """script: {t: level}; returns events with their times."""
        lvl, out = 1 - logic.down, []
        for t in range(0, until, 5):
            lvl = script.get(t, lvl)
            out += [(t, e[0]) for e in logic.feed(lvl, t)]
        return out
    assert run(ButtonLogic("psh"), {100: 0, 200: 1}, 1000) == [(200, "press")]               # instant on release
    assert run(ButtonLogic("psh"), {100: 0, 200: 1, 300: 0, 400: 1}, 1500) == [(200, "press"), (400, "press")]
    assert run(ButtonLogic("psh"), {100: 0, 1200: 1}, 2000) == [(800, "long")]                # hold: no press after
    assert run(ButtonLogic("psh"), {100: 0, 110: 1, 115: 0, 200: 1}, 1000) == [(200, "press")]  # bounce ignored
    assert run(TouchLogic(), {100: 1, 400: 0}, 1000) == [(400, "tap")]
    assert run(TouchLogic(), {100: 1, 3000: 0}, 4000) == [(2100, "long")]                    # long touch, no tap
    assert run(TouchLogic(), {}, 3000) == []                                                 # absent sensor: silent
    print("controls ok")
