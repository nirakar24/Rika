# Minimal SH1106 128x64 I2C driver. The framebuffer is the whole API.
import framebuf

W, H = 128, 64
COL_OFFSET = 2  # SH1106 RAM is 132 wide and the 128-px panel is centred in it


class SH1106(framebuf.FrameBuffer):
    def __init__(self, i2c, addr=0x3C, rotate180=False):
        self.i2c, self.addr = i2c, addr
        self.buf = bytearray(W * H // 8)
        super().__init__(self.buf, W, H, framebuf.MONO_VLSB)
        seg, com = (0xA0, 0xC0) if rotate180 else (0xA1, 0xC8)
        for c in (0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0xAD, 0x8B,
                  seg, com, 0xDA, 0x12, 0x81, 0x80, 0xD9, 0x22, 0xDB, 0x35,
                  0xA4, 0xA6, 0xAF):
            self.cmd(c)

    def cmd(self, c):
        self.i2c.writeto(self.addr, bytes((0x80, c)))

    def contrast(self, v):
        self.cmd(0x81)
        self.cmd(v)

    def power(self, on):
        self.cmd(0xAF if on else 0xAE)

    def show(self):
        mv = memoryview(self.buf)
        for page in range(8):
            self.i2c.writeto(self.addr, bytes((0x00, 0xB0 | page, COL_OFFSET & 0x0F, 0x10 | COL_OFFSET >> 4)))
            self.i2c.writevto(self.addr, (b'\x40', mv[page * W:(page + 1) * W]))
