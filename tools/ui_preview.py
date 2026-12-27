"""Render the FIRMWARE's screens on the PC and diff them against the approved mockups.

Runs firmware/screens.py unchanged, through a tiny stand-in for MicroPython's `framebuf`.
Writes tools/out/<name>.png (4x) and prints how many pixels differ from art/ui.px.js.

Run (repo root):  node --no-warnings tools/export_mock_bits.mjs && python tools/ui_preview.py
"""
import json
import os
import struct
import sys
import types
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "firmware"))


sys.path.insert(0, os.path.join(ROOT, "tools"))
from fbshim import FrameBuffer, MONO_HLSB, install, png  # noqa: E402
install()
import screens  # noqa: E402  (needs the framebuf stand-in)


# ---------------------------------------------------------------- the faces (same frames the device uses)
data = open(os.path.join(ROOT, "firmware", "rika64.bin"), "rb").read()
names = [l.split()[0] for l in open(os.path.join(ROOT, "firmware", "rika64.txt")).read().split("\n") if l]
FACES = {n: FrameBuffer(data[i * 512:(i + 1) * 512], 64, 64, MONO_HLSB) for i, n in enumerate(names)}
cdata = open(os.path.join(ROOT, "firmware", "curse64.bin"), "rb").read()     # Curse Form, as "c_<frame>"
cnames = [l.split()[0] for l in open(os.path.join(ROOT, "firmware", "curse64.txt")).read().split("\n") if l]
FACES.update({"c_" + n: FrameBuffer(cdata[i * 512:(i + 1) * 512], 64, 64, MONO_HLSB) for i, n in enumerate(cnames)})

