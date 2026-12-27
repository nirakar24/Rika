# PC -> Rika over USB serial: one text line per message, read without blocking.
#   T <y> <mo> <d> <h> <mi> <s> <weekday 0=Mon>   set the clock (local time)
#   E pass|fail [source]                            a build/test/run finished; source "claude" = Claude Code ran it
#   S <text>                                        say something (testing, future AI)
#   M <cpu%> <ram%> <disk%> <temp C|->              system metrics from the Rika Agent (every ~2 s)
#   P play|pause <pos s> <len s> <title>TAB<artist>  now playing (Windows media controls), on change + every 5 s
#   P none                                          nothing is playing
# Rika -> PC (only read by the Rika Agent):
#   K play|next|prev                                music control from the knob
#   R key=value ...                                 every setting (prefs.py), on change and when asked
# PC -> Rika, settings (from the Rika Agent's window; prefs.py validates every key and value):
#   C key=value ...                                 change settings (several C lines may follow each other)
#   Q                                               "send me your settings" (Rika answers with an R line)
import sys
import select

MAX_LINE = 120


def send(line):
    sys.stdout.write(line + "\n")


class Link:
    def __init__(self):
        self.p = select.poll()
        self.p.register(sys.stdin, select.POLLIN)
        self.buf = ""

    def poll(self):
        msgs = []
        while self.p.poll(0):
            c = sys.stdin.read(1)
            if c in "\r\n":
                if self.buf:
                    m = parse(self.buf)
                    if m:
                        msgs.append(m)
                self.buf = ""
            elif len(self.buf) < MAX_LINE:
                self.buf += c
        return msgs


def parse(line):
    parts = line.strip().split(" ", 1)
    cmd, rest = parts[0], parts[1] if len(parts) > 1 else ""
    try:
        if cmd == "T":
            f = [int(v) for v in rest.split()]
            if len(f) == 7:
                return ("time", f)
        elif cmd == "E" and rest.split()[0] in ("pass", "fail"):
            words = rest.split()
            return ("build", words[0] == "pass", words[1] if len(words) > 1 else "")
        elif cmd == "S" and rest:
            return ("say", rest)
        elif cmd == "P":
            if rest == "none":
                return ("music", None)
            state, pos, dur, rest = rest.split(" ", 3)
            title, _, artist = rest.partition("\t")
            return ("music", (state == "play", int(pos), int(dur), title.strip(), artist.strip()))
        elif cmd == "C":
            kv = {}
            for pair in rest.split():
                k, _, v = pair.partition("=")
                if k and v:
                    kv[k] = v
            if kv:
                return ("config", kv)
        elif cmd == "Q" and not rest:
            return ("query",)
        elif cmd == "M":
            f = rest.split()
            if len(f) == 4:
                return ("metrics", tuple(int(v) for v in f[:3]) + (None if f[3] == "-" else int(f[3]),))
    except (ValueError, IndexError):
        pass
    return None


if __name__ == "__main__":
    assert parse("M 42 63 72 61") == ("metrics", (42, 63, 72, 61))
    assert parse("M 5 90 94 -") == ("metrics", (5, 90, 94, None))
    assert parse("M 5 x 94 -") is None and parse("M 1 2") is None
    assert parse("E pass claude") == ("build", True, "claude") and parse("T 2026 12 2 1 2 3 2")[0] == "time"
    assert parse("P play 61 200 Blinding Lights\tThe Weeknd") == ("music", (True, 61, 200, "Blinding Lights", "The Weeknd"))
    assert parse("P pause 0 0 Some video\t") == ("music", (False, 0, 0, "Some video", ""))
    assert parse("P none") == ("music", None) and parse("P play x") is None
    assert parse("C temp=90 temp_s=5 b_claude=0") == ("config", {"temp": "90", "temp_s": "5", "b_claude": "0"})
    assert parse("C junk") is None and parse("C") is None and parse("Q") == ("query",) and parse("Q x") is None
    print("link ok")
