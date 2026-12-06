# MicroPython SSD1306 OLED driver, I2C and SPI interfaces

from micropython import const
import framebuf


# register definitions
SET_CONTRAST = const(0x81)
SET_ENTIRE_ON = const(0xA4)
SET_NORM_INV = const(0xA6)
SET_DISP = const(0xAE)
SET_MEM_ADDR = const(0x20)
SET_COL_ADDR = const(0x21)
SET_PAGE_ADDR = const(0x22)
SET_DISP_START_LINE = const(0x40)
SET_SEG_REMAP = const(0xA0)
SET_MUX_RATIO = const(0xA8)
SET_IREF_SELECT = const(0xAD)
SET_COM_OUT_DIR = const(0xC0)
SET_DISP_OFFSET = const(0xD3)
SET_COM_PIN_CFG = const(0xDA)
SET_DISP_CLK_DIV = const(0xD5)
SET_PRECHARGE = const(0xD9)
SET_VCOM_DESEL = const(0xDB)
SET_CHARGE_PUMP = const(0x8D)


# Subclassing FrameBuffer provides support for graphics primitives
# http://docs.micropython.org/en/latest/pyboard/library/framebuf.html
class SSD1306(framebuf.FrameBuffer):
    def __init__(self, width, height, external_vcc):
        self.width = width
        self.height = height
        self.external_vcc = external_vcc
        self.pages = self.height // 8
        self.buffer = bytearray(self.pages * self.width)
        super().__init__(self.buffer, self.width, self.height, framebuf.MONO_VLSB)
        self.init_display()

    def init_display(self):
        for cmd in (
            SET_DISP,  # display off
            # address setting
            SET_MEM_ADDR,
            0x00,  # horizontal
            # resolution and layout
            SET_DISP_START_LINE,  # start at line 0
            SET_SEG_REMAP | 0x01,  # column addr 127 mapped to SEG0
            SET_MUX_RATIO,
            self.height - 1,
            SET_COM_OUT_DIR | 0x08,  # scan from COM[N] to COM0
            SET_DISP_OFFSET,
            0x00,
            SET_COM_PIN_CFG,
            0x02 if self.width > 2 * self.height else 0x12,
            # timing and driving scheme
            SET_DISP_CLK_DIV,
            0x80,
            SET_PRECHARGE,
            0x22 if self.external_vcc else 0xF1,
            SET_VCOM_DESEL,
            0x30,  # 0.83*Vcc
            # display
            SET_CONTRAST,
            0xFF,  # maximum
            SET_ENTIRE_ON,  # output follows RAM contents
            SET_NORM_INV,  # not inverted
            SET_IREF_SELECT,
            0x30,  # enable internal IREF during display on
            # charge pump
            SET_CHARGE_PUMP,
            0x10 if self.external_vcc else 0x14,
            SET_DISP | 0x01,  # display on
        ):  # on
            self.write_cmd(cmd)
        self.fill(0)
        self.show()

    def poweroff(self):
        self.write_cmd(SET_DISP)

    def poweron(self):
        self.write_cmd(SET_DISP | 0x01)

    def contrast(self, contrast):
        self.write_cmd(SET_CONTRAST)
        self.write_cmd(contrast)

    def invert(self, invert):
        self.write_cmd(SET_NORM_INV | (invert & 1))

    def rotate(self, rotate):
        self.write_cmd(SET_COM_OUT_DIR | ((rotate & 1) << 3))
        self.write_cmd(SET_SEG_REMAP | (rotate & 1))

    def show(self):
        x0 = 0
        x1 = self.width - 1
        if self.width != 128:
            # narrow displays use centred columns
            col_offset = (128 - self.width) // 2
            x0 += col_offset
            x1 += col_offset
        self.write_cmd(SET_COL_ADDR)
        self.write_cmd(x0)
        self.write_cmd(x1)
        self.write_cmd(SET_PAGE_ADDR)
        self.write_cmd(0)
        self.write_cmd(self.pages - 1)
        self.write_data(self.buffer)


class SSD1306_I2C(SSD1306):
    def __init__(self, width, height, i2c, addr=0x3C, external_vcc=False):
        self.i2c = i2c
        self.addr = addr
        self.temp = bytearray(2)
        self.write_list = [b"\x40", None]  # Co=0, D/C#=1
        super().__init__(width, height, external_vcc)

    def write_cmd(self, cmd):
        self.temp[0] = 0x80  # Co=1, D/C#=0
        self.temp[1] = cmd
        self.i2c.writeto(self.addr, self.temp)

    def write_data(self, buf):
        self.write_list[1] = buf
        self.i2c.writevto(self.addr, self.write_list)


