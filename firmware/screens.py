# Rika's screens, ported 1:1 from the approved mockups in art/ui.px.js (128x64, no outer frame).
# render(fb, face_fb, bob, view): view is a plain tuple-based description, so main.py can compare views
# and only redraw when something changed.
#
#   view = (time, pc, muted, body, chip, page)
#     time  "13:29" or "--:--"        pc  bits: 1 PC link, 2 phone (BT)   muted  bool     page  0..5 for the page dots
#     Portrait pages (Rika on the left, a content column on the right), body:
#           ("bubble", lines, more) | ("date", "01", "Mon", "Dec") | ("today", sessions, "1h15m")
#           | ("build", ok, "2 min ago") | ("timer", label, "24:37", permille) | ("focus_idle", "25:00")
#           | ("notify", ok, source) | ("phone", app, title, body) | ("call", name, number) | ("alert", icon, l1, l2) | ("sleep", lines)
#           | ("sys", ((label, pct, "42%"), x3)) | ("music_card", title, artist, playing, permille)
#     Full-width pages (one purpose, no portrait; page name top-left), body:
#           ("music", title, artist, playing, permille|None, "1:24", "3:20", skip)
#           | ("system", ((icon, label, pct, "42%"), x4)) | ("stats", sessions, focus, code, builds)
#           | ("settings", sel|-1, values, top)     (7 rows, 5 visible from `top`)
#           | ("play", "1240", "380", form)         (Bug Hunt while you're not playing: best, last score)
#     Whole-display screens (no header): ("boot_power", permille) | ("boot_init", ((label, value), x4))
#           | ("form", (face, face, face), pick, current) | ("game", game, frame)   (game.BugHunt draws)
#           | ("eyes",)    (Eyes Form's Home: the face is the whole display)
#     face  a 64x64 FrameBuffer (Girl / Curse) or an Eyes frame name ("happy@l"), drawn by eyes.py
#     Portrait page, Settings > Animation studio: ("studio", "4/22", name, kind)
#     chip  (icon, LABEL, inverted) or None
import gfx
import eyes
import game

W, H = 128, 64
RX = 54                     # content column x 54..126
RW = W - 2 - RX             # 72
BUBBLE_TEXT_W = RW - 4 - 8          # = the mockup's wrap width
SLEEP_TEXT_W = RW - 14
FULL = {"music": ("note", "Music"), "play": ("game", "Play"), "system": ("cpu", "System"), "stats": ("bars", "Today"),
        "settings": ("gear", "Settings")}
SETTINGS = (("disp", "Brightness"), ("snd", "Sound"), ("timer", "Focus length"), ("form", "Form"),
            ("studio", "Animation studio"), ("info", "About Rika"),
            ("power", "Power off"), ("back", "Back"))
ROWS_VISIBLE = 5
NOHEAD = ("boot_power", "boot_init", "form", "game", "eyes")
FORM_LABELS = ("Girl", "Curse", "Eyes")
CARD_W = 42                 # the Form chooser: three cards, 43 px apart
PAGES = 7


def _portrait(fb, face, bob):
    if isinstance(face, str):
        eyes.draw(fb, face, 1, 2, 52, 58, bob)
    elif face is not None:
        fb.blit(face, -7, 2 + bob)
    fb.fill_rect(0, 0, 1, H, 0)             # keep the crop: 1 px margin at the left edge,
    fb.fill_rect(0, 0, 53, 2, 0)            # margin above,
    fb.fill_rect(0, 60, 53, 4, 0)           # cut at the shoulders below,
    fb.fill_rect(53, 0, W - 53, H, 0)       # and nothing spills into the content column


def _header(fb, time, pc, muted, page):    # pc: 1 = the PC link is alive, 2 = a phone is connected (bits)
    gfx.text(fb, RX + (16 if pc & 2 else 18), 3, time, 1, True)   # (room for the rune)
    if pc & 2:
        gfx.icon(fb, "bt", 98, 3)
    if pc & 1:
        gfx.icon(fb, "pc", 106, 4)
    gfx.icon(fb, "mute" if muted else "snd", 117, 3)
    for i in range(PAGES):                  # page dots: the current page is a short bar
        x = RX + 6 + i * 10
        if i == page:
            fb.hline(x - 2, 12, 5, 1)
        else:
            fb.pixel(x, 12, 1)


