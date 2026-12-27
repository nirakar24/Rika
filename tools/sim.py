"""End-to-end simulation: runs the REAL firmware/main.py on the PC with stand-in hardware.

Virtual clock, scripted knob input and PC messages, a fake display that saves snapshots.
Catches logic bugs (modes, timing, content queue) without the Pico.
Output: tools/out/sim_<ms>_<label>.png ; exits non-zero on any firmware exception.

Run (repo root): python tools/sim.py
"""
import os
import shutil
import sys
import tempfile
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tools", "out")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "firmware"))
from fbshim import FrameBuffer, install, png  # noqa: E402
install()


class StopSim(BaseException):           # BaseException: main.py's `except Exception` must not swallow it
    pass


# ---------------------------------------------------------------- virtual time
CLOCK = {"ms": 0, "end": 0}
SCRIPT = []                              # (at_ms, action) sorted
SNAPS = []


def _sleep_ms(ms):
    CLOCK["ms"] += max(ms, 1)
    if CLOCK["ms"] >= CLOCK["end"]:
        raise StopSim()


sys.modules["time"] = types.SimpleNamespace(
    ticks_ms=lambda: CLOCK["ms"], ticks_diff=lambda a, b: a - b, sleep_ms=_sleep_ms, sleep=lambda s: _sleep_ms(int(s * 1000)))


# ---------------------------------------------------------------- machine
class _Pin:
    IN = OUT = PULL_UP = PULL_DOWN = IRQ_RISING = IRQ_FALLING = 0

    def __init__(self, *a, **k):
        pass

    def value(self, v=None):
        return 1

    def init(self, *a, **k):
        pass

    def irq(self, *a, **k):
        pass