class SSD1306_SPI(SSD1306):
    def __init__(self, width, height, spi, dc, res, cs, external_vcc=False):
        self.rate = 10 * 1024 * 1024
        dc.init(dc.OUT, value=0)
        res.init(res.OUT, value=0)
        cs.init(cs.OUT, value=1)
        self.spi = spi
        self.dc = dc
        self.res = res
        self.cs = cs
        import time

        self.res(1)
        time.sleep_ms(1)
        self.res(0)
        time.sleep_ms(10)
        self.res(1)
        super().__init__(width, height, external_vcc)

    def write_cmd(self, cmd):
        self.spi.init(baudrate=self.rate, polarity=0, phase=0)
        self.cs(1)
        self.dc(0)
        self.cs(0)
        self.spi.write(bytearray([cmd]))
        self.cs(1)

    def write_data(self, buf):
        self.spi.init(baudrate=self.rate, polarity=0, phase=0)
        self.cs(1)
        self.dc(1)
        self.cs(0)
        self.spi.write(buf)
        self.cs(1)# jpegenc.py - fast baseline JPEG encoder for MicroPython (YUV422 input)
# encode_yuyv() returns the JPEG as bytes. It does not write any file.
# Supports hflip, vflip and rotate=180.
import math, struct
import micropython
from array import array
from micropython import const

_MAT = const(0)      # 64  DCT matrix
_TMP = const(64)     # 64  temp
_ZZ = const(128)     # 64  zigzag order
_QY = const(192)     # 64  luma reciprocals
_QC = const(256)     # 64  chroma reciprocals
_BLK = const(320)    # 256 blocks: Y0, Y1, Cb, Cr
_PAR = const(576)    # 16  params
_P_ACC = const(581)
_P_NB = const(582)
_P_POS = const(583)
_P_HF = const(587)   # hflip flag
_P_VF = const(588)   # vflip flag
_P_H = const(589)    # image height
_TDL = const(592)    # luma DC: 16 codes + 16 lengths
_TDC = const(624)    # chroma DC
_TAC = const(656)    # AC codes (256)
_TAL = const(912)    # AC lengths (256)
_Q = const(1168)     # symbol queue
_WSIZE = const(1768)

_ZZ_ORDER = (0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5,
             12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28,
             35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51,
             58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63)

_QL = (16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55,
       14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62,
       18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92,
       49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99)
_QC_T = (17, 18, 24, 47, 99, 99, 99, 99, 18, 21, 26, 66, 99, 99, 99, 99,
         24, 26, 56, 99, 99, 99, 99, 99, 47, 66, 99, 99, 99, 99, 99, 99) + (99,) * 32

_DC_L_BITS = (0, 1, 5, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0)
_DC_C_BITS = (0, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0)
_DC_VALS = tuple(range(12))
_AC_BITS = (0, 2, 1, 3, 3, 2, 4, 3, 5, 5, 4, 4, 0, 0, 1, 0x7d)
_AC_VALS = (
    0x01, 0x02, 0x03, 0x00, 0x04, 0x11, 0x05, 0x12, 0x21, 0x31, 0x41, 0x06,
    0x13, 0x51, 0x61, 0x07, 0x22, 0x71, 0x14, 0x32, 0x81, 0x91, 0xa1, 0x08,
    0x23, 0x42, 0xb1, 0xc1, 0x15, 0x52, 0xd1, 0xf0, 0x24, 0x33, 0x62, 0x72,
    0x82, 0x09, 0x0a, 0x16, 0x17, 0x18, 0x19, 0x1a, 0x25, 0x26, 0x27, 0x28,
    0x29, 0x2a, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39, 0x3a, 0x43, 0x44, 0x45,
    0x46, 0x47, 0x48, 0x49, 0x4a, 0x53, 0x54, 0x55, 0x56, 0x57, 0x58, 0x59,
    0x5a, 0x63, 0x64, 0x65, 0x66, 0x67, 0x68, 0x69, 0x6a, 0x73, 0x74, 0x75,
    0x76, 0x77, 0x78, 0x79, 0x7a, 0x83, 0x84, 0x85, 0x86, 0x87, 0x88, 0x89,
    0x8a, 0x92, 0x93, 0x94, 0x95, 0x96, 0x97, 0x98, 0x99, 0x9a, 0xa2, 0xa3,
    0xa4, 0xa5, 0xa6, 0xa7, 0xa8, 0xa9, 0xaa, 0xb2, 0xb3, 0xb4, 0xb5, 0xb6,
    0xb7, 0xb8, 0xb9, 0xba, 0xc2, 0xc3, 0xc4, 0xc5, 0xc6, 0xc7, 0xc8, 0xc9,
    0xca, 0xd2, 0xd3, 0xd4, 0xd5, 0xd6, 0xd7, 0xd8, 0xd9, 0xda, 0xe1, 0xe2,
    0xe3, 0xe4, 0xe5, 0xe6, 0xe7, 0xe8, 0xe9, 0xea, 0xf1, 0xf2, 0xf3, 0xf4,
    0xf5, 0xf6, 0xf7, 0xf8, 0xf9, 0xfa)


