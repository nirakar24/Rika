# Buzzer cues on GP7, played in the background (tick() advances them) so the face never freezes.
from machine import Pin, PWM

DUTY = 6000                  # "medium", picked on the bench (WIRING.md)
CUES = {                     # (freq Hz, ms); freq 0 = rest
    "pass": ((1500, 70), (2000, 70), (2600, 110)),
    "fail": ((900, 160), (600, 260)),
    "focus_start": ((2000, 60),),
    "focus_end": ((1800, 120), (0, 60), (1800, 120), (0, 60), (2400, 250)),
    "break_end": ((1500, 100), (2000, 150)),
    "unmute": ((2000, 40), (0, 40), (2600, 60)),
    "ping": ((2600, 40), (0, 40), (2600, 70)),                # a phone notification
    "ring": ((1800, 90), (0, 50), (1800, 90), (0, 50), (2400, 140)),   # a call (repeats while it rings)
    "pop": ((2400, 25),),                                    # Bug Hunt: a bug squashed
    "boss": ((1200, 60), (1800, 60), (2400, 120)),
    "hurt": ((500, 120),),
    "zap": ((2600, 30), (2000, 30), (1500, 50)),             # charged beam / curse burst
    "wave": ((1500, 60), (2000, 60), (2600, 90)),
    "over": ((900, 120), (0, 40), (700, 120), (0, 40), (500, 260)),
}


class Sound:
    def __init__(self, muted=False):
        self.pwm = PWM(Pin(7))
        self.pwm.duty_u16(0)
        self.muted = muted
        self.notes, self.until = [], 0

    def play(self, cue, now):
        if not self.muted and cue in CUES:
            self.notes, self.until = list(CUES[cue]), now

    def tick(self, now):
        if now < self.until:
            return
        if not self.notes:
            self.pwm.duty_u16(0)
            return
        f, ms = self.notes.pop(0)
        if f:
            self.pwm.freq(f)
        self.pwm.duty_u16(DUTY if f else 0)
        self.until = now + ms