def _tail(fb, x0, y):          # speech-bubble tail pointing left at Rika
    fb.vline(x0, y + 1, 4, 0)
    fb.line(x0, y, x0 - 4, y + 2, 1)
    fb.line(x0 - 4, y + 2, x0, y + 5, 1)


def _bubble(fb, lines, more):
    x0, y0, w, h = RX + 4, 15, RW - 4, 31
    gfx.rbox(fb, x0, y0, w, h)
    _tail(fb, x0, y0 + 8)
    top = y0 + (h - len(lines) * gfx.LINE_H + 1 + 1) // 2
    for i, s in enumerate(lines):
        gfx.text(fb, x0 + 5, top + i * gfx.LINE_H, s)
    if more:
        gfx.tri_down(fb, x0 + w - 9, y0 + h - 6, 5)


def _card(fb):
    gfx.rbox(fb, RX + 4, 15, RW - 4, 31)


def _chip(fb, ic, label, inverted):
    lw = gfx.text_w(label, True)
    x = 124 - lw - 12
    c = 0 if inverted else 1
    if inverted:
        gfx.rbox(fb, x - 3, 49, 126 - x + 2, 13, True)
    gfx.icon(fb, ic, x, 52, c)
    gfx.text(fb, x + 12, 53, label, c, True)


def sys_card(m):
    """Home card rows from metrics (cpu, ram, disk, temp|None): no temperature sensor -> disk instead."""
    third = ("TMP", m[3], "%d°" % m[3]) if m[3] is not None else ("DSK", m[2], "%d%%" % m[2])
    return (("CPU", m[0], "%d%%" % m[0]), ("RAM", m[1], "%d%%" % m[1]), third)


