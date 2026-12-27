"""Build the Rika Agent's settings window: agent/ui/settings.src.html -> agent/ui/settings.html, with Rika's own
pixel font + icons (firmware/ui_assets.py), faces (art/out/sprites/*.png, from the pxl build) and both forms' full
bodies (art/girl_ref/fullbody.png, art/curse_ref/fullbody.png; Eyes Form drawn by firmware/eyes.py: the Form picker) embedded, so the
window needs nothing from the internet and always matches her screen.
Run (repo root), after changing the template, the font/icons or the faces:  python tools/build_agent_ui.py
"""
import base64
import io
import json
import os
import sys

from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "firmware"))
from ui_assets import FONT, ICONS  # noqa: E402

FACES = ("neutral", "happy", "sleepy", "thinking")
ICON_NAMES = ("check", "warn", "info", "temp", "ram", "disk", "cpu", "clock", "keys", "pc", "snd", "bell", "note",
              "bars", "disp", "timer")


def data_uri(name):
    with open(os.path.join(ROOT, "art", "out", "sprites", name + ".png"), "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()


def full_body(folder, height=360):
    """The user's full-body art, shrunk for the window (shown at half this height: crisp on high-DPI screens)."""
    im = Image.open(os.path.join(ROOT, "art", folder, "fullbody.png")).convert("L")
    im = im.resize((round(im.width * height / im.height), height), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def eyes_card(scale=4):
    """Eyes Form for the picker: the firmware's own eyes.py drawing (the whole 128x64 display), scaled up."""
    sys.path[:0] = [os.path.join(ROOT, "firmware"), os.path.join(ROOT, "tools")]
    from fbshim import FrameBuffer, MONO_HLSB
    import eyes
    fb = FrameBuffer(bytearray(1024), 128, 64, MONO_HLSB)
    eyes.draw(fb, "neutral", 0, 0, 128, 64)
    im = Image.new("L", (128, 64))
    im.putdata([255 if v else 0 for row in fb.px for v in row])
    buf = io.BytesIO()
    im.resize((128 * scale, 64 * scale), Image.NEAREST).save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


src = open(os.path.join(ROOT, "agent", "ui", "settings.src.html"), encoding="utf-8").read()
faces = {n: data_uri(n) for n in FACES}
font = {ch: [w, list(rows)] for ch, (w, rows) in FONT.items()}
icons = {n: [ICONS[n][0], ICONS[n][1], list(ICONS[n][2])] for n in ICON_NAMES}
out = (src.replace("/*@FONT@*/{}", json.dumps(font, separators=(",", ":"), ensure_ascii=False))
          .replace("/*@ICONS@*/{}", json.dumps(icons, separators=(",", ":")))
          .replace("/*@FACES@*/{}", json.dumps(faces))
          .replace("/*@FULL@*/{}", json.dumps({"girl": full_body("girl_ref"), "curse": full_body("curse_ref"),
                                                  "eyes": eyes_card()}))
          .replace("@FACE_NEUTRAL@", faces["neutral"]))
assert "/*@" not in out and "@FACE_" not in out, "a placeholder was not filled"
with open(os.path.join(ROOT, "agent", "ui", "settings.html"), "w", encoding="utf-8", newline="\n") as f:
    f.write(out)
print("agent/ui/settings.html: %d KB (font %d glyphs, %d icons, %d faces)" % (len(out) // 1024, len(font), len(icons), len(faces)))
