# DS1302 real-time clock (robu SKU 393305, CR2032 backup): keeps the time while Rika is unplugged.
# 3-wire serial, bit-banged. Pins per WIRING.md; the module is powered from a GPIO (it draws < 1 mA).
# read() returns None if the module is missing, halted, or holds an invalid time, so callers just fall
# back to waiting for the PC's time sync.

def bcd2(b):
    return (b >> 4) * 10 + (b & 0x0F)


def tobcd(n):
    return (n // 10) << 4 | n % 10


def decode(raw):
    """raw = burst bytes [sec, min, hour, date, month, weekday(1-7), year] -> (y, mo, d, wd 0=Mon, h, mi, s) or None."""
    if len(raw) < 7 or raw[0] & 0x80:           # clock-halt bit set: never started / battery died
        return None
    s, mi, h = bcd2(raw[0] & 0x7F), bcd2(raw[1] & 0x7F), bcd2(raw[2] & 0x3F)
    d, mo, wd, y = bcd2(raw[3] & 0x3F), bcd2(raw[4] & 0x1F), raw[5] & 0x07, 2000 + bcd2(raw[6])
    if not (s < 60 and mi < 60 and h < 24 and 1 <= d <= 31 and 1 <= mo <= 12 and 1 <= wd <= 7 and 2025 <= y <= 2099):
        return None
    return (y, mo, d, wd - 1, h, mi, s)


def encode(y, mo, d, wd, h, mi, s):
    return [tobcd(s), tobcd(mi), tobcd(h), tobcd(d), tobcd(mo), wd + 1, tobcd(y - 2000), 0x00]


class DS1302:
    def __init__(self, ce=8, io=9, clk=10, vcc=11):
        from machine import Pin
        import time
        self.Pin = Pin
        Pin(vcc, Pin.OUT, value=1)              # power the module from a GPIO
        self.ce = Pin(ce, Pin.OUT, value=0)
        self.clk = Pin(clk, Pin.OUT, value=0)
        self.io = Pin(io, Pin.IN, Pin.PULL_DOWN)
        time.sleep_ms(5)

    def _write_byte(self, b):
        self.io.init(self.Pin.OUT)
        for i in range(8):
            self.io.value(b >> i & 1)           # LSB first, latched on the rising edge
            self.clk.value(1)
            self.clk.value(0)

    def _read_byte(self):
        self.io.init(self.Pin.IN, self.Pin.PULL_DOWN)
        v = 0
        for i in range(8):
            v |= self.io.value() << i           # valid after the previous falling edge
            self.clk.value(1)
            self.clk.value(0)
        return v

    def _burst(self, cmd, data=None, n=0):
        self.ce.value(1)
        self._write_byte(cmd)
        out = []
        if data is not None:
            for b in data:
                self._write_byte(b)
        else:
            out = [self._read_byte() for _ in range(n)]
        self.ce.value(0)
        return out

    def read(self):
        try:
            return decode(self._burst(0xBF, n=7))
        except Exception:
            return None

    def write(self, y, mo, d, wd, h, mi, s):
        try:
            self._burst(0x8E, [0x00])           # clear write-protect
            self._burst(0xBE, encode(y, mo, d, wd, h, mi, s))
        except Exception:
            pass


if __name__ == "__main__":   # python firmware/ds1302.py (pure parts only)
    t = (2026, 12, 1, 0, 14, 37, 5)
    raw = encode(*t)
    assert decode(raw) == t
    assert decode([0xFF] * 7) is None             # floating / missing module reads all ones
    assert decode([0] * 7) is None                # or all zeros
    assert decode([0x80 | raw[0]] + raw[1:]) is None  # halted clock
    print("ds1302 ok")
