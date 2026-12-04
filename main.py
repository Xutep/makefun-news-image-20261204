#!/usr/bin/env python3
"""make.fun news-image-20261204: draw a one-page newspaper front page that sums
up the world's news of Friday 4 December 2026 and write it to /output/entry.png.

Standard library only. No network, no randomness, no clock: two runs write the
same bytes. The PNG is encoded by hand (zlib + struct + crc32) and the text is
drawn with a small 5x7 bitmap font defined below, so the program needs no font
files and no third-party packages.
"""

import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

# ---------------------------------------------------------------- palette ---
PAPER = (246, 241, 231)      # newsprint cream
CARD = (255, 253, 247)       # story card white
INK = (24, 24, 22)           # body text
NAVY = (22, 35, 63)          # masthead / footer band
CREAM = (246, 241, 231)      # text on navy
GOLD = (217, 164, 65)        # masthead rule / accents
RED = (178, 34, 34)          # lead kicker
MUTED = (96, 92, 84)         # secondary text
BORDER = (198, 190, 174)     # hairlines
SKY = (38, 48, 72)           # illustration sky
BLDG = (16, 20, 36)          # skyline silhouette
FIRE = (240, 140, 30)        # explosion orange
FIRE_CORE = (250, 200, 60)   # explosion core
SMOKE = (120, 118, 112)      # smoke

# ------------------------------------------------------------- 5x7 font -----
# Each glyph is 7 rows of 5 cells; '#' is ink, '.' is blank.
GLYPHS = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '#': ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    ':': ("00000", "01100", "00000", "00000", "00000", "01100", "00000"),
    ';': ("00000", "01100", "00000", "00000", "01100", "00100", "01000"),
}

CHAR_W = 5
CHAR_ADV = 6
CHAR_H = 7


def text_width(text, scale):
    """Pixel width of text at the given scale (no trailing advance)."""
    if not text:
        return 0
    return len(text) * CHAR_ADV * scale - scale


def wrap_text(text, max_chars):
    """Greedy word wrap; returns a list of lines, each at most max_chars."""
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        line = ""
        for word in words:
            if not line:
                line = word
            elif len(line) + 1 + len(word) <= max_chars:
                line += " " + word
            else:
                lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


