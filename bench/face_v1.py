# Bench: v1 sprites, unmodified, with the code-side workarounds:
#   aligned draw offsets (from tools/pack_v1.py), a blink-like shutter between expressions, 1 px idle bob.
# Run: python -m mpremote connect COM11 cp firmware/rika48.bin firmware/rika48.txt : + run bench/face_v1.py
import time, framebuf
from machine import I2C, Pin
from sh1106 import SH1106

X, Y = 40, 8          # sprite origin: centred on 128x64
SHUTTER = (8, 16, 24) # band heights per step; 24 = fully closed over a 48-px sprite
STEP_MS = 30
BOB_MS = 1200

d = SH1106(I2C(0, sda=Pin(0), scl=Pin(1), freq=400_000))
data = open("rika48.bin", "rb").read()
spr = {}
for i, line in enumerate(open("rika48.txt").read().split("\n")):
    if line:
        n, dx, dy = line.split()
        spr[n] = (framebuf.FrameBuffer(bytearray(data[i * 288:(i + 1) * 288]), 48, 48, framebuf.MONO_HLSB), int(dx), int(dy))


def draw(name, bob=0, band=0):
    fb, dx, dy = spr[name]
    d.fill(0)
    d.blit(fb, X + dx, Y + dy + bob)
    if band:  # eyelids closing from top and bottom of the sprite area
        d.fill_rect(X - 4, Y - 2, 56, band + 2, 0)
        d.fill_rect(X - 4, Y + 48 - band, 56, band + 2, 0)
    d.show()


def switch(old, new, bob):
    for b in SHUTTER:
        draw(old, bob, b)
        time.sleep_ms(STEP_MS)
    for b in reversed(SHUTTER):
        draw(new, bob, b)
        time.sleep_ms(STEP_MS)
    draw(new, bob)


def hold(name, ms):
    end = time.ticks_add(time.ticks_ms(), ms)
    bob = 0
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        draw(name, bob)
        time.sleep_ms(min(BOB_MS, max(0, time.ticks_diff(end, time.ticks_ms()))))
        bob ^= 1
    return bob


cur, bob = "neutral", 0
draw(cur)
for nxt in ("neutral", "happy", "neutral", "surprised", "angry", "neutral", "sad", "bored", "sleepy", "neutral"):
    if nxt != cur:
        switch(cur, nxt, bob)
        print(nxt)
    cur = nxt
    bob = hold(cur, 3500)
