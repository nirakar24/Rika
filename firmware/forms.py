# Rika's three forms, as data: the same companion, two looks and personalities. main.py / face.py read this;
# nothing else branches on the form. Pure (no hardware): python firmware/forms.py checks every table against the
# real frame files.
#   frames      the portrait file (rika64 = Girl Form, art/rika.px.js; curse64 = Curse Form, traced from the
#               user's sheet by tools/trace_curse.py; None = Eyes Form, drawn by eyes.py)
#   full        Home is the face alone, over the whole display (Eyes Form): no header, cards or bubble
#   faces       mood expression -> this form's frame (missing = same name)
#   blinks      frames played now and then while showing an expression (Girl Form blinks)
#   loop        frames cycled continuously while showing an expression (Curse Form breathes)
#   glance      every other expression loops glances(face) (Eyes Form: built when needed, to save RAM)
#   change      the transition into a new expression (a blink / a glitch)
#   emerge / dissolve   boot + waking / falling asleep (None = a plain fade)
#   fx          effect name -> this form's effect (None = none); "session" = a focus session done, "vanish" = dozing off
#   events      moments she acts out (a played sequence): "alert" = a system heads-up, "fail_streak" = 3 fails in a row
#   lines       which line book lines.py uses; texts: fixed sentences
#   studio      what the Animation Studio offers: stills, animations (label, frames), effects

MOODS = ("neutral", "happy", "sad", "angry", "surprised", "sleepy", "bored", "smug", "wink", "cool", "thinking",
         "focused", "relaxed")


def seq(prefix, n, ms):
    return tuple(("%s_%d" % (prefix, i), ms) for i in range(n))


GIRL = {
    "name": "Girl", "frames": "rika64", "faces": {},
    "blinks": {"neutral": (("idle_1", 60), ("idle_2", 90), ("idle_1", 60)),
               "focused": (("focusblink_1", 60), ("focusblink_2", 90), ("focusblink_1", 60))},
    "loop": {}, "change": (("idle_1", 50), ("idle_2", 80)), "emerge": None, "dissolve": None,
    "fx": {"session": "sparkle", "vanish": None}, "events": {}, "lines": "girl",
    "texts": {"ready": "Break's over! Press me to focus.", "about": "I'm Rika: Responsive Interactive Keepsake Assistant. Your desk buddy!",
              "sleep": "I'll be here when you're back!", "bye": "Bye! Hold the knob to wake me."},
    "studio": {"stills": MOODS,
               "anims": (("Blink", (("idle_0", 600), ("idle_1", 60), ("idle_2", 90), ("idle_3", 60))),
                         ("Focus blink", (("focusblink_0", 600), ("focusblink_1", 60), ("focusblink_2", 90), ("focusblink_3", 60))),
                         ("Talk", seq("talk", 4, 120) * 3)),
               "effects": ("sparkle", "sweat", "shock", "zzz", "notes")},
}

ROAR = (("roar_0", 140), ("roar_1", 90), ("roar_2", 90), ("roar_3", 90), ("roar_4", 500), ("roar_5", 300))
LUNGE = (("lunge_0", 160), ("lunge_1", 120), ("lunge_2", 70), ("lunge_3", 110), ("lunge_4", 140), ("lunge_5", 260))

CURSE = {
    "name": "Curse", "frames": "curse64",
    "faces": {"happy": "amused", "smug": "amused", "sad": "observing", "angry": "enraged", "surprised": "alert",
              "sleepy": "dormant", "bored": "prowling", "wink": "intrigued", "cool": "aggressive",
              "thinking": "intrigued", "relaxed": "observing"},
    "blinks": {}, "loop": {"neutral": seq("idle", 4, 350), "prowling": seq("prowl", 6, 260)},
    "change": (("glitch_0", 60), ("glitch_1", 80)), "emerge": seq("emerge", 6, 110), "dissolve": seq("dissolve", 6, 130),
    "fx": {"sparkle": "aura", "sweat": "static", "shock": "static", "zzz": None, "session": "burst", "vanish": "smoke"},
    "events": {"alert": ROAR, "fail_streak": LUNGE}, "lines": "curse",
    "texts": {"ready": "Break's over. Press me. Now.", "about": "I am Rika. Responsive Interactive Keepsake Assistant. The other one.",
              "sleep": "Wake me when it's worth it.", "bye": "Fine. Hold the knob to summon me."},
    "studio": {"stills": ("neutral", "focused", "alert", "roar", "aggressive", "enraged", "intrigued", "amused",
                          "observing", "prowling", "glitch", "dormant"),
               "anims": (("Breathe", seq("idle", 4, 350) * 2), ("Glitch", seq("glitch", 2, 120) * 3),
                         ("Emerge", seq("emerge", 6, 110)), ("Dissolve", seq("dissolve", 6, 130)),
                         ("Roar", ROAR), ("Prowl", seq("prowl", 6, 260) * 2), ("Lunge", LUNGE)),
               "effects": ("aura", "burst", "static", "smoke", "notes")},
}



