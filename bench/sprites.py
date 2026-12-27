# Bench: cycle every expression sprite on the real OLED, labelled, 3 s each.
# Run: python -m mpremote connect COM11 cp firmware/sh1106.py firmware/rika48.bin firmware/rika48.txt : + run bench/sprites.py
import time, framebuf
from machine import I2C, Pin
from sh1106 import SH1106

ONLY = []  # [] = show all
SECONDS = 2

d = SH1106(I2C(0, sda=Pin(0), scl=Pin(1), freq=400_000))
names = open("rika48.txt").read().split()
data = open("rika48.bin", "rb").read()
for i, name in enumerate(names):
    if ONLY and name not in ONLY:
        continue
    fb = framebuf.FrameBuffer(bytearray(data[i * 288:(i + 1) * 288]), 48, 48, framebuf.MONO_HLSB)
    d.fill(0)
    d.blit(fb, 40, 0)
    d.text(name, 64 - len(name) * 4, 54)
    d.show()
    print(name)
    time.sleep(SECONDS)