# ---------------------------------------------------------------- canvas ----
class Canvas:
    def __init__(self, width, height, bg):
        self.width = width
        self.height = height
        self.pixels = bytearray(bg * (width * height))

    def _offset(self, x, y):
        return (y * self.width + x) * 3

    def set_pixel(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            off = self._offset(x, y)
            self.pixels[off:off + 3] = bytes(color)

    def fill_rect(self, x, y, w, h, color):
        x0 = max(x, 0)
        y0 = max(y, 0)
        x1 = min(x + w, self.width)
        y1 = min(y + h, self.height)
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            off = self._offset(x0, yy)
            self.pixels[off:off + len(row)] = row

    def hline(self, x, y, w, color):
        self.fill_rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.fill_rect(x, y, 1, h, color)

    def rect_outline(self, x, y, w, h, color, thickness=1):
        self.fill_rect(x, y, w, thickness, color)
        self.fill_rect(x, y + h - thickness, w, thickness, color)
        self.fill_rect(x, y, thickness, h, color)
        self.fill_rect(x + w - thickness, y, thickness, h, color)

    def draw_line(self, x0, y0, x1, y1, color):
        """Bresenham line."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set_pixel(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def fill_circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            dy = yy - cy
            dx = int((r * r - dy * dy) ** 0.5)
            self.fill_rect(cx - dx, yy, 2 * dx + 1, 1, color)

    def circle_outline(self, cx, cy, r, color):
        x = 0
        y = r
        d = 3 - 2 * r
        while x <= y:
            for px, py in ((cx + x, cy + y), (cx - x, cy + y),
                           (cx + x, cy - y), (cx - x, cy - y),
                           (cx + y, cy + x), (cx - y, cy + x),
                           (cx + y, cy - x), (cx - y, cy - x)):
                self.set_pixel(px, py, color)
            if d < 0:
                d += 4 * x + 6
            else:
                d += 4 * (x - y) + 10
                y -= 1
            x += 1

    def draw_glyph(self, ch, x, y, scale, color):
        glyph = GLYPHS.get(ch.upper() if ch.isalpha() else ch)
        if glyph is None:
            glyph = GLYPHS['?']
        for row_i, row in enumerate(glyph):
            for col_i, cell in enumerate(row):
                if cell == '1':
                    self.fill_rect(x + col_i * scale, y + row_i * scale,
                                   scale, scale, color)

    def draw_text(self, text, x, y, scale, color):
        cx = x
        for ch in text:
            self.draw_glyph(ch, cx, y, scale, color)
            cx += CHAR_ADV * scale
        return cx

    def draw_text_centered(self, text, cx, y, scale, color):
        self.draw_text(text, cx - text_width(text, scale) // 2, y, scale, color)

    def draw_block(self, text, x, y, max_width, scale, color, line_gap=2):
        """Word-wrapped left-aligned block; returns y just past the last line."""
        max_chars = max(1, max_width // (CHAR_ADV * scale))
        line_h = CHAR_H * scale + line_gap
        for line in wrap_text(text, max_chars):
            self.draw_text(line, x, y, scale, color)
            y += line_h
        return y


# -------------------------------------------------------------- the page ----
# The day's news, Friday 4 December 2026, as reported that day.
LEAD = {
    "kicker": "WAR IN UKRAINE",
    "headline": "KYIV HIT FOR THIRD STRAIGHT DAY",
    "summary": ("Russian strikes hit Kyiv for a third straight day, killing "
                "at least 10 and damaging the historic opera house."),
}

STORIES = [
    {"kicker": "TECH - WASHINGTON", "color": (30, 90, 160),
     "headline": "HUANG GRILLED BY US SENATE",
     "summary": "Nvidia chief Jensen Huang faces a fiery Senate hearing on AI chips."},
    {"kicker": "WHITE HOUSE", "color": (178, 34, 34),
     "headline": "TRUMP ISSUES 63 PARDONS",
     "summary": "The president grants clemency to 63 people in a single day."},
    {"kicker": "NEW DELHI", "color": (30, 120, 70),
     "headline": "INDIA PASSES WOMEN'S QUOTA BILL",
     "summary": "Parliament clears women's reservation and delimitation bills."},
    {"kicker": "HORN OF AFRICA", "color": (200, 90, 20),
     "headline": "UN SEEKS $2.8BN TO FIGHT FAMINE",
     "summary": "UN warns famine signs are flashing red and appeals for aid."},
    {"kicker": "CLIMATE", "color": (0, 120, 120),
     "headline": "STRONGEST EL NINO ON RECORD",
     "summary": "UN: the strongest El Nino ever recorded will peak in Dec-Jan."},
    {"kicker": "CHESS - GENEVA", "color": (110, 60, 140),
     "headline": "GUKESH DRAWS GAME 7",
     "summary": "World Chess Championship stays level after a draw with Sindarov."},
]

FOOTER_LINES = [
    "ALSO TODAY: 5.5 QUAKE SHAKES TURKEY - KIM JONG UN ENDS CHINA VISIT",
    "GAZA CAMPS FLOODED BY RAIN - RBI DECIDES RATES - NEPAL FLOOD TOLL 5,366",
]


def draw_illustration(cv, x, y, w, h):
    """Kyiv skyline at night under an explosion: sky, glow, buildings,
    lit windows, smoke. All shapes are fixed, so the picture is identical
    on every run."""
    cv.fill_rect(x, y, w, h, SKY)
    # Distant glow behind the skyline.
    cv.fill_circle(x + w - 78, y + 78, 62, (96, 52, 40))
    cv.fill_circle(x + w - 78, y + 78, 46, FIRE)
    cv.fill_circle(x + w - 78, y + 78, 28, FIRE_CORE)
    cv.fill_circle(x + w - 78, y + 78, 12, (255, 236, 170))
    # Explosion rays.
    cx, cy = x + w - 78, y + 78
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1), (0, -1), (-1, 0),
                   (1, 0), (0, 1)):
        cv.draw_line(cx, cy, cx + dx * 40, cy + dy * 40, FIRE_CORE)
    cv.fill_circle(cx, cy, 12, (255, 236, 170))
    # Smoke puffs drifting left from the blast.
    for sx, sy, sr in ((cx - 70, cy - 26, 16), (cx - 104, cy - 44, 20),
                       (cx - 140, cy - 30, 14), (cx - 92, cy + 6, 12)):
        cv.fill_circle(sx, sy, sr, SMOKE)
    # Skyline: fixed building silhouettes along the bottom.
    base = y + h
    skyline = [
        (0, 46, 96), (50, 40, 128), (94, 52, 78), (150, 38, 142),
        (192, 46, 108), (242, 34, 150), (280, 44, 118), (328, 36, 158),
    ]
    for bx, bw, bh in skyline:
        cv.fill_rect(x + bx, base - bh, bw, bh, BLDG)
    # A domed tower (the opera house) left of centre.
    cv.fill_rect(x + 108, base - 176, 30, 176, BLDG)
    cv.fill_circle(x + 123, base - 176, 15, BLDG)
    cv.fill_rect(x + 120, base - 200, 6, 26, BLDG)
    # Lit windows, a few fixed dots.
    windows = [(12, 60), (58, 88), (66, 44), (104, 52), (160, 70),
               (200, 52), (206, 96), (252, 60), (290, 84), (336, 66),
               (118, 120), (252, 110)]
    for wx, wy in windows:
        cv.fill_rect(x + wx, base - wy, 4, 5, GOLD)
    cv.rect_outline(x, y, w, h, GOLD, 2)


def draw_page():
    cv = Canvas(WIDTH, HEIGHT, PAPER)

    # ---- masthead ------------------------------------------------------
    cv.fill_rect(0, 0, WIDTH, 150, NAVY)
    cv.fill_rect(0, 150, WIDTH, 4, GOLD)
    cv.draw_text_centered("THE WORLD TODAY", WIDTH // 2, 28, 7, CREAM)
    cv.draw_text_centered("FRIDAY, 4 DECEMBER 2026", WIDTH // 2, 96, 3, GOLD)
    cv.draw_text_centered(
        "KYIV / WASHINGTON / NEW DELHI / GENEVA / NAIROBI / NEW YORK",
        WIDTH // 2, 164, 2, MUTED)

    # ---- lead story ----------------------------------------------------
    # Kicker bar.
    cv.fill_rect(30, 192, 218, 26, RED)
    cv.draw_text(LEAD["kicker"], 40, 198, 2, CREAM)
    # Headline, two lines at scale 5.
    cv.draw_block(LEAD["headline"], 30, 232, 580, 5, INK, line_gap=6)
    # Summary at scale 3.
    cv.draw_block(LEAD["summary"], 30, 330, 580, 3, INK, line_gap=4)
    # Illustration on the right.
    draw_illustration(cv, 630, 192, 364, 250)
    cv.draw_text("KYIV AFTER THE OVERNIGHT STRIKES", 630, 448, 2, MUTED)

    # ---- divider -------------------------------------------------------
    cv.fill_rect(30, 478, WIDTH - 60, 3, NAVY)

    # ---- story grid ----------------------------------------------------
    card_w = 474
    card_h = 140
    xs = (30, 520)
    ys = (494, 648, 802)
    for idx, story in enumerate(STORIES):
        cx = xs[idx % 2]
        cy = ys[idx // 2]
        cv.fill_rect(cx, cy, card_w, card_h, CARD)
        cv.rect_outline(cx, cy, card_w, card_h, BORDER, 1)
        cv.fill_rect(cx, cy, 6, card_h, story["color"])
        cv.draw_text(story["kicker"], cx + 20, cy + 12, 2, story["color"])
        cv.draw_block(story["headline"], cx + 20, cy + 38, card_w - 40, 3,
                      INK, line_gap=4)
        cv.draw_block(story["summary"], cx + 20, cy + 96, card_w - 40, 2,
                      MUTED, line_gap=3)

    # ---- footer ticker -------------------------------------------------
    cv.fill_rect(0, 956, WIDTH, HEIGHT - 956, NAVY)
    cv.draw_text_centered(FOOTER_LINES[0], WIDTH // 2, 966, 2, CREAM)
    cv.draw_text_centered(FOOTER_LINES[1], WIDTH // 2, 988, 2, GOLD)

    # Outer border.
    cv.rect_outline(0, 0, WIDTH, HEIGHT, NAVY, 3)
    return cv


# ------------------------------------------------------------- PNG out ----
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(cv):
    raw = bytearray()
    stride = cv.width * 3
    for y in range(cv.height):
        raw.append(0)  # filter: none
        start = y * stride
        raw += cv.pixels[start:start + stride]
    ihdr = struct.pack(">IIBBBBB", cv.width, cv.height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    return png


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    png = encode_png(draw_page())
    if len(png) > 1048576:
        raise SystemExit("entry.png is %d bytes, over the 1 MiB cap"
                         % len(png))
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(png)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(png), WIDTH, HEIGHT))


if __name__ == "__main__":
    main()
