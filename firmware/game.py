# Bug Hunt, Rika's retro game (the Play page). Bugs crawl in from every edge toward Rika at the centre.
#   turn = swing your aim around her (24 steps)   press = fire (3 shots in flight; a shot locks onto a bug
#          within ~22 deg of the aim, since one knob step is 15 deg)
#   hold = charged beam: pierces every bug in its line (recharges for 6 s)
#   tap  = curse burst: clears the screen, once per wave (needs the touch pad; the game works without it)
# Waves get faster and denser; every 5th wave brings a boss beetle (5 hits). A bug that reaches her costs one of
# 3 health pips (clearing a wave heals one). 20 s without input pauses (press = resume, hold = quit). Game over: press = again, hold = leave.
# Pure logic + drawing on any framebuf-like object (gfx + line/pixel/fill_rect), so it's tested on the PC too:
# python firmware/game.py
import math
import gfx
import eyes

W, H = 128, 64
CX, CY = 64, 37                     # Rika, inside her ring
CORE_R = 11                         # a bug touching this ring reaches her
AIMS = 24
SHOT_SPEED, SHOT_GAP, MAX_SHOTS = 110, 220, 3
BEAM_RECHARGE, BEAM_SHOW = 6000, 150
BURST_SHOW = 350
BANNER_MS = 1200
PAUSE_AFTER = 20_000
HIT_R2, BOSS_R2 = 5 * 5, 6 * 6
ASSIST = 0.38                       # rad: shots/beam lock onto the nearest bug this close to the aim
FACES = (("ggirl", "ggirl_hit", "ggirl_joy"), ("gcurse", "gcurse_hit", "gcurse_joy"),
         ("neutral", "surprised", "happy"))     # Eyes Form: eyes.py shapes, not icons
OVER_LINES = (("New record!", "So close!", "Good try!"), ("...A new record.", "Almost. Again.", "Pathetic. Again."),
              ("New record!", "So close!", "Good try!"))


def face_icon(fb, form, i, x, y):
    """The player's 15x15 face: the form's icon, or Eyes Form's eyes."""
    if form == 2:
        eyes.draw(fb, FACES[2][i], x, y, 15, 15)
    else:
        gfx.icon(fb, FACES[form][i], x, y)


def rnd(v):                         # round half away from zero (same as the mockups' Math.round for positives)
    return int(v + 0.5) if v >= 0 else -int(-v + 0.5)


def wave_plan(n):
    """(bugs to spawn, speed px/s, ms between spawns, boss?) for wave n (1-based)."""
    boss = n % 5 == 0
    return (n + 2 if boss else 4 + 2 * n), min(5 + 1.8 * n, 26), max(1900 - 120 * n, 550), boss