@micropython.viper
def _load(src: ptr8, W: ptr32, x0: int, y0: int):
    w = int(W[_PAR])
    oy0 = int(W[_PAR + 1])
    ou = int(W[_PAR + 2])
    oy1 = int(W[_PAR + 3])
    ov = int(W[_PAR + 4])
    hf = int(W[_P_HF])
    vf = int(W[_P_VF])
    h = int(W[_P_H])
    stride = w * 2
    for r in range(8):
        sr = y0 + r
        if vf:
            sr = h - 1 - sr
        base = sr * stride
        for p in range(16):
            sx = x0 + p
            if hf:
                sx = w - 1 - sx
            pb = base + (sx >> 1) * 4
            yo = oy0
            if sx & 1:
                yo = oy1
            W[_BLK + (p >> 3) * 64 + r * 8 + (p & 7)] = int(src[pb + yo]) - 128
            if (p & 1) == 0:
                q = p >> 1
                W[_BLK + 128 + r * 8 + q] = int(src[pb + ou]) - 128
                W[_BLK + 192 + r * 8 + q] = int(src[pb + ov]) - 128


@micropython.viper
def _block(W: ptr32, out: ptr8, k: int):
    b = _BLK + k * 64
    comp = 0
    qoff = _QY
    tbl = _TDL
    if k == 2:
        comp = 1
        qoff = _QC
        tbl = _TDC
    elif k == 3:
        comp = 2
        qoff = _QC
        tbl = _TDC

    # ---- pass 1: rows (even/odd butterfly) ----
    for y in range(8):
        r = b + y * 8
        t = _TMP + y * 8
        a = int(W[r])
        c = int(W[r + 7])
        s0 = a + c
        d0 = a - c
        a = int(W[r + 1])
        c = int(W[r + 6])
        s1 = a + c
        d1 = a - c
        a = int(W[r + 2])
        c = int(W[r + 5])
        s2 = a + c
        d2 = a - c
        a = int(W[r + 3])
        c = int(W[r + 4])
        s3 = a + c
        d3 = a - c
        for u in range(8):
            m = _MAT + u * 8
            if u & 1:
                W[t + u] = (int(W[m]) * d0 + int(W[m + 1]) * d1 +
                            int(W[m + 2]) * d2 + int(W[m + 3]) * d3) >> 6
            else:
                W[t + u] = (int(W[m]) * s0 + int(W[m + 1]) * s1 +
                            int(W[m + 2]) * s2 + int(W[m + 3]) * s3) >> 6

    # ---- pass 2: columns + quantize (multiply by reciprocal) ----
    for u in range(8):
        a = int(W[_TMP + u])
        c = int(W[_TMP + 56 + u])
        s0 = a + c
        d0 = a - c
        a = int(W[_TMP + 8 + u])
        c = int(W[_TMP + 48 + u])
        s1 = a + c
        d1 = a - c
        a = int(W[_TMP + 16 + u])
        c = int(W[_TMP + 40 + u])
        s2 = a + c
        d2 = a - c
        a = int(W[_TMP + 24 + u])
        c = int(W[_TMP + 32 + u])
        s3 = a + c
        d3 = a - c
        for v in range(8):
            m = _MAT + v * 8
            if v & 1:
                s = (int(W[m]) * d0 + int(W[m + 1]) * d1 +
                     int(W[m + 2]) * d2 + int(W[m + 3]) * d3)
            else:
                s = (int(W[m]) * s0 + int(W[m + 1]) * s1 +
                     int(W[m + 2]) * s2 + int(W[m + 3]) * s3)
            rcp = int(W[qoff + v * 8 + u])
            neg = 0
            if s < 0:
                s = 0 - s
                neg = 1
            q = (((s >> 16) * rcp) + 524288) >> 20
            if neg:
                q = 0 - q
            W[b + v * 8 + u] = q

    # ---- zigzag + run-length into a (value, bitcount) queue ----
    n = 0
    dc = int(W[b])
    pred = int(W[_PAR + 8 + comp])
    W[_PAR + 8 + comp] = dc
    diff = dc - pred
    a = diff
    if a < 0:
        a = 0 - a
    sz = 0
    while a != 0:
        sz += 1
        a >>= 1
    W[_Q + 2 * n] = int(W[tbl + sz])
    W[_Q + 2 * n + 1] = int(W[tbl + 16 + sz])
    n += 1
    if sz != 0:
        if diff < 0:
            diff = diff + (1 << sz) - 1
        W[_Q + 2 * n] = diff
        W[_Q + 2 * n + 1] = sz
        n += 1

    run = 0
    for i in range(1, 64):
        c = int(W[b + int(W[_ZZ + i])])
        if c == 0:
            run += 1
        else:
            while run > 15:
                W[_Q + 2 * n] = int(W[_TAC + 240])
                W[_Q + 2 * n + 1] = int(W[_TAL + 240])
                n += 1
                run -= 16
            a = c
            if a < 0:
                a = 0 - a
            sz = 0
            while a != 0:
                sz += 1
                a >>= 1
            sym = (run << 4) | sz
            W[_Q + 2 * n] = int(W[_TAC + sym])
            W[_Q + 2 * n + 1] = int(W[_TAL + sym])
            n += 1
            if c < 0:
                c = c + (1 << sz) - 1
            W[_Q + 2 * n] = c
            W[_Q + 2 * n + 1] = sz
            n += 1
            run = 0
    if run > 0:
        W[_Q + 2 * n] = int(W[_TAC])
        W[_Q + 2 * n + 1] = int(W[_TAL])
        n += 1

    # ---- pack bits into the output buffer ----
    acc = int(W[_P_ACC])
    nb = int(W[_P_NB])
    pos = int(W[_P_POS])
    for j in range(n):
        ln = int(W[_Q + 2 * j + 1])
        acc = (acc << ln) | (int(W[_Q + 2 * j]) & ((1 << ln) - 1))
        nb += ln
        while nb >= 8:
            nb -= 8
            bt = (acc >> nb) & 255
            out[pos] = bt
            pos += 1
            if bt == 255:
                out[pos] = 0
                pos += 1
        acc &= (1 << nb) - 1
    W[_P_ACC] = acc
    W[_P_NB] = nb
    W[_P_POS] = pos