def glances(s):
    """Eyes Form idle: hold, blink, look around, a double blink (one ~12 s cycle)."""
    return ((s, 2200), ("closed", 90), (s, 1600), (s + "@l", 1300), (s, 700), (s + "@r", 1100), (s, 1800),
            ("closed", 90), (s, 140), ("closed", 90), (s, 1400), (s + "@u", 900))


EYES = {
    "name": "Eyes", "frames": None, "full": True, "faces": {}, "blinks": {}, "glance": True,
    "loop": {"sleepy": (("sleepy", 2500), ("half", 400), ("closed", 1200), ("half", 300)),
             "wink": (("wink", 5000),), "surprised": (("surprised", 5000),)},
    "change": (("closed", 70),), "emerge": (("closed", 400), ("half", 200)), "dissolve": (("half", 300), ("closed", 700)),
    "fx": {}, "events": {}, "lines": "girl",
    "texts": GIRL["texts"],
    "studio": {"stills": MOODS + ("half", "closed"),
               "anims": (("Blink", (("neutral", 500), ("closed", 90), ("neutral", 400), ("closed", 90), ("neutral", 600))),
                         ("Look around", glances("neutral")[3:7] * 2),
                         ("Wake up", (("closed", 400), ("half", 200), ("neutral", 800))),
                         ("Fall asleep", (("neutral", 400), ("half", 300), ("closed", 900)))),
               "effects": ("sparkle", "notes")},
}

FORMS = (GIRL, CURSE, EYES)


def face(form, expr):
    return form["faces"].get(expr, expr)


def effect(form, name):
    return form["fx"].get(name, name)


def studio_items(form):
    """[(kind, label, payload)]: kind 'still' (frame), 'anim' (frame sequence) or 'fx' (effect name)."""
    s = form["studio"]
    return ([("still", label(n), n) for n in s["stills"]] +
            [("anim", label, frames) for label, frames in s["anims"]] +
            [("fx", label(n), n) for n in s["effects"]])


def label(name):
    """'roar' -> 'Roar' (MicroPython's str has no capitalize())."""
    return name[:1].upper() + name[1:]


if __name__ == "__main__":   # python firmware/forms.py (from firmware/: reads the frame and effect lists)
    import eyes
    for form in FORMS:
        if form["frames"]:
            names = {l.split()[0] for l in open(form["frames"] + ".txt").read().split("\n") if l}
        else:                                                    # Eyes: every name eyes.py can draw
            names = {n for n in [l for m in MOODS for l, _ in glances(m)] + list(eyes.SHAPES) if eyes.valid(n)}
        for m in MOODS:                                          # every mood has a face in this form
            assert face(form, m) in names, (form["name"], m)
        frames = [f for seqs in form["blinks"].values() for f, _ in seqs]
        frames += [f for seqs in form["loop"].values() for f, _ in seqs] + [f for f, _ in form["change"]]
        frames += [f for f, _ in (form["emerge"] or ())] + [f for f, _ in (form["dissolve"] or ())]
        frames += list(form["studio"]["stills"]) + [f for _, fs in form["studio"]["anims"] for f, _ in fs]
        frames += [f for seqs in form["events"].values() for f, _ in seqs]
        missing = [f for f in frames if f not in names]
        assert not missing, (form["name"], missing)              # every frame it names exists
        fx = {l.split()[0] for l in open("fx.txt").read().split("\n") if l}
        for n in list(form["studio"]["effects"]) + [v for v in form["fx"].values() if v]:
            assert n in fx, (form["name"], n)
    assert face(CURSE, "happy") == "amused" and face(GIRL, "happy") == "happy" and effect(CURSE, "zzz") is None
    assert glances("happy")[3][0] == "happy@l" and len(FORMS) == 3
    assert label("roar") == "Roar" and len(studio_items(CURSE)) == 12 + 7 + 5
    assert effect(GIRL, "session") == "sparkle" and effect(CURSE, "session") == "burst" and effect(GIRL, "vanish") is None
    print("forms ok")
