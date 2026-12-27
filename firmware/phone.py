# Rika <-> an Android phone over BLE, through Gadgetbridge (free, F-Droid). Rika presents herself as a Bangle.js watch
# (Nordic UART service, name "Bangle.js Rika"), so Gadgetbridge forwards notifications and calls with no custom app.
# Phone -> Rika: text lines, "\x10GB({json})\n" and "\x10setTime(<s>);E.setTimeZone(<h>);..." on connect.
#   Gadgetbridge's JSON is JavaScript-flavoured: \xNN escapes, \v, and atob("<base64>") for some strings.
# Rika -> phone: JSON lines ending "\r\n" (Gadgetbridge drops the char before "\n"), 20-byte BLE packets.
#   {"t":"call","n":"REJECT"} declines the ringing call.
# parse() is pure (tested on the PC: python firmware/phone.py); Ble is the radio side (Pico only).
import json

NAME = "Bangle.js Rika"
_UART = "6E400001-B5A3-F393-E0A9-E50E24DCCA9E"
_TX = "6E400003-B5A3-F393-E0A9-E50E24DCCA9E"      # Rika notifies the phone
_RX = "6E400002-B5A3-F393-E0A9-E50E24DCCA9E"      # the phone writes to Rika
MAX_LINE = 2500                                # bytes; a notification is ~600 at most (GB caps the body at 400)
WANTED = (b'"t":"notify', b'"t":"call"', b"setTime(", b'"t":"musicinfo', b'"t":"musicstate')
SMART = {0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"', 0x2026: "...", 0x2013: "-", 0x2014: "-", 0xA0: " "}


def clean(s, n=200):
    """Text the OLED font can draw: printable ASCII; smart quotes etc. mapped, anything else '?'."""
    out = []
    for c in str(s)[:n]:
        o = ord(c)
        if 32 <= o < 127:
            out.append(c)
        elif o in SMART:
            out.append(SMART[o])
        elif c in "\n\t":
            out.append(" ")
        elif o >= 160:
            out.append("?")
    return "".join(out).strip()


def _b64(s):
    import binascii
    return "".join(chr(b) for b in binascii.a2b_base64(s))


def _to_json(s):
    """Gadgetbridge's JS object literal -> strict JSON (keys are already quoted)."""
    while 'atob("' in s:
        i = s.index('atob("')
        j = s.index('")', i)
        s = s[:i] + json.dumps(_b64(s[i + 6:j])) + s[j + 2:]
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c == "\\" and i + 1 < n:
            e = s[i + 1]
            if e == "x":
                out.append("\\u00" + s[i + 2:i + 4])
                i += 4
                continue
            if e == "v":
                out.append("\\u000b")
            elif e in "01234567":
                j = i + 1
                while j < n and j < i + 4 and s[j] in "01234567":
                    j += 1
                out.append("\\u%04x" % int(s[i + 1:j], 8))
                i = j
                continue
            else:
                out.append(c + e)
            i += 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def civil(t):
    """Seconds since 1970 -> (y, mo, d, h, mi, s, weekday 0=Mon), no time module needed."""
    days, r = divmod(int(t), 86400)
    h, r = divmod(r, 3600)
    mi, s = divmod(r, 60)
    wd = (days + 3) % 7                         # 1970-01-01 was a Thursday
    z = days + 719468                           # Howard Hinnant's days -> civil date
    era = z // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    mo = mp + 3 if mp < 10 else mp - 9
    return (yoe + era * 400 + (mo <= 2), mo, d, h, mi, s, wd)


def _arg(s, key):
    i = s.find(key)
    if i < 0:
        return None
    return s[i + len(key):s.find(")", i)]


def _tz_s(v):
    """Time-zone hours ("5.5", "-3.75") -> seconds, without floats (the Pico's are single precision)."""
    neg = v.startswith("-")
    h, _, f = v.lstrip("+-").partition(".")
    sec = int(h or 0) * 3600 + int((f + "00")[:2]) * 36
    return -sec if neg else sec


def parse(line):
    """One line from the phone -> an event tuple or None:
    ("notify", id, app, title, body) / ("notify-", id) / ("call", cmd, name, number) / ("time", civil tuple) /
    ("minfo", track, artist, dur s) / ("mstate", playing, pos s)."""
    if isinstance(line, (bytes, bytearray)):
        # Gadgetbridge also sends calendars, weather...: skip those unread (RAM), and anything huge
        if len(line) > MAX_LINE or not any(k in line for k in WANTED):
            return None
        try:
            line = line.decode()                # one allocation (ASCII: GB escapes most non-ASCII)
        except UnicodeError:                    # raw ISO-8859-1 bytes (MicroPython has no latin-1 codec)
            line = "".join(chr(b) for b in line)
    s = line.strip().lstrip("\x10").strip()
    if s.startswith("setTime("):
        try:                                    # integers only: a float can't hold 10 digits on the Pico
            t = int(_arg(s, "setTime(").split(".")[0])
            tz = _arg(s, "E.setTimeZone(")
            return ("time", civil(t + (_tz_s(tz) if tz else 0)))
        except (ValueError, AttributeError):
            return None
    if not (s.startswith("GB(") and s.endswith(")")):
        return None
    try:
        o = json.loads(_to_json(s[3:-1]))
    except (ValueError, IndexError):
        return None
    t = o.get("t")
    if t == "notify":
        title = clean(o.get("title") or o.get("sender") or o.get("subject") or "", 80)
        body = clean(o.get("body") or o.get("subject") or "", 200)
        return ("notify", o.get("id"), clean(o.get("src") or "Phone", 40), title, body)
    if t == "notify-":
        return ("notify-", o.get("id"))
    if t == "call":
        return ("call", o.get("cmd", ""), clean(o.get("name") or "", 40), clean(o.get("number") or "", 24))
    if t == "musicinfo":
        return ("minfo", clean(o.get("track") or "", 60), clean(o.get("artist") or "", 40), _int(o.get("dur")))
    if t == "musicstate":
        return ("mstate", o.get("state") == "play", _int(o.get("position")))
    return None


def _int(v):
    try:
        return max(0, int(v or 0))
    except (ValueError, TypeError):
        return 0


class Ble:
    """The radio: advertise as a Bangle.js, collect the phone's lines, send ours. Pico only."""

    def __init__(self, name=NAME):
        import bluetooth
        self.bt = bluetooth
        b = self.b = bluetooth.BLE()
        b.active(True)                          # ~0.9 s: call once the boot has USB up
        b.config(gap_name=name)
        uart = bluetooth.UUID(_UART)
        ((self.tx, self.rx),) = b.gatts_register_services(
            ((uart, ((bluetooth.UUID(_TX), 0x0012), (bluetooth.UUID(_RX), 0x000C))),))   # notify|read, write|write-nr
        b.gatts_set_buffer(self.rx, 512, True)  # append: writes between polls aren't lost
        self.conn, self.buf = None, b""
        self.adv = b"\x02\x01\x06" + bytes((17, 0x07)) + bytes(uart)
        self.resp = bytes((len(name) + 1, 0x09)) + name.encode()
        b.irq(self._irq)
        self._advertise()

    def _advertise(self):
        self.b.gap_advertise(250_000, adv_data=self.adv, resp_data=self.resp)

    def _irq(self, ev, data):
        if ev == 1:                             # phone connected
            self.conn = data[0]
        elif ev == 2:                           # gone: be findable again
            self.conn = None
            self._advertise()
        elif ev == 3:                           # the phone wrote to RX
            self.buf += self.b.gatts_read(self.rx)

    def connected(self):
        return self.conn is not None

    def lines(self):
        out = []
        while b"\n" in self.buf:
            line, _, self.buf = self.buf.partition(b"\n")
            out.append(line)
        if len(self.buf) > MAX_LINE:            # a runaway line: drop it
            self.buf = b""
        return out

    def send(self, text):
        if self.conn is None:
            return
        data = (text + "\r\n").encode()
        for i in range(0, len(data), 20):
            try:
                self.b.gatts_notify(self.conn, self.tx, data[i:i + 20])
            except OSError:
                return


if __name__ == "__main__":   # python firmware/phone.py
    assert civil(0) == (1970, 1, 1, 0, 0, 0, 3)
    assert civil(1796558400) == (2026, 12, 6, 12, 0, 0, 6)                     # a Sunday
    assert parse(b'\x10setTime(1796558400);E.setTimeZone(5.5);(s=>s&&(s.timezone=5.5))()') == \
        ("time", (2026, 12, 6, 17, 30, 0, 6))
    assert _tz_s("5.5") == 19800 and _tz_s("-3.75") == -13500 and _tz_s("1") == 3600 and _tz_s("0.0") == 0
    assert parse(b"\x10setTime(x);") is None
    assert parse(b'\x10GB({"t":"notify","id":7,"src":"WhatsApp","title":"Mom","body":"Did you eat?"})') == \
        ("notify", 7, "WhatsApp", "Mom", "Did you eat?")
    assert parse(b'\x10GB({"t":"notify","id":8,"src":"Gmail","title":"Caf\\xe9 \\u2019ok\\u2019","body":"a\\vb"})') == \
        ("notify", 8, "Gmail", "Caf? 'ok'", "ab")
    assert parse(b'\x10GB({"t":"notify","id":9,"src":"SMS","title":atob("SGk="),"body":""})')[3] == "Hi"
    assert parse(b'\x10GB({"t":"notify-","id":7})') == ("notify-", 7)
    assert parse(b'\x10GB({"t":"call","cmd":"incoming","name":"Mom","number":"+919876543210"})') == \
        ("call", "incoming", "Mom", "+919876543210")
    assert parse(b'\x10GB({"t":"musicinfo","artist":"Daft Punk","album":"D","track":"Veridis Quo","dur":345,"c":-1,"n":-1})') == \
        ("minfo", "Veridis Quo", "Daft Punk", 345)
    assert parse(b'\x10GB({"t":"musicinfo","artist":"x"})') == ("minfo", "", "x", 0)
    assert parse(b'\x10GB({"t":"musicstate","state":"play","position":42,"shuffle":1,"repeat":0})') == ("mstate", True, 42)
    assert parse(b'\x10GB({"t":"musicstate","state":"pause","position":-1})') == ("mstate", False, 0)
    assert parse(b"junk") is None
    assert parse(b'\x10GB({"t":"notify",broken') is None
    assert parse(b'\x10GB({"t":"calendar","x":"' + b"a" * 3000 + b'"})') is None              # not wanted: skipped
    assert parse(b'\x10GB({"t":"notify","id":1,"body":"' + b"a" * 3000 + b'"})') is None      # too big: dropped
    assert parse(b'\x10GB({"t":"notify","id":2,"src":"X","title":"\xb5","body":"b"})')[3] == "?"   # raw latin-1
    print("phone ok")
