# RIKA: runs at power-on. Inputs -> nav (pages) / mood / pomodoro / stats / prefs -> a "view" -> screens.render().
#
# Controls: turn the knob through the pages Home · Focus · Music · System · Today · Settings (nav.py has the
# full table). Press = the page's action, hold = its second action, touch tap = pet / wake / dismiss / back,
# long touch = mute. Everything also works with the knob alone (Settings has a Back row).
#
# Home and Focus show Rika; Music, System, Today and Settings use the full width. A build result or a system
# heads-up brings her back with its card on any page. Turning slides the next page in (anim.py); waking fades
# the screen up, dozing fades it down.
# Home content priority: notification > system heads-up > speech bubble > Pomodoro card > sleep card >
# ambient cards (date / today / last build / system / now playing, rotating every 30 s). The bottom-right chip
# shows the activity state and flashes inverted for 0.6 s when it changes.
# Three forms (forms.py): Girl, Curse and Eyes (big eyes that fill Home), chosen in Settings > Form or the agent's window. Everything that differs
# (portrait frames, how moods look, transitions, effects, lines) comes from the form's table.
# The Play page runs Bug Hunt (game.py); while you play, the knob and touch are the game's and notifications wait.
# Phone (Android): Gadgetbridge forwards notifications and calls over BLE (phone.py); a ringing call: press answers
# (on the phone: Rika has no mic), hold declines, tap just hides the card.
# Settings > Power off: she says bye and goes dark (silent, ignores everything); hold the knob to power her on again.
# Power-on: a short boot (RIKA OS, a real checklist), then she appears (Girl fades in, Curse emerges); any input skips.
# Ctrl-C over USB (mpremote) still stops it for development; any other crash is logged and the board resets.
import gc
import time
import random
import json
import framebuf
from machine import I2C, Pin, RTC, reset
from sh1106 import SH1106
import screens
import gfx
import anim
from face import Portrait, load_frames
from fx import Fx
from game import BugHunt
from controls import Controls
from nav import Nav, FULL
from mood import Mood, build_beep
from pomodoro import Pomodoro
from lines import Talker, LINES, CURSE_LINES
import forms
import eyes
from sound import Sound
from link import Link, send as send_link
from stats import Stats, hm, ago
from prefs import Prefs
from ds1302 import DS1302
from alerts import Alerts
import phone

TICK_MS = 15
PAGE_MIN_MS, PAGE_CHAR_MS = 3500, 90
NOTIFY_MS = 3000
ALERT_MS = 8000
PHONE_MS, CALL_MS, RING_MS = 8000, 45_000, 3000   # a phone notification / a ringing call (until it ends) / ring every
BYE_MS = 2500                       # Settings > Power off: her goodbye line, then the screen goes dark
BLE_AT_MS = 5000                    # start Bluetooth once USB is surely up (activating it blocks ~0.9 s)
BUMP_MS = 120
METRICS_FRESH_MS = 10_000           # the agent sends every 2 s; older than this = agent gone
SLIDE_ALL = tuple(screens.FULL) + ("eyes",)   # screens that slide in whole (no portrait column kept)
MUSIC_FRESH_MS = 15_000             # now-playing is re-sent every ~6 s
AMBIENT_MS = 30_000
CHIP_FLASH_MS = 600
LINK_ALIVE_MS = 40 * 60_000         # the extension syncs the time every 30 min
DRIFT_MS = 300_000                  # OLED burn-in guard: shift the whole image by a pixel every 5 min
DRIFT = ((0, 0), (1, 0), (1, 1), (0, 1))
DIM = 0x04
WEEKDAY = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MONTH = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
BOOT_POWER_MS, BOOT_LINE_MS, BOOT_INIT_MS = 1200, 300, 1500
STUDIO_HOLD_MS = 3_600_000          # a Studio still stays up while it's selected
STUDIO_KIND = {"still": "Expression", "anim": "Animation", "fx": "Effect"}
GAME_SOUNDS = {"kill": "pop", "boss": "boss", "hit": "hurt", "beam": "zap", "burst": "zap", "wave": "wave", "over": "over"}
PORTRAIT_FACE_PAGES = ("home", "focus")


def load_json(name):
    try:
        with open(name) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def save_json(name, obj):
    try:
        with open(name, "w") as f:
            json.dump(obj, f)
    except OSError:
        pass