class BugHunt:
    def __init__(self, rand, form=0, best=0):
        self.rand, self.form, self.best = rand, form, best
        self.new_game()

    def new_game(self):
        self.wave, self.score, self.hp, self.aim = 1, 0, 3, 18        # aim 18 = straight up
        self.t, self.frame, self.last_input = 0, 0, 0
        self.bugs, self.shots = [], []                                # bug: [x, y, vx, vy, hp, boss]
        self.last_shot, self.beam_ready, self.beam, self.burst = -SHOT_GAP, 0, None, None
        self.face, self.face_until, self.shake_until, self.kills = 0, 0, 0, 0
        self.new_best = False
        self.start_wave()

    def start_wave(self):
        self.to_spawn, self.speed, self.gap, self.boss_due = wave_plan(self.wave)
        self.state, self.state_at, self.next_spawn = "banner", self.t, self.t + BANNER_MS
        self.burst_ready = True

    # ------------------------------------------------------------ input
    def input(self, kind, arg):
        """kind/arg from controls. Returns events for main.py ("quit" = leave the game)."""
        self.last_input = self.t
        if self.state == "over":
            if kind == "press":
                self.new_game()
            elif kind in ("long", "tap"):
                return ["quit"]
            return []
        if self.state == "paused":
            if kind == "press" or kind == "turn":
                self.state = "play"
            elif kind == "long":
                return ["quit"]
            return []
        if kind == "turn":
            self.aim = (self.aim + arg) % AIMS
        elif kind == "press":
            if len(self.shots) < MAX_SHOTS and self.t - self.last_shot >= SHOT_GAP:
                self.last_shot = self.t
                dx, dy = self._assist()
                self.shots.append([CX + dx * 14, CY + dy * 14, dx, dy])
                return ["shot"]
        elif kind == "long" and arg != "touch":
            if self.t >= self.beam_ready:
                self.beam_ready, self.beam = self.t + BEAM_RECHARGE, self.t
                dx, dy = self._assist()
                hit = [b for b in self.bugs if self._on_ray(b, dx, dy)]
                return ["beam"] + self._kill(hit, every=True)
        elif kind == "tap":
            if self.burst_ready and self.bugs:
                self.burst_ready, self.burst = False, self.t
                return ["burst"] + self._kill(list(self.bugs), every=True)
        return []

    def _dir(self):
        a = self.aim * 2 * math.pi / AIMS
        return math.cos(a), math.sin(a)

    def _assist(self):
        """Aim direction, bent onto the bug nearest the aim if one is within ASSIST (bugs head straight for her,
        so pointing at one now still hits it)."""
        dx, dy = self._dir()
        best, bv = ASSIST, None
        for b in self.bugs:
            px, py = b[0] - CX, b[1] - CY
            d = math.sqrt(px * px + py * py) or 1
            off = math.acos(max(-1, min(1, (px * dx + py * dy) / d)))
            if off < best:
                best, bv = off, (px / d, py / d)
        return bv or (dx, dy)

    def _on_ray(self, b, dx, dy):
        px, py = b[0] - CX, b[1] - CY
        along = px * dx + py * dy
        return along > 0 and abs(px * dy - py * dx) < (6 if b[5] else 4)

    def _kill(self, bugs, every=False):
        """Bugs hit; every = beam / burst (a boss takes 2 hits from those). Returns events."""
        ev = []
        for b in bugs:
            b[4] -= 2 if every and b[5] else 1
            if b[4] <= 0 and b in self.bugs:
                self.bugs.remove(b)
                self.score += 60 if b[5] else 10
                self.kills += 1
                ev.append("boss" if b[5] else "kill")
                if b[5] or self.kills % 5 == 0:
                    self.face, self.face_until = 2, self.t + 600
        return ev

    # ------------------------------------------------------------ time
    def update(self, dt):
        """Advance dt ms. Returns events: kill, boss, hit, wave, over, best."""
        self.frame += 1
        if self.state in ("over", "paused"):
            return []
        self.t += dt
        ev = []
        if self.state == "play" and self.t - self.last_input >= PAUSE_AFTER:
            self.state = "paused"
            return []
        if self.state == "banner" and self.t - self.state_at >= BANNER_MS:
            self.state = "play"
        # spawn: from just beyond the screen edge, heading for her
        if self.state == "play" and (self.to_spawn or self.boss_due) and self.t >= self.next_spawn:
            boss = self.boss_due and self.to_spawn <= 1
            a = self.rand() * 2 * math.pi
            x, y = CX + math.cos(a) * 76, CY + math.sin(a) * 44
            d = math.sqrt((CX - x) ** 2 + (CY - y) ** 2)
            v = self.speed * (0.6 if boss else 0.85 + 0.3 * self.rand())
            self.bugs.append([x, y, (CX - x) / d * v, (CY - y) / d * v, 5 if boss else 1, boss])
            if boss:
                self.boss_due = False
            else:
                self.to_spawn -= 1
            self.next_spawn = self.t + self.gap
        s = dt / 1000
        for b in list(self.bugs):
            b[0] += b[2] * s
            b[1] += b[3] * s
            if (b[0] - CX) ** 2 + (b[1] - CY) ** 2 < CORE_R * CORE_R:     # she's been bitten
                self.bugs.remove(b)
                self.hp -= 1
                self.face, self.face_until, self.shake_until = 1, self.t + 700, self.t + 300
                ev.append("hit")
                if self.hp <= 0:
                    self.state = "over"
                    if self.score > self.best:
                        self.best, self.new_best = self.score, True
                        ev.append("best")
                    ev.append("over")
                    return ev
        for sh in list(self.shots):
            sh[0] += sh[2] * SHOT_SPEED * s
            sh[1] += sh[3] * SHOT_SPEED * s
            if not (-2 < sh[0] < W + 2 and -2 < sh[1] < H + 2):
                self.shots.remove(sh)
                continue
            for b in self.bugs:
                if (sh[0] - b[0]) ** 2 + (sh[1] - b[1]) ** 2 < (BOSS_R2 if b[5] else HIT_R2):
                    self.shots.remove(sh)
                    ev += self._kill([b])
                    break
        if self.state == "play" and not self.to_spawn and not self.boss_due and not self.bugs:
            self.score += 25 * self.wave
            self.hp = min(3, self.hp + 1)
            self.wave += 1
            self.face, self.face_until = 2, self.t + 900
            self.start_wave()
            ev.append("wave")
        return ev

    # ------------------------------------------------------------ drawing
    def draw(self, fb):
        fb.fill(0)
        ox = (1 if (self.t // 40) % 2 else -1) if self.t < self.shake_until else 0
        cx = CX + ox
        gfx.text(fb, 1, 1, "WAVE %d" % self.wave)                    # (regular weight: a bold W reads as N)
        score = str(self.score)
        gfx.text(fb, 127 - gfx.text_w(score, True), 1, score, 1, True)
        for i in range(3):                                            # health: plain pips (no hearts)
            if i < self.hp:
                fb.fill_rect(2 + i * 5, 59, 3, 3, 1)
            else:
                fb.rect(2 + i * 5, 59, 3, 3, 1)
        ready = self.t >= self.beam_ready                             # beam charge
        fb.rect(110, 59, 16, 3, 1)
        fill = 14 if ready else 14 - 14 * (self.beam_ready - self.t) // BEAM_RECHARGE
        fb.fill_rect(111, 60, fill, 1, 1)
        if self.burst_ready:                                         # a burst is still in hand this wave
            fb.pixel(106, 60, 1)
        gfx.icon(fb, "gring", cx - 10, CY - 10)
        face = self.face if self.t < self.face_until else 0
        face_icon(fb, self.form, face, cx - 7, CY - 7)
        dx, dy = self._dir()                                         # aim: a short barrel and a sight dot
        fb.line(rnd(cx + dx * 12), rnd(CY + dy * 12), rnd(cx + dx * 16), rnd(CY + dy * 16), 1)
        fb.pixel(rnd(cx + dx * 20), rnd(CY + dy * 20), 1)
        for sh in self.shots:
            fb.fill_rect(rnd(sh[0]) - 1, rnd(sh[1]) - 1, 2, 2, 1)
        legs = (self.t // 200) % 2
        for b in self.bugs:
            if b[5]:
                gfx.icon(fb, "gboss_b" if legs else "gboss_a", rnd(b[0]) - 4 + ox, rnd(b[1]) - 4)
            else:
                gfx.icon(fb, "gbug_b" if legs else "gbug_a", rnd(b[0]) - 3 + ox, rnd(b[1]) - 3)
        if self.beam is not None and self.t - self.beam < BEAM_SHOW:
            for k in (-1, 0, 1):
                fb.line(rnd(cx + dx * 12 - dy * k * 0.5), rnd(CY + dy * 12 + dx * k * 0.5),
                        rnd(cx + dx * 150 - dy * k * 0.5), rnd(CY + dy * 150 + dx * k * 0.5), 1)
        if self.burst is not None and self.t - self.burst < BURST_SHOW:
            r = 12 + (self.t - self.burst) * 90 // BURST_SHOW
            for i in range(48):
                a = i * 2 * math.pi / 48
                fb.pixel(rnd(cx + math.cos(a) * r * 1.6), rnd(CY + math.sin(a) * r), 1)
        if self.state == "banner":
            s = "BOSS WAVE" if self.boss_due else "WAVE %d" % self.wave
            w = gfx.text_w(s)
            fb.fill_rect(64 - w // 2 - 5, 11, w + 10, 13, 0)
            gfx.rbox(fb, 64 - w // 2 - 4, 12, w + 8, 11)
            gfx.text(fb, 64 - w // 2, 15, s)
        elif self.state in ("over", "paused"):
            self._panel(fb)

    def _panel(self, fb):
        fb.fill_rect(6, 9, 116, 54, 0)
        gfx.rbox(fb, 6, 9, 116, 54)
        if self.state == "paused":
            lines = (("Paused", True), ("", False), ("Press: resume", False), ("Hold: quit", False))
        else:
            mood = 0 if self.new_best else 1 if self.score * 2 >= self.best else 2
            lines = ((OVER_LINES[self.form][mood], True), ("Score %d" % self.score, False),
                     ("Best %d" % self.best, False), ("Press: again", False), ("Hold: leave", False))
        for i, (s, bold) in enumerate(lines):
            if s:
                gfx.text(fb, 64 - gfx.text_w(s, bold) // 2, 13 + i * 10, s, 1, bold)


if __name__ == "__main__":   # python firmware/game.py: play a scripted game headless
    import random
    random.seed(4)
    g = BugHunt(random.random, form=1, best=100)
    assert g.state == "banner" and wave_plan(1)[0] == 6 and wave_plan(5)[3]
    ev = []
    for _ in range(80):                                              # the banner, then bugs arrive
        ev += g.update(15)
    assert g.state == "play" and g.bugs == [] or g.state == "play"
    for _ in range(400):
        ev += g.update(15)
    assert g.bugs, "bugs spawned"
    b = g.bugs[0]                                                    # aim at the first bug and shoot it
    ang = math.atan2(b[1] - CY, b[0] - CX) % (2 * math.pi)
    g.aim = (rnd(ang * AIMS / (2 * math.pi)) + 1) % AIMS                # one knob step off: aim assist still hits
    assert g.input("press", "psh") == ["shot"] and g.input("press", "psh") == []     # fire-rate limit
    for _ in range(120):
        ev += g.update(15)
    assert "kill" in ev, ev
    assert g.input("long", "psh")[0] == "beam" and g.input("long", "psh") == []      # the beam recharges
    if g.bugs:
        assert g.input("tap", "touch")[0] == "burst" and not g.bugs and not g.burst_ready
    for _ in range(4000):                                            # stop playing: she gets bitten, game over
        ev += g.update(15)
        g.last_input = g.t                                           # (don't let the idle pause end the test)
        if g.state == "over":
            break
    assert g.state == "over" and "hit" in ev and "over" in ev and g.hp == 0
    assert g.input("long", "psh") == ["quit"]
    g.input("press", "psh")
    assert g.state == "banner" and g.score == 0 and g.hp == 3                       # again
    g.hp = 99                                                        # (survive the wait: we're testing the pause)
    for _ in range(int(PAUSE_AFTER / 15) + 200):
        g.update(15)
    assert g.state == "paused" and g.input("long", "psh") == ["quit"]
    print("game ok")