P = screens.bubble_pages
# the same content as each mockup in art/ui.px.js
IDLE = ("cup", "IDLE", False)
SLEEP = tuple(__import__("gfx").wrap("I'll be here when you're back!", screens.SLEEP_TEXT_W))
SET = ("Medium", "On", "25 min", "Girl", "", "", "", "")
BOOT = (("Core", "OK"), ("Personality", "Curse"), ("Clock", "OK"), ("Link (PC)", "waiting"))
SONG = ("Blinding Lights", "The Weeknd", True, 400, "1:24", "3:20")
VIEWS = {   # name: (face, (time, pc, muted, body, chip, page))
    "r01_home": ("neutral", ("13:29", True, False, ("bubble", P("Back to work? I'll keep you company.")[0], True), IDLE, 0)),
    "r02_working": ("happy", ("13:31", True, False, ("bubble", P("It works! Told you.")[0], False), ("keys", "WORKING", False), 0)),
    "r03_focus": ("focused", ("13:32", True, False, ("timer", "Focus", "24:37", 556), ("timer", "POMODORO", False), 1)),
    "r04_break": ("relaxed", ("14:05", True, False, ("bubble", P("Break time! Stretch a bit and hydrate!")[0], False), ("leaf", "BREAK", False), 0)),
    "r07_notify": ("surprised", ("14:05", True, False, ("notify", True, "VS Code"), None, 0)),
    "r09_sleep": ("sleepy", ("13:32", True, False, ("sleep", SLEEP), None, 0)),
    "r01b_date": ("neutral", ("15:10", True, False, ("date", "01", "Mon", "Dec"), IDLE, 0)),
    "r01c_today": ("neutral", ("15:10", True, False, ("today", 3, "1h15m"), IDLE, 0)),
    "r01d_build": ("neutral", ("15:10", True, False, ("build", True, "2 min ago"), IDLE, 0)),
    "r01e_system": ("neutral", ("15:10", True, False, ("sys", screens.sys_card((42, 63, 72, 61))), IDLE, 0)),
    "r11_alert": ("surprised", ("15:20", True, False, ("alert", "ram", "RAM at 92%", "Free some up?"), None, 0)),
    "r01f_music": ("neutral", ("15:30", True, False, ("music_card", "Blinding Lights", "The Weeknd", True, 380), IDLE, 0)),
    "r14_focus_idle": ("cool", ("13:40", True, False, ("focus_idle", "25:00"), IDLE, 1)),
    "p_music": ("neutral", ("15:30", True, False, ("music",) + SONG + (False,), None, 2)),
    "p_music_skip": ("neutral", ("15:30", True, False, ("music",) + SONG + (True,), None, 2)),
    "p_system": ("neutral", ("15:12", True, False, ("system", (("cpu", "CPU", 42, "42%"), ("ram", "RAM", 63, "63%"),
                                                            ("disk", "Disk", 72, "72%"), ("temp", "Temp", 61, "61°C"))), None, 4)),
    "p_stats": ("neutral", ("13:32", True, False, ("stats", 6, "4h12m", "3h05m", 14), None, 5)),
    "p_play": ("neutral", ("15:20", True, False, ("play", "1240", "380", 0), None, 3)),
    "p_settings": ("neutral", ("13:31", True, False, ("settings", -1, SET, 0), None, 6)),
    "p_settings_edit": ("neutral", ("13:31", True, False, ("settings", 3, SET, 0), None, 6)),
    "p_settings_end": ("neutral", ("13:31", True, False, ("settings", 7, SET, 3), None, 6)),
    "p_form": ("neutral", ("13:31", True, False, ("form", (FACES["neutral"], FACES["c_neutral"], None), 1, 0), None, 6)),
    "s_studio": ("c_roar", ("15:40", True, False, ("studio", "4/19", "Roar", "Expression"), None, 6)),
    "s_studio_anim": ("c_emerge_3", ("15:40", True, False, ("studio", "15/19", "Emerge", "Animation"), None, 6)),
    "b_power": ("neutral", ("13:29", True, False, ("boot_power", 605), None, 0)),
    "b_init": ("neutral", ("13:29", True, False, ("boot_init", BOOT), None, 0)),
    "b_reveal_girl": ("happy", ("13:29", True, False, ("bubble", P("Hi! Ready when you are.")[0], False), IDLE, 0)),
    "b_reveal_curse": ("c_amused", ("13:29", True, False, ("bubble", P("...You called?")[0], False), IDLE, 0)),
    "cs_home": ("c_neutral", ("13:29", True, False, ("bubble", P("Back to work. Try not to bore me.")[0], False), IDLE, 0)),
    "cs_focus": ("c_focused", ("13:32", True, False, ("timer", "Focus", "24:37", 556), ("timer", "POMODORO", False), 1)),
    "cs_notify": ("c_enraged", ("14:05", True, False, ("notify", False, "VS Code"), None, 0)),
    "cs_alert": ("c_alert", ("15:20", True, False, ("alert", "ram", "RAM at 92%", "Free some up?"), None, 0)),
    "r15_phone": ("surprised", ("14:05", 3, False, ("phone", "WhatsApp", "Mom", "Did you eat? Call me when you are free"), None, 0)),
    "r16_call": ("surprised", ("14:05", 3, False, ("call", "Mom", "+919876543210"), None, 0)),
    "cs_sleep": ("c_dormant", ("13:32", True, False, ("sleep", tuple(__import__("gfx").wrap("Wake me when it's worth it.", screens.SLEEP_TEXT_W))), None, 0)),
}

mock_path = os.path.join(ROOT, "tools", "out", "mock_bits.json")
mocks = json.load(open(mock_path)) if os.path.exists(mock_path) else {}
os.makedirs(os.path.join(ROOT, "tools", "out"), exist_ok=True)
worst = 0
for name, (face, view) in VIEWS.items():
    fb = FrameBuffer(None, 128, 64)
    screens.render(fb, FACES[face], 0, view)
    png(os.path.join(ROOT, "tools", "out", name + ".png"), fb.px)
    if name in mocks:
        m = mocks[name]
        diff = sum(fb.px[y][x] != (m[y] >> (127 - x) & 1) for y in range(64) for x in range(128))
        worst = max(worst, diff)
        print("%-14s %4d px differ from the mockup" % (name, diff))
    else:
        print("%-14s rendered (no mockup bits)" % name)
print("worst diff:", worst)
