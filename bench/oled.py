# Bench test: border + text, then a refresh stress loop to catch the old I2C EIO.
# Run: python -m mpremote connect COM11 cp firmware/sh1106.py : + run bench/oled.py
import time
from machine import I2C, Pin
from sh1106 import SH1106

FREQ = 400_000  # drop to 100_000 if errors show up
N = 300

d = SH1106(I2C(0, sda=Pin(0), scl=Pin(1), freq=FREQ))
d.fill(0)
d.rect(0, 0, 128, 64, 1)          # all four edges must be visible; a missing column = wrong COL_OFFSET
d.text("NOVA / Rika", 20, 12)
d.text("OLED OK?", 32, 28)
d.show()
time.sleep(2)

errors, t0 = 0, time.ticks_ms()
for i in range(N):
    d.fill(0)
    d.rect(0, 0, 128, 64, 1)
    d.fill_rect(4 + i % 100, 24, 20, 16, 1)
    d.text(str(i), 50, 48)
    try:
        d.show()
    except OSError as e:
        errors += 1
        print("frame", i, "err", e)
ms = time.ticks_diff(time.ticks_ms(), t0)
print("frames", N, "errors", errors, "fps", round(N * 1000 / ms, 1))
d.fill(0)
d.text("errors: %d" % errors, 16, 28)
d.show()