def _pbar(fb, x, y, w, permille):
    gfx.rbox(fb, x, y, w, 5)
    fb.fill_rect(x + 2, y + 1, ((w - 4) * permille + 500) // 1000, 3, 1)


def _body(fb, b):
    kind = b[0]
    if kind == "bubble":
        _bubble(fb, b[1], b[2])
    elif kind == "date":
        _card(fb)
        gfx.big_digits(fb, b[1], RX + 9, 22)
        gfx.text(fb, RX + 38, 22, b[2], 1, True)
        gfx.text(fb, RX + 38, 32, b[3])
    elif kind == "today":
        _card(fb)
        gfx.text(fb, RX + 9, 18, "Today", 1, True)
        gfx.icon(fb, "tomato", RX + 8, 28)
        gfx.text(fb, RX + 22, 30, "%d session%s" % (b[1], "" if b[1] == 1 else "s"))
        gfx.icon(fb, "timer", RX + 9, 37)
        gfx.text(fb, RX + 22, 38, b[2])
    elif kind == "build":
        _card(fb)
        gfx.text(fb, RX + 9, 18, "Last build", 1, True)
        gfx.text(fb, RX + 9, 29, "Passed" if b[1] else "Failed")
        gfx.icon(fb, "check" if b[1] else "cross", RX + 37, 30)
        gfx.text(fb, RX + 9, 38, b[2])
    elif kind == "timer":
        _card(fb)
        gfx.icon(fb, "tomato", RX + 9, 20)
        gfx.text(fb, RX + 26, 18, b[1])
        gfx.text(fb, RX + 26, 27, b[2], 1, True)
        gfx.rbox(fb, RX + 9, 38, RW - 14, 5)
        fb.fill_rect(RX + 11, 39, (RW - 18) * b[3] // 1000, 3, 1)
    elif kind == "notify":
        gfx.icon(fb, "bell", RX + 5, 16)
        gfx.text(fb, RX + 16, 16, "Notifications")
        fb.hline(RX + 4, 25, RW - 4, 1)
        gfx.rbox(fb, RX + 4, 29, RW - 4, 21)
        gfx.text(fb, RX + 8, 33, "Build passed!" if b[1] else "Build failed!")
        gfx.icon(fb, "check" if b[1] else "cross", 117, 34)
        gfx.text(fb, RX + 8, 42, b[2])
    elif kind in ("phone", "call"):                # Android, via Gadgetbridge (phone.py)
        if kind == "phone":                         # ("phone", app, title, body)
            ic, head, l1 = "msg", b[1], b[2]
            w = gfx.wrap(b[3], RW - 12)
            l2 = w[0] if w else ""
            l3 = gfx.fit(w[1] + " " + " ".join(w[2:]), RW - 12) if len(w) > 2 else (w[1] if len(w) > 1 else "")
        else:                                       # ("call", name, number)
            ic, head, l1, l2, l3 = "phone", "Incoming", b[1] or b[2], "Press: answer", "Hold: decline"
        gfx.icon(fb, ic, RX + 5, 16)
        gfx.text(fb, RX + 16, 16, gfx.fit(head, 124 - RX - 16))
        fb.hline(RX + 4, 25, RW - 4, 1)
        gfx.rbox(fb, RX + 4, 29, RW - 4, 30)
        gfx.text(fb, RX + 8, 33, gfx.fit(l1, RW - 12, True), 1, True)
        gfx.text(fb, RX + 8, 42, l2)
        gfx.text(fb, RX + 8, 51, l3)
    elif kind == "sleep":
        gfx.rbox(fb, RX + 4, 15, RW - 4, 39)
        _tail(fb, RX + 4, 23)
        gfx.icon(fb, "moon", RX + 8, 18)
        gfx.text(fb, RX + 22, 18, "Sleeping...")
        for i, s in enumerate(b[1][:3]):
            gfx.text(fb, RX + 9, 28 + i * 8, s)
    elif kind == "focus_idle":
        _card(fb)
        gfx.icon(fb, "tomato", RX + 9, 20)
        gfx.text(fb, RX + 26, 18, "Focus")
        gfx.text(fb, RX + 26, 27, b[1], 1, True)
        gfx.text(fb, RX + 9, 37, "Press to go")
    elif kind == "music_card":
        _card(fb)
        gfx.icon(fb, "note", RX + 9, 19)
        gfx.text(fb, RX + 20, 18, gfx.fit(b[1], 121 - RX - 20, True), 1, True)
        gfx.text(fb, RX + 9, 28, gfx.fit(b[2], 121 - RX - 9))
        gfx.icon(fb, "play" if b[3] else "pause", RX + 9, 37)
        if b[4] is not None:
            _pbar(fb, RX + 16, 38, 121 - RX - 16, b[4])
    elif kind == "sys":
        _card(fb)
        for i, (label, pct, val) in enumerate(b[1]):
            y = 18 + i * 9
            gfx.text(fb, RX + 8, y, label)
            fb.rect(RX + 26, y, 26, 5, 1)
            fb.fill_rect(RX + 27, y + 1, (24 * min(pct, 100) + 50) // 100, 3, 1)
            gfx.text(fb, 124 - gfx.text_w(val), y, val)
    elif kind == "studio":
        _, count, name, what = b
        gfx.text(fb, RX + 5, 16, "Studio", 1, True)
        gfx.text(fb, 124 - gfx.text_w(count), 16, count)
        fb.hline(RX + 4, 25, RW - 4, 1)
        gfx.rbox(fb, RX + 4, 29, RW - 4, 21)
        gfx.text(fb, RX + 8, 33, name, 1, True)
        gfx.text(fb, RX + 8, 42, what)
        if what == "Expression":            # stills show as soon as you turn to them: nothing to play
            gfx.text(fb, RX + 6, 53, "Turn for more")
        else:
            gfx.icon(fb, "play", RX + 6, 53)
            gfx.text(fb, RX + 13, 53, "Press to play")
    elif kind == "alert":
        gfx.icon(fb, "warn", RX + 5, 15)
        gfx.text(fb, RX + 16, 16, "Heads up", 1, True)
        fb.hline(RX + 4, 25, RW - 4, 1)
        gfx.rbox(fb, RX + 4, 29, RW - 4, 21)
        gfx.icon(fb, b[1], RX + 8, 33)
        gfx.text(fb, RX + 19, 33, b[2])
        gfx.text(fb, RX + 8, 42, b[3])


def _lit(fb, ic, x, y, on):                 # a transport button; lit = inverted pill (skip mode)
    if on:
        gfx.rbox(fb, x - 2, y - 2, 11, 9, True)
    gfx.icon(fb, ic, x, y, 0 if on else 1)


def _full(fb, b):
    kind = b[0]
    if kind == "music":
        _, title, artist, playing, permille, pos, dur, skip = b
        gfx.text(fb, 4, 18, gfx.fit(title, 120, True), 1, True)
        gfx.text(fb, 4, 28, gfx.fit(artist, 120))
        if permille is not None:
            _pbar(fb, 4, 40, 120, permille)
            gfx.text(fb, 4, 52, pos)
            gfx.text(fb, 124 - gfx.text_w(dur), 52, dur)
        _lit(fb, "prev", 46, 53, skip)
        gfx.icon(fb, "pause" if playing else "play", 62 if playing else 63, 52)
        _lit(fb, "next", 76, 53, skip)
    elif kind == "system":
        for i, (ic, label, pct, val) in enumerate(b[1]):
            y = 17 + i * 11
            gfx.icon(fb, ic, 3, y)
            gfx.text(fb, 14, y + 1, label)
            fb.rect(42, y + 1, 56, 5, 1)
            fb.fill_rect(43, y + 2, (54 * min(pct, 100) + 50) // 100, 3, 1)
            gfx.text(fb, 124 - gfx.text_w(val), y + 1, val)
    elif kind == "stats":
        _, sessions, focus, code, builds = b
        gfx.big_digits(fb, "%02d" % min(sessions, 99), 6, 20)
        gfx.text(fb, 6, 42, "sessions")
        for ic, label, val, y, iy in (("pc", "Focus", focus, 22, 22), ("keys", "Code", code, 34, 34),
                                       ("check", "Builds", str(builds), 46, 47)):
            gfx.icon(fb, ic, 52, iy)
            gfx.text(fb, 64, y, label)
            gfx.text(fb, 124 - gfx.text_w(val), y, val)
    elif kind == "play":                    # a still from the game, then best / last score
        _, best, last, form = b
        gfx.icon(fb, "gring", 19, 27)
        game.face_icon(fb, form, 0, 22, 30)
        fb.line(39, 31, 43, 29, 1)
        fb.hline(48, 26, 2, 1)
        for ic, x, y in (("gbug_a", 5, 16), ("gbug_b", 49, 43), ("gbug_a", 8, 49), ("gbug_b", 46, 13)):
            gfx.icon(fb, ic, x, y)
        gfx.text(fb, 66, 17, "Bug Hunt", 1, True)
        for label, val, y in (("Best", best, 29), ("Last", last, 38)):
            gfx.text(fb, 66, y, label)
            gfx.text(fb, 124 - gfx.text_w(val), y, val)
        gfx.icon(fb, "play", 66, 53)
        gfx.text(fb, 72, 53, "Press to go")
    elif kind == "settings":
        _, sel, values, top = b
        rows = list(zip(SETTINGS, values))
        for j, ((ic, label), val) in enumerate(rows[top:top + ROWS_VISIBLE]):
            i, y = top + j, 16 + j * 9
            c = 0 if i == sel else 1
            if i == sel:
                gfx.rbox(fb, 2, y - 1, 124, 9, True)
            gfx.icon(fb, ic, 6, y, c)
            gfx.text(fb, 17, y + 1, label, c, i == sel)
            if val:
                gfx.text(fb, 121 - gfx.text_w(val), y + 1, val, c)
        if top > 0:                                         # more above / below
            fb.hline(123, 14, 3, 1)
            fb.pixel(124, 13, 1)
        if top + ROWS_VISIBLE < len(rows):
            fb.hline(123, 61, 3, 1)
            fb.pixel(124, 62, 1)


def list_top(top, sel):
    """Keep the selected Settings row inside the 5 visible ones."""
    if sel is None or sel < 0:
        return top
    return sel if sel < top else sel - ROWS_VISIBLE + 1 if sel >= top + ROWS_VISIBLE else top


def _boot_line(fb, y, label, value, bold=False):
    gfx.tri_right(fb, 4, y)
    gfx.text(fb, 10, y, label, 1, bold)
    if value:
        vw = gfx.text_w(value)
        for x in range(12 + gfx.text_w(label) + 3, 124 - vw - 3, 2):   # leader dots
            fb.pixel(x, y + 5, 1)
        gfx.text(fb, 124 - vw, y, value)


def _form_cards(fb, faces, pick, current):
    """Each form's face in its own card (the middle of the portrait, as on Home), the frame, the name pill, and a
    check on the current form."""
    import framebuf
    tmp = framebuf.FrameBuffer(bytearray(6 * 64), CARD_W, 64, framebuf.MONO_HLSB)   # crops a portrait to its card
    for i, face in enumerate(faces):
        x = i * (CARD_W + 1)
        if isinstance(face, str):
            eyes.draw(fb, face, x + 2, 4, CARD_W - 4, 46)
        elif face is not None:
            tmp.fill(0)
            tmp.blit(face, -13, 1)
            fb.blit(tmp, x, 0)
        fb.fill_rect(x, 0, CARD_W, 2, 0)
        fb.fill_rect(x, 59, CARD_W, 5, 0)
        fb.vline(x, 0, 64, 0)
        fb.vline(x + CARD_W - 1, 0, 64, 0)
        label, selected = FORM_LABELS[i], pick == i
        if selected:
            gfx.rbox(fb, x, 0, CARD_W, 64)
        pw = gfx.text_w(label, True) + 8
        px0 = x + CARD_W // 2 - pw // 2
        fb.fill_rect(px0, 53, pw, 11, 0)        # a dark gap so the pill reads over her art
        gfx.rbox(fb, px0 + 1, 54, pw - 2, 10, selected)
        gfx.text(fb, px0 + 5, 56, label, 0 if selected else 1, True)
        if current == i:
            fb.fill_rect(x + CARD_W - 13, 2, 11, 8, 0)
            gfx.icon(fb, "check", x + CARD_W - 11, 3)


def _nohead(fb, b, face, bob):
    kind = b[0]
    if kind == "eyes":
        eyes.draw(fb, face or "neutral", 0, 0, W, H, bob)
    elif kind == "boot_power":
        for s, y, bold in (("RIKA OS", 10, True), ("Responsive Interactive", 23, False), ("Keepsake Assistant", 32, False)):
            gfx.text(fb, 64 - gfx.text_w(s, bold) // 2, y, s, 1, bold)
        gfx.rbox(fb, 24, 42, 80, 7)
        fb.fill_rect(26, 44, (76 * b[1] + 500) // 1000, 3, 1)
    elif kind == "boot_init":
        for i, (label, value) in enumerate(b[1]):
            _boot_line(fb, 4 + i * 11, label, value)
        _boot_line(fb, 52, "Awakening...", None, True)
    elif kind == "form":
        _form_cards(fb, b[1], b[2], b[3])
    elif kind == "game":
        b[1].draw(fb)


def render(fb, face, bob, view):          # no outer frame: the user preferred the open look
    time, pc, muted, body, chip, page = view
    fb.fill(0)
    if body[0] in NOHEAD:                   # boot and the Form chooser take the whole display
        _nohead(fb, body, face, bob)
        return
    if body[0] in FULL:                     # one purpose, full width: the page's name sits where her head would be
        ic, title = FULL[body[0]]
        gfx.icon(fb, ic, 3, 3)
        gfx.text(fb, 14, 3, title, 1, True)
        _header(fb, time, pc, muted, page)
        _full(fb, body)
    else:
        _portrait(fb, face, bob)
        _header(fb, time, pc, muted, page)
        _body(fb, body)
    if chip:
        _chip(fb, *chip)


def bubble_pages(text):
    """Wrap a line for the bubble and split it into 3-line pages."""
    lines = gfx.wrap(text, BUBBLE_TEXT_W)
    return [tuple(lines[i:i + 3]) for i in range(0, len(lines), 3)] or [("",)]
