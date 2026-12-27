# Bench test: buzzer cues at three volumes. Listen for: is "quiet" quiet enough for a desk?
# Run: python -m mpremote connect COM11 run bench/buzzer.py
import time
from machine import I2C, Pin, PWM
from sh1106 import SH1106

TONE = 2000  # measured loudest earlier
d = SH1106(I2C(0, sda=Pin(0), scl=Pin(1), freq=400_000))
bz = PWM(Pin(7))


def beep(freq, ms, duty):
    bz.freq(freq)
    bz.duty_u16(duty)
    time.sleep_ms(ms)
    bz.duty_u16(0)


CUES = {  # (freq, ms) sequences
    "pass": ((1500, 70), (2000, 70), (2600, 110)),
    "fail": ((900, 160), (600, 260)),
    "tick": ((2000, 25),),
}
for label, duty in (("quiet", 800), ("medium", 6000), ("loud", 32768)):
    for cue, notes in CUES.items():
        d.fill(0)
        d.text(label, 8, 16)
        d.text(cue, 8, 34)
        d.show()
        print(label, cue)
        for f, ms in notes:
            beep(f, ms, duty)
            time.sleep_ms(30)
        time.sleep_ms(700)
bz.deinit()
d.fill(0)
d.text("done", 48, 28)
d.show()