class _RTC:                              # advances with the virtual clock once set
    dt, set_at = (2000, 1, 1, 5, 0, 0, 0, 0), 0

    def datetime(self, v=None):
        if v is not None:
            _RTC.dt, _RTC.set_at = v, CLOCK["ms"]
            return
        y, mo, d, wd, h, mi, s, _ = _RTC.dt
        t = h * 3600 + mi * 60 + s + (CLOCK["ms"] - _RTC.set_at) // 1000
        return (y, mo, d, wd, t // 3600 % 24, t // 60 % 60, t % 60, 0)


class _PWM:
    def __init__(self, *a):
        pass

    def freq(self, f):
        pass

    def duty_u16(self, d):
        pass


def _reset():
    raise SystemExit("firmware called reset() after a crash (see error.txt)")


sys.modules["machine"] = types.SimpleNamespace(Pin=_Pin, I2C=lambda *a, **k: None, RTC=_RTC, PWM=_PWM, reset=_reset)


# ---------------------------------------------------------------- display
class _Display(FrameBuffer):
    def __init__(self, i2c, *a, **k):
        super().__init__(None, 128, 64)
        self.on, self.level = True, None

    def contrast(self, v):
        self.level = v

    def power(self, on):
        self.on = on

    def show(self):
        pass


DISP = {}


def _make_display(i2c, *a, **k):
    DISP["d"] = _Display(i2c)
    return DISP["d"]


sys.modules["sh1106"] = types.SimpleNamespace(SH1106=_make_display)

# ---------------------------------------------------------------- scripted inputs and PC link
INPUT, LINK = [], []


class _Controls:
    def poll(self, now):
        out, INPUT[:] = INPUT[:], []
        return out


class _Link:
    def poll(self):
        out, LINK[:] = LINK[:], []
        return out


class _DS1302:
    def read(self):
        return None                      # module not fitted yet: falls back to the PC time

    def write(self, *a):
        pass


sys.modules["controls"] = types.SimpleNamespace(Controls=_Controls)
SENT = []                                # Rika -> PC lines (music control)
sys.modules["link"] = types.SimpleNamespace(Link=_Link, send=SENT.append)
sys.modules["ds1302"] = types.SimpleNamespace(DS1302=_DS1302)


PHONE, PHONE_SENT = [], []              # phone -> Rika lines (Gadgetbridge) / Rika -> phone
import phone  # noqa: E402  (the firmware's own parser; only the radio is faked)


class _Ble:
    def __init__(self):
        pass

    def lines(self):
        out, PHONE[:] = PHONE[:], []
        return out

    def send(self, text):
        PHONE_SENT.append(text)

    def connected(self):
        return True


phone.Ble = _Ble


def at(ms, action):
    SCRIPT.append((ms, action))


def snap(label):
    def f():
        d = DISP["d"]
        SNAPS.append(label)
        px = d.px if d.on else [[0] * 128 for _ in range(64)]
        png(os.path.join(OUT, "sim_%07d_%s.png" % (CLOCK["ms"], label)), px)
    return f


def press(kind="press", name="psh"):
    return lambda: INPUT.append((kind, name))


def turn(n):
    return lambda: INPUT.extend([("turn", 1 if n > 0 else -1)] * abs(n))


def msg(m):
    return lambda: LINK.append(m)


# ---------------------------------------------------------------- the scripted day
def tap():
    return lambda: INPUT.append(("tap", "touch"))


S = 1000
M = 60 * S
at(500, msg(("time", [2026, 12, 1, 14, 30, 0, 0])))
at(600, snap("boot_power"))
at(2 * S, snap("boot_init"))
at(3 * S, snap("boot_reveal"))
at(5 * S, msg(("build", True, "")))
at(6 * S, snap("notify_pass"))
at(9 * S, snap("after_notify"))
at(12 * S, press())                      # Home: press = she says something
at(13 * S, snap("home_chat"))
at(20 * S, turn(1))                      # -> Focus
at(21 * S, snap("focus_idle"))
at(22 * S, press("long"))                # length 25 -> 50
at(23 * S, snap("focus_len50"))
at(24 * S, press("long"))                # -> 15
at(25 * S, press("long"))                # -> back to 25
at(26 * S, press())                      # start a focus session
at(27 * S, snap("focus_start_line"))
at(45 * S, snap("focus_timer"))
at(50 * S, msg(("build", False, "claude")))
at(51 * S, snap("notify_fail_on_focus"))
at(60 * S, press())                      # pause
at(61 * S, snap("paused"))
at(62 * S, press("long"))                # cancel
at(63 * S, snap("cancelled"))
at(64 * S, turn(1))                      # -> Music (agent not running yet)
at(65 * S, snap("music_none"))
at(66 * S, turn(2))                      # -> System (past Play)
at(67 * S, snap("system_none"))
at(68 * S, turn(1))                      # -> Today
at(69 * S, snap("stats"))
at(70 * S, turn(1))                      # -> Settings
at(71 * S, snap("settings"))
at(72 * S, press())                      # open the list
at(73 * S, press())                      # Brightness Medium -> High
at(74 * S, snap("settings_edit"))
at(75 * S, turn(6))                      # down to Back (and bump at the end)
at(76 * S, snap("settings_back_row"))
at(77 * S, press())                      # Back: leave the list
at(78 * S, turn(1))                      # last page: bump
at(79 * S, snap("settings_rest"))
at(110 * S, snap("auto_home"))           # Settings left alone 30 s -> Home
at(3 * M + 30 * S, snap("bored_ambient"))
at(8 * M, snap("sleep_card"))            # last input 1:18 -> sleepy from 7:18
at(12 * M, snap("screen_off"))           # off from 11:18
at(12 * M + 5 * S, tap())                # a tap wakes her
at(12 * M + 6 * S, snap("woke"))

# Rika Agent: metrics every 2 s from 12:10; RAM climbs over 90 % at 13:00 -> heads-up after 30 s
for t in range(12 * M + 10 * S, 18 * M, 2 * S):
    at(t, msg(("metrics", (37, 95 if 13 * M <= t < 14 * M else 61, 72, 58))))
at(12 * M + 12 * S, turn(4))             # -> System
at(12 * M + 15 * S, snap("system"))
at(12 * M + 45 * S, snap("system_stays"))  # a live page: no auto-return
at(12 * M + 46 * S, turn(-4))            # back Home
at(13 * M + 33 * S, snap("ram_alert"))
at(13 * M + 50 * S, snap("after_alert"))

# Music: the agent streams now-playing every 5 s; hold opens skip mode, turns skip, press plays/pauses
PAUSED = (14 * M + 56 * S, 15 * M + 30 * S)          # the player follows the knob's play/pause
for t in range(14 * M + 40 * S, 18 * M, 5 * S):
    at(t, msg(("music", (not PAUSED[0] <= t < PAUSED[1], (t - 14 * M) // S, 200, "Blinding Lights", "The Weeknd"))))
at(14 * M + 45 * S, turn(2))             # -> Music
at(14 * M + 48 * S, snap("music"))
at(14 * M + 50 * S, press("long"))       # skip mode on
at(14 * M + 50 * S + 500, turn(1))       # next track
at(14 * M + 51 * S, snap("music_skip"))
at(14 * M + 52 * S, press("long"))       # hold again: skip mode off
at(14 * M + 55 * S, snap("music_skip_ended"))
at(14 * M + 56 * S, press())             # pause
at(14 * M + 56 * S + 100, snap("music_paused"))
at(14 * M + 58 * S, turn(-2))            # back Home
at(15 * M + 20 * S, tap())               # pet her
at(15 * M + 20 * S + 300, snap("petted"))
# Settings window: the agent changes settings (C), asks for them (Q); Rika answers with R lines
at(15 * M + 25 * S, msg(("config", {"temp": "90", "b_claude": "0", "bogus": "1"})))
at(15 * M + 26 * S, msg(("query",)))
for i in range(5):
    at(15 * M + 35 * S + i * 30 * S, snap("music_ambient_%d" % i))

# Curse Form: Settings > Form > Curse, her boot greeting, the Studio, a failed build, sleep + wake, back to Girl
C = 18 * M
at(C + 5 * S, turn(6))                   # -> Settings
at(C + 6 * S, press())                   # open the list
at(C + 7 * S, turn(3))                   # -> Form
at(C + 8 * S, press())                   # the chooser
at(C + 9 * S, snap("chooser"))
at(C + 10 * S, turn(1))                  # -> Curse
at(C + 11 * S, snap("chooser_curse"))
at(C + 12 * S, press())                  # switch
at(C + 12 * S + 300, snap("curse_emerge"))
at(C + 15 * S, snap("curse_greeting"))
at(C + 15 * S + 500, turn(6))            # she went Home for her entrance: back to Settings
at(C + 16 * S, press())                  # open the list
at(C + 16 * S + 300, turn(4))            # -> Animation studio
at(C + 17 * S, press())
at(C + 18 * S, snap("studio"))
at(C + 19 * S, turn(3))                  # -> Roar
at(C + 20 * S, snap("studio_roar"))
at(C + 21 * S, turn(13))                 # -> the first effect (aura)
at(C + 22 * S, press())
at(C + 22 * S + 250, snap("studio_aura"))
at(C + 24 * S, tap())                    # leave the Studio
at(C + 25 * S, press("long"))            # leave the list
at(C + 26 * S, turn(-6))                 # Home
at(C + 30 * S, msg(("build", False, "")))
at(C + 30 * S + 200, snap("curse_fail"))
at(C + 32 * S, msg(("build", False, "")))
at(C + 34 * S, msg(("build", False, "")))   # the third fail in a row: she lunges
at(C + 34 * S + 260, snap("curse_lunge_pull"))
at(C + 34 * S + 380, snap("curse_lunge_strike"))
for t in range(C + 40 * S, C + 60 * S, 2 * S):   # a hot CPU (99 C, the limit is 95) for 10 s+: she roars
    at(t, msg(("metrics", (37, 61, 72, 99))))
at(C + 50 * S + 350, snap("curse_roar"))
at(C + 51 * S, snap("curse_roar_hold"))
at(C + 5 * M, snap("curse_prowl"))       # bored (3 min alone): she prowls
at(C + 7 * M, snap("curse_sleep"))       # sleepy 6 min after the last input
at(C + 10 * M + 50 * S + 300, snap("curse_dissolving"))   # off 10 min after the alert (C+50 s) woke her
at(C + 12 * M, snap("curse_off"))
at(C + 12 * M + 5 * S, tap())            # wake: she emerges
at(C + 12 * M + 5 * S + 300, snap("curse_wake"))
at(C + 13 * M, msg(("metrics", (37, 61, 72, 58))))
at(C + 13 * M + S, msg(("config", {"form": "0"})))      # the agent's window: back to Girl
at(C + 13 * M + 4 * S, snap("girl_again"))

# Bug Hunt (the Play page), in Girl Form: sweep-and-fire, the beam, the burst, the idle pause, quit, then a lost game
G = C + 14 * M
at(G, turn(3))                           # -> Play
at(G + S, snap("play_page"))
at(G + 2 * S, press())                   # start
at(G + 2 * S + 500, snap("game_banner"))
for k in range(100):                     # 30 s of sweeping the aim around and firing
    at(G + 4 * S + k * 300, turn(1))
    at(G + 4 * S + k * 300 + 100, press())
at(G + 20 * S, snap("game_play"))
at(G + 20 * S + 200, press("long"))      # the charged beam
at(G + 20 * S + 260, snap("game_beam"))
at(G + 25 * S, tap())                    # the curse burst
at(G + 25 * S + 120, snap("game_burst"))
at(G + 34 * S + 20 * S + 500, snap("game_paused"))   # 20 s without input: paused (if she survived)
at(G + 56 * S, press("long"))            # quit (from the pause, or leave the game-over panel)
at(G + 57 * S, snap("play_after"))       # the Play page shows the last score
at(G + 58 * S, press())                  # a new game, no defence this time
at(G + 90 * S, snap("game_over"))
at(G + 91 * S, press("long"))            # leave
at(G + 92 * S, snap("play_final"))

# the phone (Gadgetbridge over BLE): the clock, a message, it read on the phone, a call declined, a call ended there
def ph(line):
    return lambda: PHONE.append(line)


F = C + 16 * M
at(F, ph(b"setTime(1796563800);E.setTimeZone(5.5);"))       # 2026-12-06 13:30 UTC -> 19:00 local
at(F + 2 * S, ph(b'GB({"t":"notify","id":41,"src":"WhatsApp","title":"Mom","body":"Did you eat? Call me when you are free"})'))
at(F + 3 * S, snap("phone_notify"))
at(F + 5 * S, ph(b'GB({"t":"notify-","id":41})'))              # read on the phone: the card goes
at(F + 5 * S + 200, snap("phone_notify_gone"))
at(F + 8 * S, ph(b'GB({"t":"call","cmd":"incoming","name":"Mom","number":"+919876543210"})'))
at(F + 9 * S, snap("phone_call"))
at(F + 10 * S, press("long"))                                        # hold: decline
at(F + 10 * S + 200, snap("phone_declined"))
at(F + 14 * S, ph(b'GB({"t":"call","cmd":"incoming","name":"","number":"+911234567890"})'))
at(F + 15 * S, snap("phone_call_number"))
at(F + 16 * S, press())                                               # press: answer
at(F + 17 * S, ph(b'GB({"t":"call","cmd":"end"})'))           # answered / hung up on the phone
at(F + 17 * S + 200, snap("phone_call_over"))
# the phone's music: it plays, the knob controls the phone; then the laptop starts playing and takes over
at(F + 20 * S, ph(b'GB({"t":"musicstate","state":"play","position":10,"shuffle":1,"repeat":0})'))
at(F + 20 * S + 50, ph(b'GB({"t":"musicinfo","artist":"Arijit Singh","album":"B","track":"Kesariya","dur":268,"c":-1,"n":-1})'))
at(F + 21 * S, turn(-1))                 # Play -> Music
at(F + 23 * S, snap("phone_music"))
at(F + 24 * S, press())                  # pause: goes to the phone
at(F + 25 * S, ph(b'GB({"t":"musicstate","state":"pause","position":15,"shuffle":1,"repeat":0})'))
at(F + 26 * S, snap("phone_music_paused"))
at(F + 27 * S, msg(("music", (True, 5, 200, "Blinding Lights", "The Weeknd"))))    # the laptop plays: it takes over
at(F + 28 * S, snap("pc_takes_over"))
at(F + 29 * S, press())                  # now the knob pauses the laptop
at(F + 30 * S, ph(b'GB({"t":"musicstate","state":"pause","position":15,"shuffle":1,"repeat":0})'))  # can't take it back
at(F + 31 * S, snap("pc_keeps_it"))
at(F + 32 * S, turn(1))                  # back to Play

# Settings > Power off, then hold to power on
W = C + 18 * M
at(W, turn(10))                          # -> Settings (the last page)
at(W + S, press())                       # open the list
at(W + 2 * S, turn(6))                   # -> Power off
at(W + 3 * S, snap("power_row"))
at(W + 4 * S, press())                   # she says bye...
at(W + 4 * S + 500, snap("power_bye"))
at(W + 10 * S, snap("power_off"))        # ...and goes dark
at(W + 12 * S, press())                  # a press does nothing while off
at(W + 12 * S + 300, snap("power_off_press"))
at(W + 15 * S, press("long"))            # hold: power on
at(W + 15 * S + 600, snap("power_on_boot"))
at(W + 22 * S, snap("power_on_home"))

# Eyes Form: picked in the chooser; Home is the eyes alone, events and other pages show them small
E = W + 30 * S
at(E, turn(6))                           # -> Settings
at(E + S, press())                       # open the list
at(E + 2 * S, turn(3))                   # -> Form
at(E + 3 * S, press())                   # the chooser (Girl is current)
at(E + 4 * S, turn(2))                   # -> Eyes
at(E + 5 * S, snap("chooser_eyes"))
at(E + 6 * S, press())                   # switch: they open
at(E + 6 * S + 250, snap("eyes_wake"))
at(E + 12 * S, snap("eyes_home"))
at(E + 14 * S, tap())                    # pet: happy eyes
at(E + 14 * S + 300, snap("eyes_happy"))
at(E + 20 * S, ph(b'GB({"t":"notify","id":42,"src":"Slack","title":"Ana","body":"Standup in 5"})'))
at(E + 21 * S, snap("eyes_notify"))
at(E + 30 * S, turn(1))                  # -> Focus: the eyes go small beside the timer
at(E + 31 * S, snap("eyes_focus"))
at(E + 32 * S, turn(-1))                 # Home
at(E + 7 * M, snap("eyes_sleepy"))

SCRIPT.sort(key=lambda x: x[0])
CLOCK["end"] = SCRIPT[-1][0] + 500

_orig_sleep = _sleep_ms


def _sleep_with_script(ms):
    _orig_sleep(ms)
    while SCRIPT and SCRIPT[0][0] <= CLOCK["ms"]:
        SCRIPT.pop(0)[1]()


sys.modules["time"].sleep_ms = _sleep_with_script

# run in a scratch dir holding only what the firmware reads (face frames); prefs/stats get written there
work = tempfile.mkdtemp(prefix="rika_sim_")
for f in ("rika64.bin", "rika64.txt", "curse64.bin", "curse64.txt", "fx.bin", "fx.txt"):
    shutil.copy(os.path.join(ROOT, "firmware", f), work)
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    if f.startswith("sim_"):
        os.remove(os.path.join(OUT, f))
os.chdir(work)
try:
    import main  # noqa: F401  (runs the firmware)
except StopSim:
    pass
print("simulated %.1f min, %d snapshots -> tools/out/sim_*.png" % (CLOCK["ms"] / 60000, len(SNAPS)))
print("files written by the firmware:", sorted(f for f in os.listdir(work) if f.endswith(".json")))
print("sent to the PC:", [s[:40] for s in SENT])
K = [s for s in SENT if s.startswith("K ")]
R = [s for s in SENT if s.startswith("R ")]
assert K == ["K next", "K play", "K play"], K
assert len(R) == 3 and all("temp=90" in r and "b_claude=0" in r and "bogus" not in r for r in R), R
assert "form=0" in R[-1], R[-1]
if os.path.exists(os.path.join(work, "error.txt")):
    print(open(os.path.join(work, "error.txt")).read())
    sys.exit(1)
print("sent to phone:", PHONE_SENT)
assert PHONE_SENT[2:] == ['{"t":"music","n":"pause"}'], PHONE_SENT