def _huff(bits, vals):
    if len(vals) != sum(bits):
        raise ValueError("bad Huffman table")
    tbl = {}
    code = 0
    k = 0
    for ln in range(1, 17):
        for _ in range(bits[ln - 1]):
            tbl[vals[k]] = (code, ln)
            code += 1
            k += 1
        code <<= 1
    return tbl


def _dht(cls_id, bits, vals):
    return (b"\xff\xc4" + struct.pack(">H", 19 + len(vals)) +
            bytes([cls_id]) + bytes(bits) + bytes(vals))


def encode_yuyv(src, w, h, dst=None, quality=60, order="YUYV", flat=False,
                hflip=False, vflip=False, rotate=0):
    """Encode a raw YUV422 frame `src` (w*h*2 bytes) and RETURN the JPEG bytes.

    dst:    unused, kept so encode_yuyv(frame, W, H, None, quality=70) works.
    order:  "YUYV" or "UYVY" (byte order of the camera data).
    hflip:  mirror left <-> right.
    vflip:  mirror top <-> bottom.
    rotate: 0 or 180 (180 = hflip + vflip together).
    flat:   simple 8-bit Huffman codes (bigger file, for debugging).
    """
    if w & 15 or h & 7:
        raise ValueError("width must be multiple of 16, height of 8")
    if len(src) < w * h * 2:
        raise ValueError("frame too small for %dx%d" % (w, h))
    if rotate == 180:
        hflip = not hflip
        vflip = not vflip
    elif rotate != 0:
        raise ValueError("rotate must be 0 or 180")
    quality = max(1, min(100, quality))
    oy0, ou, oy1, ov = {"YUYV": (0, 1, 2, 3), "UYVY": (1, 0, 3, 2)}[order]

    W = array("i", [0] * _WSIZE)
    for u in range(8):
        cu = 0.7071067811865476 if u == 0 else 1.0
        for x in range(8):
            W[_MAT + u * 8 + x] = int(round(
                8192 * 0.5 * cu * math.cos((2 * x + 1) * u * math.pi / 16)))
    for i in range(64):
        W[_ZZ + i] = _ZZ_ORDER[i]
    scale = 5000 // quality if quality < 50 else 200 - 2 * quality
    ql = [max(1, min(255, (t * scale + 50) // 100)) for t in _QL]
    qc = [max(1, min(255, (t * scale + 50) // 100)) for t in _QC_T]
    for i in range(64):
        W[_QY + i] = (65536 + ql[i] // 2) // ql[i]
        W[_QC + i] = (65536 + qc[i] // 2) // qc[i]
    W[_PAR] = w
    W[_PAR + 1] = oy0
    W[_PAR + 2] = ou
    W[_PAR + 3] = oy1
    W[_PAR + 4] = ov
    W[_P_HF] = 1 if hflip else 0
    W[_P_VF] = 1 if vflip else 0
    W[_P_H] = h

    if flat:
        ac_bits = [0] * 16
        ac_bits[7] = 162
        ac_vals = [(r << 4) | s for r in range(16) for s in range(1, 11)] + [0x00, 0xF0]
    else:
        ac_bits, ac_vals = _AC_BITS, _AC_VALS
    for sym, (code, ln) in _huff(ac_bits, ac_vals).items():
        W[_TAC + sym] = code
        W[_TAL + sym] = ln
    for s, (code, ln) in _huff(_DC_L_BITS, _DC_VALS).items():
        W[_TDL + s] = code
        W[_TDL + 16 + s] = ln
    for s, (code, ln) in _huff(_DC_C_BITS, _DC_VALS).items():
        W[_TDC + s] = code
        W[_TDC + 16 + s] = ln

    out = bytearray(w * h + 300000)
    limit = len(out) - 4096

    for my in range(0, h, 8):
        for mx in range(0, w, 16):
            _load(src, W, mx, my)
            _block(W, out, 0)
            _block(W, out, 1)
            _block(W, out, 2)
            _block(W, out, 3)
            if W[_P_POS] > limit:
                raise MemoryError("JPEG output too large, lower quality")

    pos = W[_P_POS]
    nb = W[_P_NB]
    if nb:
        pad = 8 - nb
        bt = ((W[_P_ACC] << pad) | ((1 << pad) - 1)) & 0xFF
        out[pos] = bt
        pos += 1
        if bt == 0xFF:
            out[pos] = 0
            pos += 1

    header = (b"\xff\xd8" +
              b"\xff\xdb\x00\x43\x00" + bytes(ql[_ZZ_ORDER[i]] for i in range(64)) +
              b"\xff\xdb\x00\x43\x01" + bytes(qc[_ZZ_ORDER[i]] for i in range(64)) +
              b"\xff\xc0\x00\x11\x08" + struct.pack(">HH", h, w) +
              b"\x03\x01\x21\x00\x02\x11\x01\x03\x11\x01" +
              _dht(0x00, _DC_L_BITS, _DC_VALS) +
              _dht(0x01, _DC_C_BITS, _DC_VALS) +
              _dht(0x10, ac_bits, ac_vals) +
              b"\xff\xda\x00\x0c\x03\x01\x00\x02\x10\x03\x10\x00\x3f\x00")

    return header + bytes(memoryview(out)[:pos]) + b"\xff\xd9"import ubinascii


def ram_bytes_to_base64(image_bytes):
  """Converts raw image bytes in RAM into a Base64 string chunk by chunk

  to prevent memory crashes on ESP microcontrollers.
  """
  encoded_chunks = []
  chunk_size = 57  # 57 bytes cleanly encodes to 76 base64 characters without newline issues

  length = len(image_bytes)
  for i in range(0, length, chunk_size):
    chunk = image_bytes[i : i + chunk_size]
    b64_chunk = ubinascii.b2a_base64(chunk)
    encoded_chunks.append(b64_chunk.decode("utf-8").strip())

  return "".join(encoded_chunks)