# Runs ON the Pico (MicroPython), after the firmware files are copied over:
#   cd firmware && python -m mpremote connect COM11 run ../tools/device_test.py
# Catches what the CPython sim can't: missing MicroPython features (like str.capitalize), speed and memory.
#   1. every pure module's own self-test, executed by MicroPython
#   2. every screen kind rendered into a real framebuf, timed
#   3. a page slide on the real display, timed
# Stops main.py (mpremote's Ctrl-C) while it runs; reset the board afterwards to start Rika again.
import gc
import time
import framebuf

ok = True
for mod in ("forms", "face", "nav", "controls", "anim", "fx", "alerts", "link", "gfx", "prefs", "stats", "mood", "pomodoro", "lines", "game"):
    try:
        src = open(mod + ".py").read()
    except OSError:      # deployed as .mpy (tools/deploy.sh): run self-tests with `mpremote run firmware/<mod>.py`
        continue
    try:
        exec(compile(src, mod + ".py", "exec"), {"__name__": "__main__"})
    except Exception as e:
        ok = False
        print("FAIL", mod, repr(e))
    gc.collect()

import screens
from face import load_frames

faces = load_frames()
fb = framebuf.FrameBuffer(bytearray(1024), 128, 64, framebuf.MONO_VLSB)
H = ("13:31", True, False)
SET = ("Medium", "On", "25 min", "Girl", "", "", "", "")
BODIES = [
    (("bubble", ("Back to work? I'll", "keep you company."), True), ("cup", "IDLE", False), 0),
    (("date", "01", "Mon", "Dec"), ("cup", "IDLE", True), 0),
    (("today", 3, "1h15m"), None, 0), (("build", False, "2 min ago"), None, 0),
    (("timer", "Focus", "24:37", 556), ("timer", "POMODORO", False), 1), (("focus_idle", "25:00"), None, 1),
    (("notify", True, "VS Code"), None, 3), (("alert", "temp", "CPU at 88\xb0", "Let it cool?"), None, 2),
    (("sleep", ("I'll be here when", "you're back!")), None, 0),
    (("sys", screens.sys_card((42, 63, 72, None))), None, 0),
    (("music_card", "Blinding Lights", "The Weeknd", True, 380), None, 0),
    (("music", "Blinding Lights", "The Weeknd", True, 400, "1:24", "3:20", True), None, 2),
    (("music", "Nothing playing", "Play some music!", False, None, "", "", False), None, 2),
    (("system", (("cpu", "CPU", 42, "42%"), ("ram", "RAM", 63, "63%"), ("disk", "Disk", 72, "72%"),
                 ("temp", "Temp", 61, "61\xb0C"))), None, 3),
    (("stats", 6, "4h12m", "3h05m", 14), None, 4),
    (("settings", 6, SET, 2), None, 5), (("settings", -1, SET, 0), None, 5),
    (("boot_power", 605), None, 0), (("boot_init", (("Core", "OK"), ("Personality", "Curse"))), None, 0),
    (("studio", "4/19", "Roar", "Expression"), None, 5),
    (("play", "1240", "380", 0), None, 3),
]
worst = 0
for body, chip, page in BODIES:
    t = time.ticks_ms()
    try:
        screens.render(fb, faces.get("neutral"), 0, H + (body, chip, page))
    except Exception as e:
        ok = False
        print("FAIL render", body[0], repr(e))
    worst = max(worst, time.ticks_diff(time.ticks_ms(), t))
print("render: %d kinds, slowest %d ms" % (len(BODIES), worst))
import random
from game import BugHunt
g = BugHunt(random.random, 1, 0)
g.input("press", None)
t = time.ticks_ms()
for _ in range(60):                                     # 60 game frames: update + draw
    g.update(33)
    g.draw(fb)
print("game: 60 frames in %d ms" % time.ticks_diff(time.ticks_ms(), t))
del g
gc.collect()
before = gc.mem_free()
t0 = time.ticks_ms()
curse = load_frames("curse64")                          # a form switch: load the other form's frames
switch_ms = time.ticks_diff(time.ticks_ms(), t0)
girl_face = load_frames("rika64", ("neutral",)).get("neutral")
for body, page in ((("form", girl_face, curse.get("neutral"), 1, 0), 5), (("bubble", ("...You called?",), False), 0)):
    try:
        screens.render(fb, curse.get("roar"), 0, H + (body, None, page))
    except Exception as e:
        ok = False
        print("FAIL render", body[0], repr(e))
print("form switch: %d frames in %d ms, %d KB" % (len(curse), switch_ms, (before - gc.mem_free()) // 1024))
del curse

from machine import I2C, Pin
from sh1106 import SH1106
import anim
disp = SH1106(I2C(0, sda=Pin(0), scl=Pin(1), freq=400_000))
new = bytearray(1024)
canvas = framebuf.FrameBuffer(new, 128, 64, framebuf.MONO_VLSB)
screens.render(canvas, None, 0, H + BODIES[13])
old = bytearray(disp.buf)
t = time.ticks_ms()
for o in anim.SLIDE:
    anim.slide(disp.buf, old, new, o, 1)
    disp.show()
disp.buf[:] = new
disp.show()
print("slide: %d frames in %d ms" % (len(anim.SLIDE) + 1, time.ticks_diff(time.ticks_ms(), t)))
gc.collect()
print("free RAM: %d KB" % (gc.mem_free() // 1024))
import phone
gc.collect()
before = gc.mem_free()
t = time.ticks_ms()
ble = phone.Ble()                                       # Bluetooth on (advertising as "Bangle.js Rika")
gc.collect()
print("ble: on in %d ms, %d KB; free RAM now %d KB" % (time.ticks_diff(time.ticks_ms(), t),
                                                       (before - gc.mem_free()) // 1024, gc.mem_free() // 1024))
print("DEVICE TEST", "OK" if ok else "FAILED")
