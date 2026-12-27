# One-shot bench check of every part after rewiring. Follow the prompts on the OLED.
# Run: python -m mpremote connect COM11 cp firmware/sh1106.py :sh1106.py + run bench/all.py
import time
from machine import I2C, Pin, PWM

STEP_S = 20            # time allowed per interactive step
EXPECT = {"ENC A": 2, "ENC B": 3, "PSH": 4, "BAK": 5, "CON": 6}
FREE = [g for g in range(2, 29) if g not in (7, 23, 24, 25)]  # 7 = buzzer out, 23-25 = Pico W radio
results = []


def report(name, ok, note=""):
    results.append((name, ok, note))
    print("%-8s %s %s" % (name, "PASS" if ok else "FAIL", note))


# 1. OLED: on the bus, and survives a burst of full refreshes
i2c = I2C(0, sda=Pin(0), scl=Pin(1), freq=400_000)
found = i2c.scan()
d = None
if 0x3C not in found:
    report("OLED", False, "not on I2C (found %s) - check SDA=GP0 SCL=GP1, VCC=3V3, GND" % [hex(a) for a in found])
else:
    from sh1106 import SH1106
    d = SH1106(i2c)
    errs = 0
    for i in range(60):
        d.fill(0)
        d.rect(0, 0, 128, 64, 1)
        d.fill_rect(4 + i, 24, 16, 16, 1)
        try:
            d.show()
        except OSError:
            errs += 1
    report("OLED", errs == 0, "%d/60 frame errors" % errs)


def screen(*lines):
    if d:
        d.fill(0)
        d.rect(0, 0, 128, 64, 1)
        for n, s in enumerate(lines):
            d.text(s, 4, 6 + n * 13)
        d.show()


# 2. Buzzer: can't be measured, so it asks
screen("BUZZER", "listen: 3 beeps")
bz = PWM(Pin(7))
for f in (1500, 2000, 2600):
    bz.freq(f)
    bz.duty_u16(6000)
    time.sleep_ms(120)
    bz.duty_u16(0)
    time.sleep_ms(80)
bz.deinit()
report("BUZZER", True, "(played 3 beeps - did you hear them?)")
time.sleep(1)

# 3. Interactive: each step watches ALL free pins, passes on the expected one, names any wrong one
pins = [(g, Pin(g, Pin.IN, Pin.PULL_UP)) for g in FREE]


def watch(prompt, want, need):
    """Wait until every pin in `want` toggled `need` times; returns the toggle counts seen."""
    last = {g: p.value() for g, p in pins}
    seen = {}
    end = time.ticks_add(time.ticks_ms(), STEP_S * 1000)
    redraw = 0
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        for g, p in pins:
            v = p.value()
            if v != last[g]:
                last[g] = v
                seen[g] = seen.get(g, 0) + 1
        if all(seen.get(g, 0) >= need for g in want):
            break
        if time.ticks_diff(time.ticks_ms(), redraw) > 0:
            redraw = time.ticks_add(time.ticks_ms(), 300)
            screen(*prompt, "%ds left" % (time.ticks_diff(end, time.ticks_ms()) // 1000))
    return seen


def check(name, prompt, want, need):
    seen = watch(prompt, want, need)
    ok = all(seen.get(g, 0) >= need for g in want)
    stray = {g: n for g, n in seen.items() if g not in want}
    note = "" if ok else "expected GP%s" % "/".join(str(g) for g in want)
    if stray:
        note += " | activity on GP%s" % ",".join(str(g) for g in stray)
    report(name, ok, note.strip(" |"))
    screen(name, "PASS" if ok else "FAIL")
    time.sleep_ms(700)


check("KNOB", ("TURN THE KNOB", "a few clicks"), [EXPECT["ENC A"], EXPECT["ENC B"]], 8)
check("PSH", ("PRESS the KNOB", "(push it in)"), [EXPECT["PSH"]], 2)
check("BAK", ("PRESS BACK",), [EXPECT["BAK"]], 2)
check("CON", ("PRESS CONFIRM",), [EXPECT["CON"]], 2)

# Summary
fails = [r[0] for r in results if not r[1]]
print("ALL PASS" if not fails else "FAILED: " + ", ".join(fails))
screen("ALL PASS" if not fails else "FAILED:", *([] if not fails else [" ".join(fails)[:15]]))
