# What Rika says. (expression, text) per trigger. Writing rule: every line fits ONE bubble (3 lines).
# Two sets: LINES for Girl Form, CURSE_LINES for Curse Form (dark humour, teasing; never cute, never romantic).
# Expressions are mood names (happy, smug...); forms.py maps them to each form's faces.
# Quiet by default: per-trigger cooldowns, and she never repeats the line she said last for a trigger.
# Pure logic; times are main.py's monotonic ms.

LINES = {
    "pass": [("happy", "It works! Told you."), ("smug", "Clean run. I'm impressed."),
             ("happy", "Green! P1 pace!"), ("wink", "No errors? Who are you?"),
             ("smug", "Flawless. As expected.")],
    "fail": [("sad", "It broke... again?"), ("angry", "Read the error. Slowly."),
             ("thinking", "Off by one? Bet it is."), ("sad", "Box box! Pit and fix it."),
             ("smug", "Bold of you to run that.")],
    "fail_streak": [("angry", "Three fails. Breathe."), ("surprised", "Want me to curse it?")],
    "focus_start": [("cool", "Focus mode. I'll guard."), ("cool", "Lights out, away we go!")],
    "focus_end": [("happy", "Break! Stretch a bit."), ("happy", "Good work. Drink water!")],
    "break_end": [("thinking", "Back to it? Press me.")],
    "cancel": [("bored", "Giving up already?")],
    "wake": [("surprised", "Huh?! I was resting!"), ("smug", "Oh, you're back.")],
    "morning": [("happy", "Morning! Code time?")],
    "late": [("sleepy", "It's late... sleep?")],
    "idle": [("thinking", "Commit your work yet?"), ("smug", "I'm the Queen of Curses."),
             ("happy", "Rika is watching over you."), ("bored", "Talk to me... turn me?"),
             ("happy", "Hydrate! Doctor's orders.")],
    "pet": [("happy", "Hehe, that tickles!"), ("wink", "Okay okay, I'm awake!"), ("happy", "Thanks, buddy.")],
    "chat": [("happy", "What are we building today?"), ("thinking", "Stuck? Explain it to me."),
             ("wink", "Drink some water, okay?"), ("cool", "You've got this."),
             ("smug", "I saw that typo. Just saying."), ("happy", "Nice to see you!"),
             ("thinking", "Small commits. Trust me."), ("relaxed", "Stretch your shoulders a bit.")],
    "mute": [("bored", "Fine. Silent mode.")],
    "unmute": [("happy", "Sound on!")],
    "boot": [("happy", "Hi! Ready when you are.")],
}
CURSE_LINES = {
    "pass": [("smug", "It runs. Don't get cocky."), ("happy", "Hm. It didn't die."),
             ("smug", "Clean. I'm almost bored."), ("happy", "The code lives. For now.")],
    "fail": [("smug", "Dead again. Delicious."), ("angry", "Read the error, mortal."),
             ("smug", "I'd curse it. You did."), ("thinking", "Off by one. Always is.")],
    "fail_streak": [("angry", "Three corpses. Breathe."), ("surprised", "Shall I eat the bug?")],
    "focus_start": [("cool", "Focus. I'll guard the door."), ("cool", "The hunt begins.")],
    "focus_end": [("happy", "Rest. You earned a sliver."), ("smug", "Survived. Go stretch.")],
    "break_end": [("thinking", "Back. Press me. Now.")],
    "cancel": [("bored", "Fleeing already?")],
    "wake": [("surprised", "Who disturbs me?"), ("smug", "Ah. You returned.")],
    "morning": [("smug", "Morning. Coffee, then code.")],
    "late": [("sleepy", "It's late. Even I rest.")],
    "idle": [("thinking", "Commit. Before it's lost."), ("smug", "I am the curse here."),
             ("bored", "Silence... I'm hungry."), ("thinking", "I'm watching. Always.")],
    "pet": [("happy", "...Fine. Continue."), ("smug", "Bold. Very bold."), ("surprised", "You dare? Hm.")],
    "chat": [("thinking", "What are we breaking?"), ("smug", "Ask. I may answer."),
             ("cool", "Focus. I'm counting."), ("happy", "Water. Your body is weak."),
             ("thinking", "Small commits. Trust me.")],
    "mute": [("bored", "Silence suits me.")],
    "unmute": [("smug", "My voice returns.")],
    "boot": [("smug", "...You called?")],
}
COOLDOWN = {"pass": 120_000, "fail": 60_000, "idle": 900_000, "wake": 300_000}  # ms; others: always


class Talker:
    def __init__(self, randint, lines=LINES):
        self.randint, self.lines = randint, lines
        self.said = {}               # trigger -> (when, index)

    def pick(self, trigger, now):
        opts = self.lines.get(trigger)
        if not opts:
            return None
        when, last = self.said.get(trigger, (None, -1))
        if when is not None and now - when < COOLDOWN.get(trigger, 0):
            return None
        i = self.randint(0, len(opts) - 1)
        if i == last and len(opts) > 1:
            i = (i + 1) % len(opts)
        self.said[trigger] = (now, i)
        return opts[i]


if __name__ == "__main__":   # python firmware/lines.py
    t = Talker(lambda a, b: 0)
    assert t.pick("pass", 0) == LINES["pass"][0]
    assert t.pick("pass", 1000) is None                       # cooldown
    assert t.pick("pass", 130_000) == LINES["pass"][1]        # same random pick -> not repeated
    assert t.pick("focus_end", 0) and t.pick("focus_end", 1)  # no cooldown
    assert t.pick("nope", 0) is None
    from screens import bubble_pages                         # the real pixel-width wrap of the bubble
    for book in (LINES, CURSE_LINES):                         # every line fits a single bubble page
        for trig, opts in book.items():
            for _, line in opts:
                assert len(bubble_pages(line)) == 1, line
    assert set(CURSE_LINES) == set(LINES), set(LINES) ^ set(CURSE_LINES)      # both forms speak in every situation
    assert Talker(lambda a, b: 0, CURSE_LINES).pick("boot", 0)[1] == "...You called?"
    print("lines ok")
