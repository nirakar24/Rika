# Bench: play the pxl-made Rika (art/rika.px.js -> tools/export_rika.mjs) on the OLED.
# Idle blink loop -> every expression -> talking. 1 px idle bob throughout.
# Run: python -m mpremote connect COM11 cp firmware/rika64.bin firmware/rika64.txt : + run bench/rika64.py
import time, framebuf
from machine import I2C, Pin
from sh1106 import SH1106

X = 32           # centre the 64-px head on the 128-px screen
BOB_MS = 1200

d = SH1106(I2C(0, sda=Pin(0), scl=Pin(1), freq=400_000))
data = open("rika64.bin", "rb").read()
F, MS = {}, {}
for i, line in enumerate(open("rika64.txt").read().split("\n")):
    if line:
        n, ms = line.split()
        F[n] = framebuf.FrameBuffer(bytearray(data[i * 512:(i + 1) * 512]), 64, 64, framebuf.MONO_HLSB)
        MS[n] = int(ms)
anim = lambda name: sorted((k for k in F if k.startswith(name + "_")), key=lambda k: int(k.rsplit("_", 1)[1]))
t0 = time.ticks_ms()


def show(name):
    bob = (time.ticks_diff(time.ticks_ms(), t0) // BOB_MS) & 1
    d.fill(0)
    d.blit(F[name], X, bob)
    d.show()


def play(name, loops=1):
    for _ in range(loops):
        for k in anim(name):
            show(k)
            time.sleep_ms(MS[k])


def hold(name, ms):
    end = time.ticks_add(time.ticks_ms(), ms)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        show(name)
        time.sleep_ms(100)


print("idle")
play("idle", 3)
for n in ("happy", "sad", "angry", "surprised", "sleepy", "bored", "smug", "love", "wink", "cool", "thinking"):
    print(n)
    hold(n, 2500)
    play("idle")          # a blink between expressions, like a real face
print("talk")
play("talk", 6)
play("idle", 2)
