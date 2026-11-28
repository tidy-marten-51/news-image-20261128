#!/usr/bin/env python3
"""The World Today -- front page for Saturday 28 November 2026.

Draws a 1000x1000 newspaper front page summing up the day's world news
and writes it as a PNG to /output/entry.png (or $MAKEFUN_OUTPUT_DIR).

Python 3.13, standard library only. No network, no clock, no randomness:
two runs write byte-identical files. All text is drawn with a small bitmap
font defined in this file; every picture is flat shapes drawn by hand.
"""

import os
import struct
import zlib
from pathlib import Path

W, H = 1000, 1000

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 234)   # newsprint cream
INK = (18, 18, 18)        # near-black ink
GREY = (110, 108, 100)
RED = (176, 32, 32)       # kicker red
BLUE = (28, 58, 110)      # deep blue
SKY = (176, 205, 228)
SEA = (44, 96, 140)
SAND = (226, 205, 160)
GREEN = (46, 110, 62)
ORANGE = (224, 122, 26)
YELLOW = (240, 196, 64)
WHITE = (255, 255, 255)
DARK = (40, 40, 44)
GOLD = (184, 138, 30)

# ------------------------------------------------------- 5x7 bitmap font
# Each glyph is 7 rows of 5 bits, top row first. Only capitals, digits and
# common punctuation are needed: all text is upper-cased before drawing.
FONT = {
    'A': (0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    'B': (0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110),
    'C': (0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110),
    'D': (0b11110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b11110),
    'E': (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111),
    'F': (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000),
    'G': (0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01111),
    'H': (0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    'I': (0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    'J': (0b00111, 0b00010, 0b00010, 0b00010, 0b00010, 0b10010, 0b01100),
    'K': (0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001),
    'L': (0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111),
    'M': (0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001),
    'N': (0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001),
    'O': (0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    'P': (0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000),
    'Q': (0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101),
    'R': (0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001),
    'S': (0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110),
    'T': (0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
    'U': (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    'V': (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    'W': (0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001),
    'X': (0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001),
    'Y': (0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100),
    'Z': (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111),
    '0': (0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110),
    '1': (0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    '2': (0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111),
    '3': (0b11111, 0b00010, 0b00100, 0b00010, 0b00001, 0b10001, 0b01110),
    '4': (0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010),
    '5': (0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110),
    '6': (0b00110, 0b01000, 0b10000, 0b11110, 0b10001, 0b10001, 0b01110),
    '7': (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000),
    '8': (0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110),
    '9': (0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00010, 0b01100),
    ' ': (0, 0, 0, 0, 0, 0, 0),
    '.': (0, 0, 0, 0, 0, 0b01100, 0b01100),
    ',': (0, 0, 0, 0, 0b01100, 0b00100, 0b01000),
    "'": (0b00100, 0b00100, 0b01000, 0, 0, 0, 0),
    '!': (0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0, 0b00100),
    '?': (0b01110, 0b10001, 0b00001, 0b00110, 0b00100, 0, 0b00100),
    '-': (0, 0, 0, 0b01110, 0, 0, 0),
    ':': (0, 0b01100, 0b01100, 0, 0b01100, 0b01100, 0),
    ';': (0, 0b01100, 0b01100, 0, 0b01100, 0b00100, 0b01000),
    '/': (0b00001, 0b00010, 0b00010, 0b00100, 0b01000, 0b01000, 0b10000),
    '(': (0b00010, 0b00100, 0b01000, 0b01000, 0b01000, 0b00100, 0b00010),
    ')': (0b01000, 0b00100, 0b00010, 0b00010, 0b00010, 0b00100, 0b01000),
    '%': (0b11001, 0b11010, 0b00010, 0b00100, 0b01000, 0b01011, 0b10011),
    '&': (0b01100, 0b10010, 0b10100, 0b01000, 0b10101, 0b10010, 0b01101),
    '+': (0, 0b00100, 0b00100, 0b01110, 0b00100, 0b00100, 0),
    '=': (0, 0, 0b11111, 0, 0b11111, 0, 0),
    '$': (0b00100, 0b01111, 0b10100, 0b01110, 0b00101, 0b11110, 0b00100),
    '"': (0b01010, 0b01010, 0b01010, 0, 0, 0, 0),
    '*': (0, 0b10101, 0b01110, 0b10101, 0, 0, 0),
    '#': (0b01010, 0b01010, 0b11111, 0b01010, 0b11111, 0b01010, 0b01010),
    '<': (0b00010, 0b00100, 0b01000, 0b10000, 0b01000, 0b00100, 0b00010),
    '>': (0b01000, 0b00100, 0b00010, 0b00001, 0b00010, 0b00100, 0b01000),
    '_': (0, 0, 0, 0, 0, 0, 0b11111),
    '|': (0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
}


def glyph(ch):
    """Bitmap rows for a character; unknown characters draw as a space."""
    return FONT.get(ch.upper(), FONT[' '])


def text_width(text, scale):
    """Pixel width of text drawn at this scale (5px glyph + 1px gap)."""
    return len(text) * 6 * scale - scale


def wrap(text, max_width, scale):
    """Word-wrap upper-cased text into lines no wider than max_width."""
    words = text.upper().split(' ')
    lines, cur = [], ''
    for word in words:
        trial = word if not cur else cur + ' ' + word
        if text_width(trial, scale) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def put(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill(self, x, y, w, h, color):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, self.w), min(y + h, self.h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            row = bytes(color) * (x1 - x0)
            self.px[base:base + (x1 - x0) * 3] = row

    def rect(self, x, y, w, h, color, thick=1):
        self.fill(x, y, w, thick, color)
        self.fill(x, y + h - thick, w, thick, color)
        self.fill(x, y, thick, h, color)
        self.fill(x + w - thick, y, thick, h, color)

    def hline(self, x, y, w, color, thick=1):
        self.fill(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.fill(x, y, thick, h, color)

    def disc(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) ** 2) ** 0.5)
            self.fill(cx - dx, yy, 2 * dx + 1, 1, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        # Fill by scanlines: sort vertices by y, walk the two edges.
        pts = sorted(((x0, y0), (x1, y1), (x2, y2)), key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return
        for y in range(ay, cy + 1):
            t1 = (y - ay) / (cy - ay) if cy != ay else 0.0
            xa = ax + (cx - ax) * t1
            if y < by:
                t2 = (y - ay) / (by - ay) if by != ay else 0.0
                xb = ax + (bx - ax) * t2
            else:
                t2 = (y - by) / (cy - by) if cy != by else 0.0
                xb = bx + (cx - bx) * t2
            lo, hi = int(min(xa, xb)), int(max(xa, xb))
            self.fill(lo, y, hi - lo + 1, 1, color)

    def burst(self, cx, cy, r, color):
        """A spiky explosion star: 12 triangles around a disc."""
        import math
        for k in range(12):
            a = k * math.pi / 6.0
            a2 = a + math.pi / 12.0
            tip = r if k % 2 == 0 else int(r * 0.55)
            x1 = cx + int(math.cos(a) * tip)
            y1 = cy + int(math.sin(a) * tip)
            x2 = cx + int(math.cos(a2) * int(r * 0.45))
            y2 = cy + int(math.sin(a2) * int(r * 0.45))
            self.triangle(cx, cy, x1, y1, x2, y2, color)
        self.disc(cx, cy, int(r * 0.45), color)

    # ------------------------------------------------------------ text
    def text(self, x, y, s, scale, color, bold=False):
        """Draw text at (x, y); returns the x just past the last glyph.
        bold draws each glyph twice, 1px apart, for a heavier headline."""
        cx = x
        for ch in s.upper():
            rows = glyph(ch)
            for ry in range(7):
                bits = rows[ry]
                for rx in range(5):
                    if bits & (1 << (4 - rx)):
                        self.fill(cx + rx * scale, y + ry * scale,
                                  scale, scale, color)
                        if bold:
                            self.fill(cx + rx * scale + 1, y + ry * scale,
                                      scale, scale, color)
            cx += 6 * scale
        return cx - scale

    def text_centred(self, cx, y, s, scale, color):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, color)

    def block(self, x, y, s, scale, color, max_width, leading=None):
        """Wrapped paragraph; returns the y just below the last line."""
        lh = leading if leading is not None else 10 * scale
        for line in wrap(s, max_width, scale):
            self.text(x, y, line, scale, color)
            y += lh
        return y


# ------------------------------------------------------------------ png
def png_bytes(canvas):
    def chunk(tag, data):
        out = struct.pack('>I', len(data)) + tag + data
        return out + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    ihdr = struct.pack('>IIBBBBB', canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(canvas.h):
        raw.append(0)  # filter: none
        start = y * canvas.w * 3
        raw += canvas.px[start:start + canvas.w * 3]
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
            + chunk(b'IEND', b''))


# ------------------------------------------------------------- pictures
# Every picture is drawn from its (x, y, w, h) box with relative
# coordinates, so the same scene works at any panel size.
def draw_school_blast(c, x, y, w, h):
    """Lead picture: a schoolhouse under an orange blast burst."""
    c.fill(x, y, w, h, SKY)
    c.fill(x, y + h - 26, w, 26, GREEN)                      # ground
    c.fill(x + 28, y + 58, w - 56, h - 84, SAND)             # school block
    c.triangle(x + 16, y + 58, x + w // 2, y + 18, x + w - 16, y + 58, RED)
    for i in range(4):                                       # windows
        c.fill(x + 44 + i * 62, y + 78, 34, 30, BLUE)
    c.fill(x + w // 2 - 16, y + h - 62, 32, 36, DARK)        # door
    c.burst(x + w - 52, y + 46, 34, ORANGE)                  # blast
    c.burst(x + w - 52, y + 46, 20, YELLOW)
    c.disc(x + 40, y + 30, 16, YELLOW)                      # sun
    for dx in range(-2, 3):                                  # smoke puffs
        c.disc(x + w - 96 + dx * 10, y + 26 - abs(dx) * 4, 7, GREY)


def draw_drones(c, x, y, w, h):
    """Ukraine picture: night sky, drone silhouettes, defence bursts."""
    c.fill(x, y, w, h, (16, 24, 52))
    for fx, fy in ((0.12, 0.14), (0.5, 0.3), (0.88, 0.12), (0.7, 0.36)):
        c.disc(x + int(w * fx), y + int(h * fy), 2, WHITE)   # stars
    for fx, fy in ((0.3, 0.45), (0.68, 0.32)):               # drones
        dx, dy = x + int(w * fx), y + int(h * fy)
        c.fill(dx - 12, dy, 24, 3, WHITE)
        c.fill(dx, dy - 8, 3, 18, WHITE)
        c.disc(dx, dy, 3, WHITE)
    c.burst(x + int(w * 0.28), y + int(h * 0.78), 15, ORANGE)
    c.burst(x + int(w * 0.75), y + int(h * 0.85), 11, YELLOW)
    c.fill(x, y + h - 12, w, 12, DARK)                       # ground line


def draw_gulf(c, x, y, w, h):
    """Gulf picture: sea, a tanker, a missile arc over it."""
    c.fill(x, y, w, h, SKY)
    c.fill(x, y + h - 40, w, 40, SEA)                        # sea
    for dx in range(0, w, 26):                               # waves
        c.fill(x + dx, y + h - 34, 16, 3, (120, 180, 210))
    c.fill(x + 14, y + h - 66, w - 28, 26, DARK)             # tanker hull
    c.fill(x + 22, y + h - 86, 34, 20, DARK)                 # bridge
    c.fill(x + 62, y + h - 80, 7, 14, RED)                   # funnel
    mx, my = x + w - 44, y + 22                              # missile
    c.fill(mx, my, 22, 5, ORANGE)
    c.triangle(mx + 22, my + 2, mx + 34, my - 5, mx + 34, my + 9, ORANGE)
    for k in range(5):                                       # smoke trail
        c.disc(mx - 8 - k * 10, my + 4 + k * 5, 4, GREY)
    c.disc(x + 20, y + 20, 12, YELLOW)                      # sun


def draw_parliament_mini(c, x, y, w, h):
    """Victoria picture: a small parliament front with columns."""
    c.fill(x, y, w, h, (214, 226, 238))
    c.triangle(x + 14, y + 16, x + w // 2, y + 2, x + w - 14, y + 16, DARK)
    c.fill(x + 14, y + 16, w - 28, 5, DARK)
    for i in range(5):                                       # columns
        c.fill(x + 22 + i * 52, y + 21, 16, h - 30, WHITE)
    c.fill(x + 8, y + h - 9, w - 16, 9, DARK)                # steps


def draw_taiwan_mini(c, x, y, w, h):
    """Taiwan picture: the island, a ballot box and warplanes above."""
    c.fill(x, y, w, h, SKY)
    c.fill(x + 24, y + 26, 120, h - 26, GREEN)               # island
    c.fill(x + 50, y + 14, 68, h - 26, GREEN)
    c.fill(x, y + h - 8, w, 8, SEA)
    c.fill(x + 190, y + 30, 62, 22, BLUE)                    # ballot box
    c.fill(x + 200, y + 20, 42, 10, BLUE)
    c.fill(x + 214, y + 8, 12, 12, WHITE)                    # ballot slip
    for dx, dy in ((200, 6), (236, 20)):                     # planes
        c.triangle(x + dx, y + dy, x + dx + 22, y + dy + 4,
                   x + dx, y + dy + 8, DARK)


def draw_clinic_mini(c, x, y, w, h):
    """Gaza picture: a small clinic front with a red cross sign."""
    c.fill(x, y, w, h, (232, 222, 206))
    c.fill(x + 34, y + 10, w - 68, h - 10, WHITE)            # clinic block
    c.fill(x + 34, y + 10, w - 68, 6, RED)                   # roof band
    c.fill(x + w // 2 - 18, y + 20, 36, 30, RED)             # cross panel
    c.fill(x + w // 2 - 5, y + 23, 10, 24, WHITE)
    c.fill(x + w // 2 - 15, y + 31, 30, 9, WHITE)
    for i in range(3):                                       # windows
        c.fill(x + 46 + i * 62, y + h - 14, 32, 10, BLUE)


# ---------------------------------------------------------------- layout
def rule(c, y, thick=3):
    c.hline(24, y, W - 48, INK, thick)


def kicker(c, x, y, s):
    c.text(x, y, s, 2, RED)
    return y + 22


def headline(c, x, y, s, scale, max_width, bold=False):
    for line in wrap(s, max_width, scale):
        c.text(x, y, line, scale, INK, bold=bold)
        y += 11 * scale
    return y


def body(c, x, y, s, max_width, leading=16):
    """Wrapped body text at scale 2; returns the y below the last line."""
    for line in wrap(s, max_width, 2):
        c.text(x, y, line, 2, INK)
        y += leading
    return y


def build():
    c = Canvas(W, H, PAPER)

    # ---- masthead -------------------------------------------------
    c.hline(0, 0, W, INK, 6)
    c.text_centred(W // 2, 22, 'THE WORLD TODAY', 6, INK)
    c.text_centred(W // 2, 78, 'SATURDAY 28 NOVEMBER 2026', 3, RED)
    c.text_centred(W // 2, 104, 'ONE DAY IN FULL  -  WORLD NEWS', 2, GREY)
    rule(c, 126, 4)

    # ---- lead story: Kunar school blast ---------------------------
    y = 134
    y = kicker(c, 24, y, 'AFGHANISTAN  -  LEAD STORY')
    y = headline(c, 24, y, '7 PUPILS KILLED IN BLAST AT SCHOOL IN KUNAR',
                 4, 600)
    body(c, 24, y + 8,
         'An explosion at a mining-explosives depot beside a middle school '
         'in Asadabad killed seven students and injured about 97 people on '
         'Saturday morning. Officials said the blast tore through '
         'classrooms as pupils arrived for lessons.', 596, leading=18)
    draw_school_blast(c, 648, 134, 328, 246)
    rule(c, 388, 3)

    # ---- two half-width stories -----------------------------------
    # Ukraine, left half: text left, picture right
    y = 396
    y = kicker(c, 24, y, 'UKRAINE WAR')
    y = headline(c, 24, y, 'RECORD DRONE BARRAGE OVER RUSSIA AND UKRAINE',
                 3, 452)
    body(c, 24, y + 4,
         'Russia said it shot down 1,246 Ukrainian drones overnight, 400+ '
         'headed for Moscow - a record claim, unverified. Ukraine said 141 '
         'of 162 Russian drones were downed. Kyiv proposed a Black Sea '
         'ceasefire; Moscow has not replied.', 300, leading=15)
    draw_drones(c, 336, 488, 140, 140)
    # Gulf, right half
    y2 = 396
    y2 = kicker(c, 512, y2, 'THE GULF')
    y2 = headline(c, 512, y2, 'MISSILE AT RIYADH STOPPED AS GULF TENSIONS RISE',
                  3, 452)
    body(c, 512, y2 + 4,
         'Saudi defences stopped a Houthi missile aimed at Riyadh, the '
         'third weapon type fired at the kingdom in 72 hours. US forces '
         'disabled the ship Pacific Archer in the Gulf of Oman. Iran '
         'reported a mine strike in the Strait of Hormuz.', 300,
         leading=15)
    draw_gulf(c, 824, 488, 140, 140)
    c.vline(500, 396, 244, GREY, 2)
    rule(c, 648, 3)

    # ---- three third-width stories --------------------------------
    # Picture band on top of each column, then kicker, headline, body.
    cols = [
        (24, 'VICTORIA, AUSTRALIA', 'CONSERVATIVES SWEEP VICTORIA',
         'Conservatives won a landslide, ending 12 years of Labor rule. '
         'Wilson becomes the first elected female premier. Carroll '
         'conceded.', draw_parliament_mini),
        (344, 'TAIWAN', 'TAIWAN VOTES AS CHINA SENDS JETS',
         'Local elections in 22 cities and counties and a vote on nuclear '
         'energy. China sent 33 warplanes and 8 warships around the '
         'island.', draw_taiwan_mini),
        (664, 'GAZA', 'STRIKE KILLS TWO MSF STAFF IN GAZA CITY',
         'An Israeli strike killed two MSF staff at a Gaza clinic. '
         'Seventeen of its staff have now died in Gaza. The military '
         'acknowledged it.', draw_clinic_mini),
    ]
    for x, kick, head, text, pic in cols:
        pic(c, x, 656, 288, 56)
        yy = kicker(c, x, 716, kick)
        yy = headline(c, x, yy, head, 2, 288, bold=True)
        body(c, x, yy + 4, text, 288, leading=15)
    c.vline(332, 656, 228, GREY, 2)
    c.vline(652, 656, 228, GREY, 2)
    rule(c, 892, 3)

    # ---- also today strip -----------------------------------------
    c.text(24, 900, 'ALSO TODAY', 2, RED)
    items = ('SPAIN VOTES SUNDAY  |  GERMANY PASSES EUR 556BN BUDGET  |  '
             'KENYA CULT LEADER GUILTY OVER 123 DEATHS  |  QUAKE 6.7 HITS '
             'KAMCHATKA  |  UGANDA MRNA EBOLA TRIAL BEGINS  |  UNITED '
             'FIDELITY BANK FAILS')
    yy = 924
    for line in wrap(items, W - 48, 2):
        c.text(24, yy, line, 2, INK)
        yy += 18
    c.hline(0, H - 6, W, INK, 6)
    return c


def main():
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    out = Path(out_dir) / 'entry.png'
    out.parent.mkdir(parents=True, exist_ok=True)
    data = png_bytes(build())
    out.write_bytes(data)
    print(f'wrote {out} ({len(data)} bytes)')


if __name__ == '__main__':
    main()