def mmss(s):
    return "%d:%02d" % (s // 60, s % 60)


def run():
    disp = SH1106(I2C(0, sda=Pin(0), scl=Pin(1), freq=400_000))
    hw = hasattr(disp, "buf")               # real SH1106: draw off-screen, then slide / copy (the PC sim draws directly)
    canvas_buf = bytearray(1024) if hw else None    # (MicroPython's FrameBuffer doesn't expose its buffer)
    canvas = framebuf.FrameBuffer(canvas_buf, 128, 64, framebuf.MONO_VLSB) if hw else disp
    old = bytearray(1024)
    prefs = Prefs(load_json("prefs.json"))
    disp.contrast(prefs.contrast())
    ctl, link, rtc, ds = Controls(), Link(), RTC(), DS1302()
    now, last = 0, time.ticks_ms()          # own monotonic ms counter: never wraps
    mood, talk, snd = Mood(now, random.randint), Talker(random.randint), Sound(prefs.mute)
    pomo = Pomodoro(*prefs.pomo_ms())
    alerts = Alerts(prefs)
    nav = Nav()
    fx = Fx()
    stats = Stats(load_json("stats.json"))
    talk.said["idle"] = (now, -1)           # first idle chatter only after a full cooldown
    st = {
        "clock": False, "last_link": None,
        "speech": None, "notify": None, "after_notify": None,
        "ambient": 0, "ambient_at": 0, "chip": None, "chip_at": -CHIP_FLASH_MS,
        "fails": 0, "last_ok": None, "last_beep": None, "morning": None, "late": None,
        "power": True, "contrast": prefs.contrast(), "drawn": None, "shown": None,
        "metrics": None, "metrics_at": None, "alert": None, "music": None, "music_at": 0,
        "msrc": "pc", "pinfo": ("", "", 0), "pplay": False,     # who owns the music (pc | phone), the phone's track
        "bump_until": 0, "bump_dx": 0, "agent_at": None,
        "boot": 0, "set_top": 0, "chooser": None, "studio": None, "dissolved": False,
        "off": False, "off_at": None,
        "notify_id": None, "call": False, "ring_at": 0, "ble": None, "ble_tried": False,
        "game": None, "last_score": None, "best": (load_json("game.json") or {}).get("best", 0),
    }
    rk = {}                                 # the current form: its table, frames, animator, sleep text

    def use_form(i):
        f = forms.FORMS[i]
        rk.clear()
        gc.collect()                        # free the other form's frames before loading these (~15 KB)
        rk.update(form=f, frames=load_frames(f["frames"]) if f["frames"] else eyes.Names(), portrait=Portrait(f),
                  sleep=tuple(gfx.wrap(f["texts"]["sleep"], screens.SLEEP_TEXT_W)))
        talk.lines = CURSE_LINES if f["lines"] == "curse" else LINES

    use_form(prefs.form)

    t = ds.read()                           # the RTC module keeps time while unplugged
    if t:
        y, mo, d, wd, h, mi, s = t
        rtc.datetime((y, mo, d, wd, h, mi, s, 0))
        st["clock"] = True

    # ------------------------------------------------------------ speech
    def say_text(text, expr="happy"):
        pages = screens.bubble_pages(text)
        ms = max(PAGE_MIN_MS, len(" ".join(pages[0])) * PAGE_CHAR_MS)
        st["speech"] = {"pages": pages, "i": 0, "until": now + ms}
        total = sum(max(PAGE_MIN_MS, len(" ".join(p)) * PAGE_CHAR_MS) for p in pages)
        mood.feel(expr, now, total)

    def say(trigger):
        line = talk.pick(trigger, now)
        if not line:
            return False
        say_text(line[1], line[0])
        return True

    def next_page():
        sp = st["speech"]
        if sp and sp["i"] + 1 < len(sp["pages"]):
            sp["i"] += 1
            sp["until"] = now + max(PAGE_MIN_MS, len(" ".join(sp["pages"][sp["i"]])) * PAGE_CHAR_MS)
            return True
        return False

    def event(trigger, sound, expr):        # sound cue (None = silent) + a line, or at least the expression
        if sound:
            snd.play(sound, now)
        if not say(trigger):
            mood.feel(expr, now)

    def greet(dt):
        if not st["clock"]:
            return
        h, day = dt[4], dt[2]
        if 5 <= h < 11 and st["morning"] != day:
            st["morning"] = day
            say("morning")
        elif 1 <= h < 5 and st["late"] != day:
            st["late"] = day
            say("late")

    def fxp(name):                          # an effect, as this form does it (or not at all)
        n = forms.effect(rk["form"], name)
        if n:
            fx.play(n, now)

    def act_out(event):                     # a moment this form plays out (Curse: roar on an alert, lunge on 3 fails)
        frames = rk["form"]["events"].get(event)
        if frames:
            rk["portrait"].play(frames, now)

    def reveal():                           # she appears: Curse emerges from darkness, Girl fades in
        f = rk["form"]
        if f["emerge"]:
            rk["portrait"].play(f["emerge"], now)
        else:
            st["contrast"] = 0
            disp.contrast(0)
        say("boot")

    def apply_form():                       # prefs.form changed (Form chooser or the agent's window)
        st["chooser"] = st["studio"] = None
        use_form(prefs.form)
        rk["portrait"].play(rk["form"]["change"], now)
        reveal()

    def phone_card(body, ms, nid=None):
        st["notify"], st["notify_id"], st["after_notify"] = (body, now + ms), nid, None
        st["speech"] = None
        mood.poke(now)
        mood.feel("surprised", now, min(ms, ALERT_MS))

    def on_phone(ev):
        k = ev[0]
        if k == "time":                     # Gadgetbridge sends the phone's time on connect
            y, mo, d, h, mi, s, wd = ev[1]
            rtc.datetime((y, mo, d, wd, h, mi, s, 0))
            ds.write(y, mo, d, wd, h, mi, s)
            st["clock"] = True
        elif k == "notify":
            _, nid, app, title, body = ev
            phone_card(("phone", app, title or app, body), PHONE_MS, nid)
            st["call"] = False
            snd.play("ping", now)
        elif k == "notify-":                # read / dismissed on the phone
            if st["notify"] and st["notify_id"] is not None and st["notify_id"] == ev[1]:
                st["notify"] = None
        elif k in ("minfo", "mstate"):      # the phone's music (Gadgetbridge)
            if k == "minfo":
                st["pinfo"] = ev[1:]        # the position comes with the state; keep where we are
                pos = music_pos() if st["msrc"] == "phone" and st["music"] else 0
            else:
                st["pplay"], pos = ev[1], ev[2]
            title, artist, dur = st["pinfo"]
            take_music((st["pplay"], pos, dur, title, artist), "phone")
        elif k == "call":
            if ev[1] == "incoming":
                phone_card(("call", ev[2], ev[3]), CALL_MS)
                st["call"], st["ring_at"] = True, now
                fxp("shock")
            elif st["call"] and ev[1] != "outgoing":    # answered, ended, rejected
                st["notify"], st["call"] = None, False

    def power_off():
        st["off"], st["off_at"], st["call"] = True, None, False
        st["speech"] = st["notify"] = st["alert"] = None
        snd.muted = True

    def power_on():
        st["off"] = False
        st["notify"] = st["alert"] = None   # nothing stale from while she was off
        snd.muted = prefs.mute
        mood.poke(now)
        nav.go(0)
        st["boot"] = now                    # the full start-up: RIKA OS, the checklist, then she appears

    def end_boot():
        st["boot"] = None
        reveal()

    def studio_show(i, play):
        kind, _, payload = st["studio"][i]
        port = rk["portrait"]
        if kind == "still":
            port.play(((payload, STUDIO_HOLD_MS),), now)
        elif not play:
            port.seq, port.forced = [], False
        elif kind == "anim":
            port.play(payload, now)
        else:
            fx.play(payload, now)

    def game_events(evs):
        g = st["game"]
        for e in evs:
            if e in GAME_SOUNDS:
                snd.play(GAME_SOUNDS[e], now)
            if e == "over":
                st["last_score"] = g.score
                if g.best > st["best"]:                 # a new best: keep it across restarts
                    st["best"] = g.best
                    save_json("game.json", {"best": g.best})
            elif e == "quit":
                if g.state != "over":           # quit from the pause: that score counts as the last one
                    st["last_score"] = g.score
                st["game"], nav.sub = None, None

    def save_prefs():
        save_json("prefs.json", prefs.to_json())

    def phone_up():
        return st["ble"] is not None and st["ble"].connected()

    def music():                            # (playing, pos s, len s, title, artist) while fresh, else None
        if st["music"] and (now - st["music_at"] < MUSIC_FRESH_MS or st["msrc"] == "phone" and phone_up()):
            return st["music"]              # the phone only reports changes: it stays fresh while connected
        return None

    def take_music(m, src):                 # laptop or phone reports what's playing; the one playing now owns it
        if not prefs.on("music_on"):
            st["music"] = None
            return
        cur = music()
        if src != st["msrc"] and cur and not (m and m[0]):
            return                          # the other device has the music: a paused or empty report can't take it
        prev = cur if src == st["msrc"] else None
        st["music"], st["music_at"], st["msrc"] = m, now, src
        if m and m[0] and prev and prev[3] != m[3]:
            mood.feel("wink", now, 2000)    # a new song: she noticed
            fxp("notes")

    def music_pos():                        # seconds into the track now (the agent's position + time since)
        playing, pos, dur = st["music"][:3]
        if playing:
            pos += (now - st["music_at"]) // 1000
        return min(pos, dur) if dur else pos

    def music_bar(m):
        dur = m[2]
        return (music_pos() * 64 // dur) * 1000 // 64 if dur else None     # 64 steps: redraw ~1 px at a time

    def agent():                            # the Rika Agent is connected (and reading what Rika prints)
        return st["agent_at"] is not None and now - st["agent_at"] < METRICS_FRESH_MS

    def report():                           # settings back to the agent's window (only if someone is reading)
        if agent():
            send_link(prefs.report())

    def metrics():                          # latest (cpu, ram, disk, temp) if the agent is streaming, else None
        if st["metrics_at"] is not None and now - st["metrics_at"] < METRICS_FRESH_MS:
            return st["metrics"]
        return None

    def toggle_mute():
        prefs.mute = not prefs.mute
        snd.muted = prefs.mute
        save_prefs()
        report()
        say("mute" if prefs.mute else "unmute")
        snd.play("unmute", now)

    def pomo_event(ev):
        if ev == "focus_start":
            event("focus_start", "focus_start", "cool")
        elif ev == "pause":
            mood.feel("bored", now, 2000)
        elif ev == "resume":
            mood.feel("cool", now, 2000)

    # ------------------------------------------------------------ input
    def handle_input(kind, arg, dt):
        if st["off"]:                       # powered off: only a hold brings her back
            if kind == "long":
                power_on()
            return
        st["off_at"] = None                 # touched during her goodbye: she stays on
        if st["boot"] is not None:          # any input during the boot skips it
            end_boot()
            return
        r = mood.input("pet" if kind == "tap" else "nav", now)
        if r == "woke":                     # asleep: the first touch only wakes her
            say("wake")
            return
        greet(dt)
        if kind == "turn" and nav.name == "home" and next_page():
            return                          # turning on Home first pages through a long line
        card = "call" if st["call"] and st["notify"] else bool(st["notify"] or st["alert"])
        for act in nav.handle(kind, arg, now, card=card, pomo=pomo.state):
            a = act[0]
            if a == "page":
                if act[2] not in (0, 1):    # leaving for a full-width page: she stops talking
                    st["speech"] = None
            elif a == "bump":
                st["bump_until"], st["bump_dx"] = now + BUMP_MS, (-2 if kind == "turn" and arg > 0 else 2)
            elif a == "dismiss":
                st["notify"] = st["alert"] = None
                st["call"] = False
            elif a in ("answer", "decline"):    # the phone picks up / rejects (Gadgetbridge)
                if st["ble"]:
                    st["ble"].send('{"t":"call","n":"%s"}' % ("ACCEPT" if a == "answer" else "REJECT"))
                st["notify"], st["call"] = None, False
            elif a == "pet":
                fxp("sparkle")
                if r == "pet":              # 5 pets in a row: her big happy moment
                    say("pet")
            elif a == "chat":
                if mood.input("pet", now) == "pet":
                    say("pet")
                else:
                    say("chat")
            elif a == "mute":
                toggle_mute()
            elif a == "pomo_press":
                pomo_event(pomo.press(now))
            elif a == "pomo_length":
                prefs.next_pomo()
                pomo.set_lengths(*prefs.pomo_ms())
                save_prefs()
                report()
                mood.feel("wink", now, 1500)
            elif a == "pomo_cancel":
                if pomo.cancel(now):
                    say("cancel")
            elif a == "music":
                m = music()
                if phone_up() and (st["msrc"] == "phone" or not agent()):
                    cmd = {"next": "next", "prev": "previous"}.get(act[1]) or ("pause" if m and m[0] else "play")
                    st["ble"].send('{"t":"music","n":"%s"}' % cmd)
                elif agent():               # the agent is connected and reading K lines
                    send_link("K " + act[1])
                else:
                    m = None
                if act[1] == "play" and m:
                    st["music"] = (not m[0], music_pos()) + m[2:]   # show it right away; the player confirms
                    st["music_at"] = now
            elif a == "set":
                what = prefs.activate(act[1], pomo_idle=pomo.state == "idle")
                if what == "bright":
                    st["contrast"] = None   # re-apply (fades to the new level)
                elif what == "mute":
                    snd.muted = prefs.mute
                    if not prefs.mute:
                        snd.play("unmute", now)
                elif what == "pomo":
                    pomo.set_lengths(*prefs.pomo_ms())
                elif what == "power":
                    if pomo.active():
                        pomo.cancel(now)
                    st["game"] = None
                    nav.go(0)
                    say_text(rk["form"]["texts"]["bye"], "happy")
                    st["off_at"] = now + BYE_MS
                elif what == "about":
                    nav.go(0)
                    say_text(rk["form"]["texts"]["about"], "happy")
                elif what == "form":        # the chooser: every form's face, side by side
                    st["chooser"] = (load_frames("rika64", ("neutral",)).get("neutral"),
                                     load_frames("curse64", ("neutral",)).get("neutral"), "neutral")
                    nav.open_sub("form", pick=prefs.form, count=len(forms.FORMS))
                elif what == "studio":
                    st["studio"] = forms.studio_items(rk["form"])
                    nav.open_sub("studio", count=len(st["studio"]))
                    studio_show(0, False)
                if what in ("bright", "mute", "pomo"):
                    save_prefs()
                    report()
            elif a == "game_start":
                st["game"] = BugHunt(random.random, prefs.form, st["best"])
            elif a == "game_input":
                if st["game"]:
                    game_events(st["game"].input(act[1], act[2]))
            elif a == "look" and nav.sub == "studio":
                studio_show(act[1], False)
            elif a == "studio_play":
                studio_show(act[1], True)
            elif a == "form_pick":
                st["chooser"] = None
                if act[1] != prefs.form:
                    nav.go(0)               # she makes her entrance on Home
                    prefs.form = act[1]
                    save_prefs()
                    report()
                    apply_form()
            elif a == "sub_off":
                st["chooser"] = st["studio"] = None
                rk["portrait"].seq, rk["portrait"].forced = [], False

    # ------------------------------------------------------------ view
    def chip_for(base):
        if pomo.state == "focus":
            return ("timer", "PAUSED" if pomo.paused else "POMODORO")
        if pomo.state == "break":
            return ("leaf", "BREAK")
        if pomo.state == "ready":
            return ("timer", "READY")
        if base == "sleepy":
            return None
        if stats.working(now):
            return ("keys", "WORKING")
        return ("cup", "IDLE")

    def ambient_cards(dt):
        cards = []
        if st["clock"]:
            cards.append(("date", "%02d" % dt[2], WEEKDAY[dt[3] % 7], MONTH[(dt[1] - 1) % 12]))
        cards.append(("today", stats.sessions, hm(stats.focus_ms)))
        if stats.last_build:
            ok, when, _ = stats.last_build
            cards.append(("build", ok, ago(now - when)))
        m = metrics()
        if m:
            cards.append(("sys", screens.sys_card(m)))
        m = music()
        if m and m[0]:
            cards.append(("music_card", m[3] or "Unknown", m[4], m[0], music_bar(m)))
        return cards

    def full_body(page):
        if page == "music":
            m, skip = music(), nav.skipping(now)
            if not m:
                return ("music", "Nothing playing", "Play some music!", False, None, "", "", skip)
            bar = music_bar(m)
            return ("music", m[3] or "Unknown", m[4], m[0], bar, mmss(music_pos()), mmss(m[2]), skip)
        if page == "system":
            m = metrics()
            if not m:
                return ("system", tuple((ic, l, 0, "--") for ic, l in (("cpu", "CPU"), ("ram", "RAM"),
                                                                        ("disk", "Disk"), ("temp", "Temp"))))
            t = m[3]
            return ("system", (("cpu", "CPU", m[0], "%d%%" % m[0]), ("ram", "RAM", m[1], "%d%%" % m[1]),
                               ("disk", "Disk", m[2], "%d%%" % m[2]),
                               ("temp", "Temp", t or 0, "--" if t is None else "%d\xb0C" % t)))
        if page == "stats":
            return ("stats", stats.sessions, hm(stats.focus_ms), hm(stats.code_ms), stats.builds)
        if page == "play":
            last = st["last_score"]
            return ("play", str(st["best"]), "--" if last is None else str(last), prefs.form)
        st["set_top"] = 0 if nav.sel is None else screens.list_top(st["set_top"], nav.sel)
        return ("settings", -1 if nav.sel is None else nav.sel, prefs.values(), st["set_top"])

    def build_view(dt, base):
        time_s = "%02d:%02d" % (dt[4], dt[5]) if st["clock"] else "--:--"
        pc = 1 if st["last_link"] is not None and now - st["last_link"] < LINK_ALIVE_MS else 0
        if st["ble"] and st["ble"].connected():
            pc |= 2                         # the header shows a Bluetooth rune while the phone is connected
        head = (time_s, pc, prefs.mute)
        page = nav.name
        if st["boot"] is not None:          # RIKA OS, then a checklist of what's really ready
            t = now - st["boot"]
            if t < BOOT_POWER_MS:
                return head + (("boot_power", t * 1000 // BOOT_POWER_MS), None, 0)
            k = min(4, (t - BOOT_POWER_MS) // BOOT_LINE_MS + 1)
            lines = (("Core", "OK"), ("Personality", rk["form"]["name"]),
                     ("Clock", "OK" if st["clock"] else "waiting"),
                     ("Link (PC)", "OK" if st["last_link"] is not None else "waiting"))
            return head + (("boot_init", lines[:k]), None, 0)
        if nav.sub == "game" and st["game"]:   # playing: the game has the screen (notifications wait)
            return head + (("game", st["game"], st["game"].frame), None, nav.page)
        if st["notify"]:                    # events bring Rika back on any page
            return head + (st["notify"][0], None, nav.page)
        if st["alert"]:
            return head + (("alert",) + st["alert"][:3], None, nav.page)
        if nav.sub == "form" and st["chooser"]:
            return head + (("form", st["chooser"], nav.pick, prefs.form), None, nav.page)
        if nav.sub == "studio" and st["studio"]:
            kind, label, _ = st["studio"][nav.pick]
            body = ("studio", "%d/%d" % (nav.pick + 1, len(st["studio"])), label, STUDIO_KIND[kind])
            return head + (body, None, nav.page)
        if page in FULL:
            return head + (full_body(page), None, nav.page)
        if page == "home" and rk["form"].get("full"):
            return head + (("eyes",), None, nav.page)     # Eyes Form: Home is the face, nothing else
        chip = chip_for(base)
        if st["speech"]:
            sp = st["speech"]
            body = ("bubble", sp["pages"][sp["i"]], sp["i"] + 1 < len(sp["pages"]))
        elif pomo.state in ("focus", "break"):
            rem = pomo.remaining(now)
            label = "Paused" if pomo.paused else ("Focus" if pomo.state == "focus" else "Break")
            secs = (rem + 999) // 1000
            body = ("timer", label, "%02d:%02d" % (secs // 60, secs % 60), 1000 - 1000 * rem // pomo.total)
        elif pomo.state == "ready":
            body = ("bubble", screens.bubble_pages(rk["form"]["texts"]["ready"])[0], False)
        elif page == "focus":
            body = ("focus_idle", "%02d:00" % (prefs.pomo_ms()[0] // 60_000))
        elif base in ("sleepy", "off"):     # (off: while Curse Form dissolves, before the screen sleeps)
            return head + (("sleep", rk["sleep"]), None, nav.page)
        else:
            cards = ambient_cards(dt)
            if now - st["ambient_at"] >= AMBIENT_MS:
                st["ambient"], st["ambient_at"] = st["ambient"] + 1, now
            body = cards[st["ambient"] % len(cards)]
        if chip:
            if chip[1] != st["chip"]:
                st["chip"], st["chip_at"] = chip[1], now
            chip = chip + (now - st["chip_at"] < CHIP_FLASH_MS,)
        return head + (body, chip, nav.page)

    def show(view, face, bob, drift, bump, cur):
        """Draw the view; slide it in if the page (or the layout: an event card over a full page) changed."""
        screens.render(canvas, face, bob, view)
        fx.draw(canvas, cur)
        if not hw:
            disp.show()
            return
        prev, d = st["shown"], 0
        if prev is not None:
            full, was_full = view[3][0] in SLIDE_ALL, prev[3][0] in SLIDE_ALL
            if view[5] != prev[5]:
                d = 1 if view[5] > prev[5] else -1
            elif full != was_full:
                d = -1 if full else 1       # a card slides in from the right, and back out to the left
            if d:
                old[:] = disp.buf
                buf = canvas_buf
                if not full and not was_full:     # Rika on both: keep her and the header, slide the column
                    anim.copy(disp.buf, buf, 0, anim.COLUMN)
                    anim.copy(disp.buf, buf, anim.COLUMN, 128, 0, 2)
                    region = (anim.COLUMN, 128, 2, 8)
                else:
                    region = (0, 128, 0, 8)
                for o in anim.SLIDE:
                    anim.slide(disp.buf, old, buf, o * (region[1] - region[0]) // 128, d, *region)
                    disp.show()
        st["shown"] = view
        disp.buf[:] = canvas_buf
        dx = drift[0] + bump
        if dx or drift[1]:                  # burn-in drift (content stays >= 1 px from the edges) and bumps
            disp.scroll(dx, drift[1])
            if dx > 0:
                disp.fill_rect(0, 0, dx, 64, 0)
            elif dx < 0:
                disp.fill_rect(128 + dx, 0, -dx, 64, 0)
            disp.fill_rect(0, 0, 128, drift[1], 0)
        disp.show()

    # ------------------------------------------------------------ loop
    while True:
        tk = time.ticks_ms()
        dt_ms = time.ticks_diff(tk, last)
        now += dt_ms
        last = tk
        dt = rtc.datetime()
        if st["clock"] and stats.new_day("%04d-%02d-%02d" % (dt[0], dt[1], dt[2])):
            save_json("stats.json", stats.to_json())

        for kind, arg in ctl.poll(now):
            handle_input(kind, arg, dt)
        nav.tick(now)
        if st["boot"] is not None and now - st["boot"] >= BOOT_POWER_MS + BOOT_INIT_MS:
            end_boot()
        if st["game"]:
            if nav.sub != "game":           # left the game (she dozed off: back Home)
                st["game"] = None
            else:
                game_events(st["game"].update(dt_ms))
        if nav.sub is None and (st["chooser"] or st["studio"]):   # left the sub-screen (timeout, page change)
            st["chooser"] = st["studio"] = None
            rk["portrait"].seq, rk["portrait"].forced = [], False

        if not st["ble_tried"] and st["boot"] is None and now >= BLE_AT_MS:
            st["ble_tried"] = True
            try:
                st["ble"] = phone.Ble()
            except Exception as e:          # no radio: everything else still works
                import sys
                sys.print_exception(e)
        if st["ble"]:
            for line in st["ble"].lines():
                try:
                    ev = phone.parse(line)
                except Exception:           # a phone message must never take Rika down (e.g. MemoryError)
                    ev = None
                if ev:
                    on_phone(ev)
            if st["call"] and st["notify"] and now >= st["ring_at"]:
                snd.play("ring", now)
                st["ring_at"] = now + RING_MS

        for msg in link.poll():
            st["last_link"] = now
            if msg[0] == "time":
                y, mo, d, h, mi, s, wd = msg[1]
                rtc.datetime((y, mo, d, wd, h, mi, s, 0))
                ds.write(y, mo, d, wd, h, mi, s)
                st["clock"] = True
            elif msg[0] == "build":
                _, ok, source = msg
                mood.poke(now)
                stats.build(ok, now, source)
                if not prefs.on("b_claude" if source == "claude" else "b_vscode"):
                    continue                # reactions to this source are switched off (still counted)
                beep = build_beep(ok, source, st["last_ok"], st["last_beep"], now)
                st["last_ok"] = ok
                if beep and prefs.on("snd_build"):
                    st["last_beep"] = now
                    snd.play("pass" if ok else "fail", now)
                st["fails"] = 0 if ok else st["fails"] + 1
                trigger = "pass" if ok else ("fail_streak" if st["fails"] % 3 == 0 else "fail")
                mood.feel("happy" if ok else "sad", now, NOTIFY_MS)
                fxp("sparkle" if ok else "sweat")
                st["notify"] = (("notify", ok, "Claude Code" if source == "claude" else "VS Code"), now + NOTIFY_MS)
                st["notify_id"], st["call"] = None, False
                st["after_notify"] = trigger
                st["speech"] = None
                if trigger == "fail_streak":
                    act_out("fail_streak")
            elif msg[0] == "say":
                say_text(msg[1], "happy")
            elif msg[0] == "config":
                changed = prefs.apply(msg[1])
                st["agent_at"] = now
                if changed:
                    save_prefs()
                    if "form" in changed:
                        apply_form()
                    if "bright" in changed:
                        st["contrast"] = None   # fades to the new level
                    if "mute" in changed:
                        snd.muted = prefs.mute
                    if "pomo" in changed:
                        pomo.set_lengths(*prefs.pomo_ms())
                report()                    # the window shows what Rika actually took
            elif msg[0] == "query":
                st["agent_at"] = now
                report()
            elif msg[0] == "music":
                st["agent_at"] = now
                take_music(msg[1], "pc")
            elif msg[0] == "metrics":
                st["agent_at"] = now
                if not prefs.on("stats_on"):
                    st["metrics"] = st["metrics_at"] = None
                    continue
                st["metrics"], st["metrics_at"] = msg[1], now
                a = alerts.check(msg[1], now)
                if a and not st["notify"]:
                    st["alert"] = a + (now + ALERT_MS,)
                    st["speech"] = None
                    mood.poke(now)          # wake her: it's worth a look
                    mood.feel("surprised", now, ALERT_MS)
                    fxp("shock")
                    act_out("alert")
                    if prefs.on("snd_alert"):
                        snd.play("break_end", now)

        # timed content
        if st["alert"] and now >= st["alert"][3]:
            st["alert"] = None
        if st["notify"] and now >= st["notify"][1]:
            st["notify"], st["call"] = None, False
            if st["after_notify"]:
                say(st["after_notify"])
                st["after_notify"] = None
        if st["speech"] and now >= st["speech"]["until"] and not next_page():
            st["speech"] = None

        ev = pomo.tick(now)
        if ev == "focus_end":
            stats.session_done(now)
            save_json("stats.json", stats.to_json())
            event("focus_end", "focus_end", "happy")
            fxp("session")
        elif ev == "break_end":
            event("break_end", "break_end", "thinking")
        m = pomo.milestone(now)
        if m == "halfway":
            mood.feel("wink", now, 2500)
        elif m == "final":
            mood.feel("cool", now, 3000)

        busy = pomo.active()
        stats.tick(now, dt_ms, pomo.state == "focus" and not pomo.paused)
        if stats.should_save(now):
            save_json("stats.json", stats.to_json())
        if (nav.name == "home" and not st["speech"] and not st["notify"] and not st["alert"] and not busy
                and mood.base(now) == "neutral" and not mood.react):
            say("idle")                     # cooldown keeps this to one line per 15 min at most

        if st["off_at"] is not None and now >= st["off_at"]:
            power_off()

        # face (contextual), power, brightness
        base = mood.base(now, busy)
        if base in ("sleepy", "off") and nav.page != 0:
            nav.go(0)                       # dozing off: back to Home, where the sleep card lives
        expr = mood.face(now, busy)
        if st["off"]:
            expr = "off"                    # powered off: fade (Girl) / dissolve (Curse), then the panel goes dark
        if expr == "neutral" and pomo.face():
            expr = pomo.face()
        if expr == "neutral" and nav.name == "focus" and pomo.state in ("idle", "ready"):
            expr = "cool"                   # on the Focus page she's ready to go
        port = rk["portrait"]
        if expr == "off" and st["power"] and rk["form"]["dissolve"] and not st["dissolved"]:
            port.play(rk["form"]["dissolve"], now)      # Curse Form breaks up into darkness first
            fxp("vanish")
            st["dissolved"] = True
        if expr == "off" and port.busy():
            expr = "sleepy"                 # still dissolving: keep drawing her
        if expr == "off":
            if st["power"]:
                if st["contrast"] != 0:     # fade down, then switch the panel off
                    st["contrast"] = anim.toward(st["contrast"] or 0, 0)
                    disp.contrast(st["contrast"])
                else:
                    disp.power(False)
                    st["power"] = False
            snd.tick(now)
            time.sleep_ms(TICK_MS)
            continue
        if not st["power"]:
            disp.contrast(0)
            disp.power(True)
            st["power"], st["drawn"], st["contrast"], st["dissolved"] = True, None, 0, False
            if rk["form"]["emerge"]:
                port.play(rk["form"]["emerge"], now)    # and comes back out of it
        want = DIM if base == "sleepy" else prefs.contrast()
        if want != st["contrast"]:          # fades: a few steps per change
            st["contrast"] = anim.toward(st["contrast"] if st["contrast"] is not None else want, want)
            disp.contrast(st["contrast"])

        frame, bob = port.frame(expr, now)
        view = build_view(dt, base)
        m = music()
        if base == "sleepy":                # mood loops: drifting z's asleep, notes on Home while a song plays
            fx.keep(forms.effect(rk["form"], "zzz"), now)
        elif m and m[0] and nav.name == "home":
            fx.keep("notes", now)
        else:
            fx.keep(None, now)
        kind = view[3][0]                   # effects live by her portrait (not on full or whole-display screens)
        cur = fx.current(now) if kind not in screens.FULL and kind not in screens.NOHEAD else None
        drift = DRIFT[(now // DRIFT_MS) % len(DRIFT)]
        bump = st["bump_dx"] if now < st["bump_until"] else 0
        key = (frame, bob, drift, view, bump, cur)
        if key != st["drawn"]:
            show(view, rk["frames"].get(frame), bob, drift, bump, cur)
            st["drawn"] = key

        snd.tick(now)
        time.sleep_ms(TICK_MS)


try:
    run()
except Exception as e:                       # KeyboardInterrupt is not an Exception: Ctrl-C still stops it
    import sys
    with open("error.txt", "w") as f:
        sys.print_exception(e, f)
    sys.print_exception(e)
    time.sleep(5)
    reset()
