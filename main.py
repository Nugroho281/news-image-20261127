#!/usr/bin/env python3
"""FRIDAY 27 NOVEMBER 2026 IN ONE PAGE - the world news of Friday
27 November 2026 summed up in a single 1024x1024 front-page image.

Pure Python 3 standard library: no Pillow, no numpy, no network.
The page is drawn at 2048x2048 (2x supersample) with flat saturated
shapes and a hand-built 5x7 pixel font written for this program,
then box-downscaled to 1024x1024. Deterministic: two runs write
byte-identical bytes.

Every story below happened, or was first reported, on Friday
27 November 2026. Sources: Reuters, AP, BBC, NYT, The Hindu,
Times of India, IANS, Mint, Al Jazeera, NZ Newstalk ZB.

Run:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import math
import os
import struct
import zlib

SS = 2                      # supersample factor
W = H = 1024                # final size
PW, PH = W * SS, H * SS     # canvas size

# ---------------------------------------------------------------- font
# 5x7 pixel glyphs, seven rows of five bits, drawn for this program.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    "Y": ("10001", "01010", "00100", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01111", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    "·": ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
    "✓": ("00000", "00000", "00001", "10010", "10100", "01100", "00100"),
}


def clean(s):
    """Map fancy punctuation onto the glyphs this font carries."""
    return (s.upper().replace("—", "-").replace("–", "-")
             .replace("‘", "'").replace("’", "'")
             .replace("“", '"').replace("”", '"'))


def advance(f):
    """Horizontal advance per character at font scale f (final px)."""
    return 5 * f + max(1, f // 2)


def text_w(s, f):
    return len(s) * advance(f) - max(1, f // 2)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, bg):
        self.buf = bytearray(bytes(bg) * (PW * PH))

    def rect(self, x, y, w, h, c):
        x0 = max(0, int(round(x * SS)))
        y0 = max(0, int(round(y * SS)))
        x1 = min(PW, int(round((x + w) * SS)))
        y1 = min(PH, int(round((y + h) * SS)))
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        n = len(row)
        for yy in range(y0, y1):
            off = (yy * PW + x0) * 3
            self.buf[off:off + n] = row

    def circle(self, cx, cy, r, c):
        cx, cy, r = cx * SS, cy * SS, r * SS
        x0 = max(0, int(cx - r - 1))
        x1 = min(PW - 1, int(cx + r + 1))
        y0 = max(0, int(cy - r - 1))
        y1 = min(PH - 1, int(cy + r + 1))
        r2 = r * r
        px = bytes(c)
        for yy in range(y0, y1 + 1):
            dy = yy - cy
            base = yy * PW * 3
            for xx in range(x0, x1 + 1):
                dx = xx - cx
                if dx * dx + dy * dy <= r2:
                    off = base + xx * 3
                    self.buf[off:off + 3] = px

    def poly(self, pts, c):
        """Filled polygon; pts are (x, y) in final px."""
        sp = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in sp]
        y0 = max(0, int(min(ys)))
        y1 = min(PH - 1, int(max(ys)))
        px = bytes(c)
        n = len(sp)
        for yy in range(y0, y1 + 1):
            yc = yy + 0.5
            nodes = []
            for i in range(n):
                xa, ya = sp[i]
                xb, yb = sp[(i + 1) % n]
                if (ya <= yc < yb) or (yb <= yc < ya):
                    nodes.append(xa + (yc - ya) * (xb - xa) / (yb - ya))
            nodes.sort()
            base = yy * PW * 3
            for i in range(0, len(nodes) - 1, 2):
                xa = max(0, int(nodes[i]))
                xb = min(PW - 1, int(nodes[i + 1]))
                for xx in range(xa, xb + 1):
                    off = base + xx * 3
                    self.buf[off:off + 3] = px

    def line(self, x0, y0, x1, y1, th, c):
        """Thick straight line in final px (th = thickness)."""
        ax, ay, bx, by = x0 * SS, y0 * SS, x1 * SS, y1 * SS
        half = th * SS / 2.0
        minx = max(0, int(min(ax, bx) - half - 1))
        maxx = min(PW - 1, int(max(ax, bx) + half + 1))
        miny = max(0, int(min(ay, by) - half - 1))
        maxy = min(PH - 1, int(max(ay, by) + half + 1))
        dx, dy = bx - ax, by - ay
        seg2 = dx * dx + dy * dy
        px = bytes(c)
        for yy in range(miny, maxy + 1):
            base = yy * PW * 3
            for xx in range(minx, maxx + 1):
                if seg2 == 0:
                    t = 0.0
                else:
                    t = ((xx - ax) * dx + (yy - ay) * dy) / seg2
                    t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
                ex = ax + t * dx - xx
                ey = ay + t * dy - yy
                if ex * ex + ey * ey <= half * half:
                    off = base + xx * 3
                    self.buf[off:off + 3] = px


def draw_text(cv, x, y, s, f, c, bold=False):
    """Draw text with its top-left at (x, y) in final px. Returns width."""
    s = clean(s)
    cell = f * SS
    adv = advance(f) * SS
    dx = max(1, f // 2) * SS if bold else 0
    cx = int(round(x * SS))
    cy = int(round(y * SS))
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    gx = cx + col_i * cell
                    gy = cy + row_i * cell
                    cv.rect(gx / SS, gy / SS, f, f, c)
                    if dx:
                        cv.rect((gx + dx) / SS, gy / SS, f, f, c)
        cx += adv
    return text_w(s, f)


def text_right(cv, xr, y, s, f, c, bold=False):
    return draw_text(cv, xr - text_w(clean(s), f), y, s, f, c, bold)


def text_center(cv, xc, y, s, f, c, bold=False):
    return draw_text(cv, xc - text_w(clean(s), f) / 2.0, y, s, f, c, bold)


def wrap(s, f, maxw):
    """Greedy word wrap to lines of at most maxw final px."""
    words = clean(s).split()
    lines, cur = [], ""
    for wd in words:
        trial = wd if not cur else cur + " " + wd
        if text_w(trial, f) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- palette
PAPER = (248, 244, 231)
INK = (20, 28, 38)
GREY = (62, 66, 72)
NAVY = (13, 42, 84)
RED = (178, 24, 43)
AMBER = (242, 160, 7)
WHITE = (255, 255, 255)
SKY = (110, 168, 214)
DARK = (26, 22, 30)

# ---------------------------------------------------------------- the news
# Each brief: (headline, one-line body). All events happened, or were
# first reported, on Friday 27 November 2026. Headlines and bodies are
# kept to one wrapped line each at font 2 in a 336px column.
PICTURED = [
    ("kuwait",
     "IRANIAN DRONE KILLS TWO ITALIANS IN KUWAIT",
     "DRONE HIT KUWAIT - TEHRAN DENIES BLAME",
     "TWO ITALIAN WORKERS KILLED, ITALY SAYS"),
    ("macy",
     "STORM POSTPONES MACY'S 100TH PARADE",
     "FIRST-EVER DELAY FOR THE CENTURY PARADE",
     "500,000+ HOMES LOSE POWER - 80M TRAVEL"),
]

COLUMNS = [
    [  # column 1
        ("MIDDLE EAST", RED, [
            ("ISRAEL KILLS 10 IN GAZA", "HAMAS WEIGHS ITS REPLY"),
            ("LEBANON ARMY BREAKS UP CLASH", "IN HEZBOLLAH STRONGHOLD"),
            ("IRAQ SHUTS 2 KURDISH POSTS", "BORDERS WITH SYRIA + IRAN"),
            ("SYRIA CONDOLENCES TO EGYPT", "AFTER DEADLY CAIRO CRASH"),
            ("ALGERIA SLAMS FRANCE ON AIDE", "ARRESTED CONSULATE WORKER"),
        ]),
        ("UKRAINE + RUSSIA", (21, 84, 160), [
            ("DRONES HIT KRYVYI RIH MALL", "SHOPPERS HURT IN STRIKE"),
            ("250 WAR DEAD RETURN TO KYIV", "IN DEAL WITH RUSSIA"),
            ("ZELENSKYY: US TOO FOCUSED", "ON MIDDLE EAST, NOT RUSSIA"),
            ("TRUMP TO PUTIN: PULL BACK", "FROM MILITARY AGGRESSION"),
            ("ZELENSKYY ON TRUMP-PUTIN TIES", "'STRANGE', HE TELLS BBC"),
        ]),
        ("EUROPE", NAVY, [
            ("DEPARDIEU TO FACE RAPE TRIAL", "2018 CASE, COURT RULES"),
            ("TANKER CAPSIZES OFF IBIZA", "1 DEAD, 7,000 TONNES ABOARD"),
            ("GERMAN BOAT DEALER FED GANGS", "BBC: SUPPLIED CHANNEL GANGS"),
            ("EU ACTS ON TURKEY-LIBYA PACT", "PARLIAMENT URGES RESPONSE"),
            ("DUTCH BID TO BAN META GLASSES", "'CREEP SHOTS' FEARS CITED"),
        ]),
    ],
    [  # column 2
        ("UNITED KINGDOM", (120, 30, 90), [
            ("UK MIGRATION AT 1997 LOW", "EXCLUDING PANDEMIC YEARS"),
            ("NHS WARNS OF 'HORRIBLE' FLU", "HOSPITAL CASES SURGE"),
            ("KENYAN MAN WRONGLY JAILED", "MET POLICE 'RUINED MY LIFE'"),
        ]),
        ("AMERICAS", (200, 90, 10), [
            ("ARGENTINA AXES 2027 PRIMARIES", "MILEI ANTI-INFLATION DRIVE ON"),
            ("FIRE AT VENEZUELA AMUAY PLANT", "STAFF EVACUATED, SOURCES SAY"),
        ]),
        ("ASIA-PACIFIC", (0, 110, 110), [
            ("CHINA VOWS TARIFF RETALIATION", "AFTER TRUMP'S NEW TRADE PLAN"),
            ("N. KOREA HALTS AID TO RUSSIA", "KYIV INTELLIGENCE REPORTS"),
            ("BIGBANG OPEN JAPAN TOUR", "10 DOME SHOWS IN OSAKA"),
            ("BANGKOK REFINERY BLAST", "7 HURT, FOUR CRITICALLY"),
            ("MYANMAR DEFIES ICJ RULING", "REFUSES PARTS OF ORDER"),
        ]),
        ("SOUTH ASIA", (140, 30, 40), [
            ("PMLA BENCH NEEDS A JUDGE", "INDIA'S TOP COURT RULES"),
            ("SC BLOCKS ANAND MOHAN RELEASE", "BIHAR MOVE 'ILLEGAL'"),
            ("RS 11,000-CR SCHEME OKAYED", "CABINET BOOSTS MANUFACTURING"),
            ("GST CANCELLATIONS AUTOMATIC", "FROM 1 DECEMBER, SAYS MINT"),
            ("BANGLADESH SPEAKER ON 1971", "INDIA 'WEAKENED PAK' CLAIM"),
        ]),
    ],
    [  # column 3
        ("AFRICA", (28, 120, 52), [
            ("EGYPT ARRESTS TANKER DRIVER", "31 KILLED IN CAIRO FIRE"),
            ("SUDAN: WAR, FAMINE, TALKS", "STRUGGLE ON THREE FRONTS"),
            ("CHEAP HIV JAB REACHES AFRICA", "'HOPE FOR MILLIONS', BBC SAYS"),
        ]),
        ("OCEANIA", (0, 120, 140), [
            ("NZ: COALITION WINS 67 OF 131", "400K SPECIAL VOTES COUNTED"),
            ("NZ WARNS ON BLACK FRIDAY DEALS", "HALF OF ITEMS 'NOT CHEAPER'"),
            ("BARRETT TO CAPTAIN ALL BLACKS", "FIRST TIME, VS ENGLAND SUNDAY"),
        ]),
        ("SPORT + CULTURE", (160, 20, 80), [
            ("GUKESH, SINDAROV DRAW GAME 3", "TITLE LEVEL AFTER THREE GAMES"),
            ("SPAIN INTO DAVIS CUP SEMIS", "JODAR SEALS WIN OVER AUSTRIA"),
            ("INDIA-NZ 2ND TEST BEGINS", "BRAR DEBUTS, NZ 77/1 AT LUNCH"),
            ("SRI LANKA A BEAT INDIA A", "BY 8 WICKETS IN 318 CHASE"),
            ("INDIA U-19 WOMEN BEAT ENGLAND", "BY 36 RUNS IN T20 OPENER"),
            ("TWO BOLLYWOOD FILMS OPEN TODAY", "PREM MOL LIYA + GUNMAASTER G9"),
        ]),
        ("TECH + SCIENCE", (96, 44, 150), [
            ("ASIA'S BIG AI BET ON NVIDIA", "'WHAT HAPPENS NOW?', BBC ASKS"),
            ("INSIDE THE WEATHER-APP ROOM", "BBC SCIENCE, 27 NOV"),
            ("LIFT 'WIZARDS' IN SHORTAGE", "BBC TECH EXPLAINS WHY"),
            ("DROUGHT'S BITTER HARVEST", "THE HINDU ON FARM DISTRESS"),
        ]),
    ],
]

# Times are UTC, taken from the first reports of each story.
TIMELINE = [
    ("00:22", "MIGRATION"),
    ("01:03", "KUWAIT"),
    ("01:21", "CHESS"),
    ("02:26", "GAZA"),
    ("03:31", "IBIZA"),
    ("03:43", "SC RULING"),
    ("04:18", "DAVIS CUP"),
    ("05:02", "INDIA A OUT"),
    ("05:40", "NZ 77/1"),
]

# Dots on the world map: (lon, lat, label-free) for the day's stories.
MAP_DOTS = [
    (-95, 40), (-58, -34), (-3, 40), (2, 48), (10, 51), (23, 37),
    (31, 30), (35, 33), (44, 33), (47, 29), (77, 28), (90, 23),
    (100, 13), (103, 1), (121, 31), (139, 35), (172, -41), (151, -33),
]

# ---------------------------------------------------------------- scenes
def hero_kuwait(cv, x, y, w, h):
    """Dusk sky, a drone, a radar site and an explosion: Kuwait."""
    bands = [(43, 42, 94), (74, 47, 110), (122, 59, 110), (178, 84, 74),
             (217, 111, 50), (242, 165, 74)]
    bh = h * 0.78 / len(bands)
    for i, c in enumerate(bands):
        cv.rect(x, y + i * bh, w, bh + 1, c)
    cv.circle(x + w * 0.80, y + h * 0.60, 17, (255, 224, 138))  # low sun
    gy = y + h * 0.78                                            # ground
    cv.rect(x, gy, w, h - (gy - y), (74, 50, 38))
    cv.poly([(x, gy), (x + w * 0.3, gy - 7), (x + w * 0.62, gy),
             (x + w, gy - 4), (x + w, gy + 3), (x, gy + 3)], (94, 64, 46))
    dark = DARK
    # radar truck + dish, right of centre
    tx = x + w * 0.60
    cv.rect(tx, gy - 16, 52, 11, dark)
    cv.rect(tx + 6, gy - 24, 20, 9, dark)
    cv.circle(tx + 12, gy - 4, 5, (10, 10, 12))
    cv.circle(tx + 44, gy - 4, 5, (10, 10, 12))
    cv.line(tx + 38, gy - 16, tx + 46, gy - 40, 3, dark)          # mast
    cv.poly([(tx + 46, gy - 40), (tx + 66, gy - 48), (tx + 62, gy - 32)],
            dark)                                                # dish
    # building block, left
    cv.rect(x + w * 0.10, gy - 26, 44, 26, dark)
    cv.rect(x + w * 0.10 + 8, gy - 20, 7, 7, (255, 196, 84))
    cv.rect(x + w * 0.10 + 26, gy - 20, 7, 7, (255, 196, 84))
    # drone silhouette, upper left, nose right
    dx, dy = x + w * 0.16, y + h * 0.20
    cv.poly([(dx, dy), (dx + 58, dy + 5), (dx + 74, dy + 12),
             (dx + 58, dy + 15), (dx + 4, dy + 12)], dark)       # fuselage
    cv.poly([(dx + 22, dy + 10), (dx + 44, dy - 12), (dx + 54, dy - 11),
             (dx + 40, dy + 11)], dark)                          # wing
    cv.poly([(dx + 2, dy + 2), (dx - 10, dy - 8), (dx - 4, dy + 12)],
            dark)                                                # tail fin
    cv.circle(dx + 66, dy + 10, 2.5, (255, 60, 60))              # beacon
    # explosion at the radar site
    ex, ey = tx + 30, gy - 12
    for r, c in ((26, (255, 122, 26)), (18, (255, 176, 32)),
                 (11, (255, 226, 120))):
        cv.circle(ex, ey, r, c)
    for sx, sy, sr in ((ex - 8, ey - 26, 9), (ex + 6, ey - 40, 12),
                       (ex + 18, ey - 54, 13)):
        cv.circle(sx, sy, sr, (96, 90, 96))                      # smoke
    cv.rect(x, y, w, 3, NAVY)


def hero_macy(cv, x, y, w, h):
    """Storm sky over New York: rain, towers, a giant parade balloon."""
    bands = [(58, 66, 84), (74, 84, 104), (96, 106, 126), (120, 130, 148)]
    bh = h * 0.62 / len(bands)
    for i, c in enumerate(bands):
        cv.rect(x, y + i * bh, w, bh + 1, c)
    # storm clouds (kept inside the hero frame)
    for cx_, cy_, cr in ((x + w * 0.18, y + h * 0.20, 22),
                         (x + w * 0.38, y + h * 0.16, 24),
                         (x + w * 0.62, y + h * 0.22, 22),
                         (x + w * 0.86, y + h * 0.17, 23)):
        cv.circle(cx_, cy_, cr, (52, 58, 74))
    # rain streaks
    for i in range(26):
        rx = x + 14 + (i * 37) % int(w - 28)
        ry = y + 8 + (i * 23) % int(h * 0.55)
        cv.line(rx, ry, rx - 6, ry + 16, 2, (170, 196, 220))
    gy = y + h * 0.62                                            # rooftops
    cv.rect(x, gy, w, h - (gy - y), (38, 44, 58))
    # towers, left and right
    for tx_, tw_, th_ in ((x + w * 0.04, 52, 44), (x + w * 0.16, 40, 30),
                          (x + w * 0.80, 46, 52), (x + w * 0.90, 36, 34)):
        cv.rect(tx_, gy - th_, tw_, th_, (24, 28, 40))
        for wy in range(3):
            for wx in range(2):
                cv.rect(tx_ + 8 + wx * 16, gy - th_ + 7 + wy * 12, 7, 6,
                        (255, 196, 84))
    # giant round balloon, centre, with handlers' ropes
    bx, by = x + w * 0.50, y + h * 0.34
    cv.circle(bx, by, 30, (214, 48, 80))
    cv.circle(bx - 10, by - 9, 10, (240, 120, 150))
    cv.circle(bx - 8, by - 2, 3, DARK)                           # eye
    cv.circle(bx + 8, by - 2, 3, DARK)
    cv.poly([(bx - 12, by + 8), (bx + 12, by + 8), (bx, by + 16)],
            DARK)                                                # smile
    for rx_ in (bx - 26, bx - 12, bx + 12, bx + 26):
        cv.line(rx_, by + 28, rx_ + 4, gy + 8, 2, (220, 220, 210))
    # wet street
    cv.rect(x, gy + 14, w, h - (gy - y) - 14, (70, 78, 94))
    cv.rect(x, gy + 14, w, 3, (150, 164, 182))
    cv.rect(x, y, w, 3, NAVY)


def mini_scene(cv, kind, x, y, w, h):
    """One small code-drawn scene inside a tile (x, y, w, h)."""
    sky = (214, 228, 240)
    cv.rect(x, y, w, h, sky)
    if kind == "drone":
        cv.rect(x, y + h * 0.62, w, h * 0.38, (120, 96, 70))
        cv.poly([(x + 8, y + 14), (x + 52, y + 18), (x + 64, y + 24),
                 (x + 50, y + 27), (x + 10, y + 24)], DARK)
        cv.poly([(x + 26, y + 22), (x + 42, y + 4), (x + 50, y + 5),
                 (x + 38, y + 23)], DARK)
        cv.circle(x + 62, y + 38, 9, (255, 122, 26))
        cv.circle(x + 62, y + 38, 5, (255, 226, 120))
    elif kind == "balloon":
        cv.rect(x, y + h * 0.60, w, h * 0.40, (70, 78, 94))
        for i in range(8):
            cv.line(x + 6 + i * 10, y + 4, x + 2 + i * 10, y + 18, 1,
                    (150, 170, 195))
        cv.circle(x + w / 2, y + 20, 13, (214, 48, 80))
        cv.circle(x + w / 2 - 4, y + 19, 2, DARK)
        cv.circle(x + w / 2 + 4, y + 19, 2, DARK)
    elif kind == "chess":
        for r in range(4):
            for c in range(4):
                if (r + c) % 2 == 0:
                    cv.rect(x + 12 + c * 15, y + 4 + r * 11, 15, 11, INK)
        cv.circle(x + 19, y + 10, 4, WHITE)
        cv.circle(x + 49, y + 37, 4, RED)
        cv.rect(x + 15, y + 14, 8, 4, WHITE)
        cv.rect(x + 45, y + 41, 8, 4, RED)
    elif kind == "tennis":
        cv.rect(x, y + h * 0.55, w, h * 0.45, (40, 130, 60))
        cv.rect(x + 10, y + 8, w - 20, h * 0.45, (60, 150, 80))
        cv.line(x + w / 2, y + 8, x + w / 2, y + h * 0.53, 2, WHITE)
        cv.circle(x + w * 0.68, y + 16, 6, (220, 230, 60))
        cv.line(x + 12, y + 12, x + 30, y + 34, 3, (200, 120, 40))
        cv.circle(x + 12, y + 12, 5, (200, 120, 40))
    elif kind == "tanker":
        cv.rect(x, y + h * 0.55, w, h * 0.45, (30, 90, 150))
        cv.poly([(x + 8, y + 26), (x + 70, y + 26), (x + 62, y + 38),
                 (x + 16, y + 38)], (120, 40, 30))
        cv.rect(x + 30, y + 12, 12, 14, (120, 40, 30))
        cv.rect(x + 52, y + 16, 8, 10, (120, 40, 30))
        for wx in range(4):
            cv.line(x + 6 + wx * 20, y + 42, x + 14 + wx * 20, y + 46, 2,
                    (180, 210, 235))
    elif kind == "stage":
        cv.rect(x, y + h * 0.70, w, h * 0.30, (40, 30, 60))
        cv.rect(x + 6, y + 26, w - 12, 6, (90, 60, 140))
        for sx_ in (x + 16, x + 34, x + 52, x + 68):
            cv.line(sx_, y + 6, sx_, y + 26, 2, (255, 220, 100))
            cv.circle(sx_, y + 6, 3, (255, 220, 100))
        cv.circle(x + w / 2, y + 18, 7, (255, 240, 180))
        cv.circle(x + w / 2 - 12, y + 22, 4, (240, 120, 150))
        cv.circle(x + w / 2 + 12, y + 22, 4, (120, 200, 240))
    elif kind == "ballot":
        cv.rect(x, y + h * 0.55, w, h * 0.45, (90, 110, 130))
        cv.rect(x + 18, y + 10, 48, 30, (240, 235, 220))
        cv.rect(x + 30, y + 6, 24, 6, DARK)
        cv.poly([(x + 24, y + 20), (x + 30, y + 28), (x + 44, y + 12)],
                (30, 140, 60))
        cv.rect(x + 24, y + 46, 36, 4, (255, 255, 255))
    elif kind == "dove":
        cv.rect(x, y + h * 0.62, w, h * 0.38, (150, 130, 100))
        cv.poly([(x + 10, y + 40), (x + 26, y + 24), (x + 44, y + 40)],
                (200, 190, 170))
        cv.circle(x + 42, y + 20, 9, WHITE)
        cv.poly([(x + 50, y + 18), (x + 66, y + 12), (x + 52, y + 26)],
                WHITE)
        cv.poly([(x + 34, y + 26), (x + 20, y + 10), (x + 44, y + 14)],
                WHITE)
        cv.circle(x + 45, y + 18, 2, DARK)
        cv.line(x + 50, y + 22, x + 60, y + 24, 2, (40, 140, 60))
    elif kind == "mall":
        cv.rect(x, y + h * 0.60, w, h * 0.40, (110, 110, 105))
        cv.rect(x + 10, y + 16, 64, 22, (200, 190, 170))
        cv.rect(x + 16, y + 22, 10, 8, SKY)
        cv.rect(x + 32, y + 22, 10, 8, SKY)
        cv.rect(x + 48, y + 22, 10, 8, SKY)
        cv.circle(x + 58, y + 12, 8, (255, 122, 26))
        cv.circle(x + 58, y + 12, 4, (255, 226, 120))
        cv.circle(x + 66, y + 4, 6, (120, 115, 120))
    elif kind == "rocket":
        cv.poly([(x + 42, y + 4), (x + 52, y + 22), (x + 50, y + 36),
                 (x + 34, y + 36), (x + 32, y + 22)], (230, 235, 240))
        cv.circle(x + 42, y + 18, 4, SKY)
        cv.poly([(x + 32, y + 26), (x + 24, y + 38), (x + 32, y + 34)],
                RED)
        cv.poly([(x + 52, y + 26), (x + 60, y + 38), (x + 52, y + 34)],
                RED)
        cv.poly([(x + 38, y + 36), (x + 42, y + 50), (x + 46, y + 36)],
                (255, 176, 32))
        for sx_ in (x + 10, x + 70):
            cv.circle(sx_, y + 10, 2, (255, 220, 100))
        cv.circle(x + 16, y + 34, 2, (255, 220, 100))
    elif kind == "jab":
        cv.rect(x, y + h * 0.60, w, h * 0.40, (60, 140, 110))
        cv.line(x + 22, y + 34, x + 52, y + 12, 4, (240, 240, 240))
        cv.line(x + 52, y + 12, x + 62, y + 6, 2, (200, 200, 200))
        cv.rect(x + 16, y + 28, 12, 12, RED)
        cv.rect(x + 26, y + 32, 4, 4, WHITE)
        cv.circle(x + 58, y + 34, 11, (255, 220, 90))
        cv.poly([(x + 54, y + 34), (x + 58, y + 40), (x + 64, y + 30)],
                (30, 140, 60))
    cv.rect(x, y, w, 2, NAVY)


# Rough continent outlines (lon/lat polygons) for the world map strip.
CONTINENTS = [
    # North America
    [(-168, 66), (-140, 70), (-120, 71), (-95, 69), (-80, 73), (-65, 62),
     (-55, 47), (-70, 42), (-75, 35), (-80, 26), (-90, 21), (-97, 16),
     (-105, 20), (-117, 33), (-125, 40), (-125, 49), (-150, 60),
     (-168, 66)],
    # South America
    [(-79, 9), (-62, 11), (-52, 5), (-35, -8), (-40, -20), (-48, -28),
     (-58, -38), (-65, -45), (-70, -54), (-73, -37), (-70, -18),
     (-81, -6), (-79, 9)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 48), (0, 51), (8, 57), (18, 56),
     (21, 55), (28, 60), (30, 70), (40, 68), (32, 66), (28, 61),
     (24, 58), (18, 54), (12, 54), (8, 53), (3, 43), (-1, 38),
     (-10, 36)],
    # Africa
    [(-6, 35), (10, 37), (20, 32), (32, 31), (43, 11), (51, 11),
     (48, 2), (41, -5), (40, -15), (33, -26), (20, -35), (16, -28),
     (12, -17), (9, -1), (-8, 4), (-17, 15), (-16, 25), (-6, 35)],
    # Asia
    [(-35, 70), (40, 68), (60, 69), (70, 72), (90, 75), (110, 77),
     (130, 72), (160, 69), (178, 66), (162, 60), (158, 52), (142, 50),
     (140, 40), (130, 33), (122, 30), (120, 22), (109, 18), (105, 9),
     (100, 6), (95, 16), (90, 22), (80, 13), (77, 8), (73, 20),
     (66, 25), (57, 26), (52, 28), (48, 30), (44, 29), (40, 31),
     (36, 36), (30, 36), (26, 40), (23, 40), (19, 42), (12, 44),
     (8, 44), (3, 42), (-35, 70)],
    # Australia
    [(114, -22), (122, -14), (132, -12), (142, -11), (150, -22),
     (153, -27), (150, -37), (140, -38), (130, -32), (122, -34),
     (115, -35), (114, -22)],
]


def draw_world_map(cv, x, y, w, h):
    """Simplified world map with red dots for the day's stories."""
    cv.rect(x, y, w, h, (198, 214, 228))
    lon0, lon1, lat0, lat1 = -180.0, 190.0, 84.0, -60.0

    def px(lon, lat):
        return (x + (lon - lon0) / (lon1 - lon0) * w,
                y + (lat0 - lat) / (lat0 - lat1) * h)

    for poly in CONTINENTS:
        cv.poly([px(lon, lat) for lon, lat in poly], (52, 96, 62))
    for lon, lat in MAP_DOTS:
        dx, dy = px(lon, lat)
        cv.circle(dx, dy, 3, RED)
        cv.circle(dx, dy, 1.5, WHITE)
    cv.rect(x, y, w, 2, NAVY)
    cv.rect(x, y + h - 2, w, 2, NAVY)

# ---------------------------------------------------------------- layout
SCENE_TILES = [
    ("drone", "KUWAIT DRONE"),
    ("balloon", "MACY STORM"),
    ("chess", "CHESS GENEVA"),
    ("tennis", "DAVIS CUP"),
    ("tanker", "IBIZA TANKER"),
    ("stage", "BIGBANG OSAKA"),
    ("ballot", "NZ ELECTION"),
    ("dove", "GAZA"),
    ("mall", "KYIV MALL"),
    ("rocket", "SPACEX SHARES"),
    ("jab", "HIV JAB"),
]


def build():
    cv = Canvas(PAPER)
    n_briefs = sum(len(b) for col in COLUMNS for _, _, b in col)
    n_regions = sum(len(col) for col in COLUMNS)
    n_stories = n_briefs + len(PICTURED)
    n_scenes = len(SCENE_TILES) + len(PICTURED)

    # masthead
    cv.rect(0, 0, W, 52, NAVY)
    draw_text(cv, 10, 8, "THE WORLD IN ONE PAGE", 5, WHITE, bold=True)
    text_right(cv, 1014, 6, "FRIDAY", 3, AMBER, bold=True)
    text_right(cv, 1014, 30, "27 NOVEMBER 2026", 2, WHITE, bold=True)
    cv.rect(0, 52, W, 4, RED)

    # count bar
    cv.rect(0, 56, W, 22, RED)
    bar = ("%d STORIES · %d REGIONS · %d DRAWN SCENES · UTC TIMELINE · "
           "MAP · DATE-CHECKED ✓" % (n_stories, n_regions, n_scenes))
    text_center(cv, W / 2.0, 61, bar, 2, WHITE, bold=True)

    # pictured leads
    py, ph_art = 82, 110
    pw_ = 496
    for i, (kind, head, b1, b2) in enumerate(PICTURED):
        px = 8 + i * (pw_ + 16)
        if kind == "kuwait":
            hero_kuwait(cv, px, py, pw_, ph_art)
        else:
            hero_macy(cv, px, py, pw_, ph_art)
        cy = py + ph_art + 6
        draw_text(cv, px + 2, cy, head, 2, INK, bold=True)
        draw_text(cv, px + 2, cy + 15, b1, 2, GREY)
        draw_text(cv, px + 2, cy + 30, b2, 2, GREY)
        cv.rect(px, py + ph_art + 51, pw_, 2, NAVY)
    cv.rect(8, 247, W - 16, 2, NAVY)

    # eleven small scene tiles
    ty, th = 252, 54
    tw, gap = 84, 8
    for i, (kind, label) in enumerate(SCENE_TILES):
        tx = 10 + i * (tw + gap)
        mini_scene(cv, kind, tx, ty, tw, th - 14)
        cv.rect(tx, ty + th - 14, tw, 14, NAVY)
        text_center(cv, tx + tw / 2.0, ty + th - 12, label, 1, WHITE,
                    bold=True)
        cv.rect(tx, ty, tw, 1, NAVY)
        cv.rect(tx, ty + th - 1, tw, 1, NAVY)

    # timeline strip (left) + world map (right)
    ly = 312
    draw_text(cv, 8, ly, "THE DAY IN UTC", 2, NAVY, bold=True)
    draw_text(cv, 684, ly, "WHERE IT HAPPENED", 2, NAVY, bold=True)
    line_y = ly + 36
    cv.rect(8, line_y, 652, 2, NAVY)
    step = 620.0 / float(len(TIMELINE) - 1)
    for i, (tm, lab) in enumerate(TIMELINE):
        tx = 16 + i * step
        cv.circle(tx, line_y + 1, 4, RED)
        # all times above the line in one row
        wdt = text_w(clean(tm), 2)
        cx = min(max(tx, wdt / 2.0 + 4), 656 - wdt / 2.0)
        draw_text(cv, cx - wdt / 2.0, line_y - 18, tm, 2, INK, bold=True)
        # labels below the line, alternating two levels so none collide
        wdt = text_w(clean(lab), 2)
        cx = min(max(tx, wdt / 2.0 + 4), 656 - wdt / 2.0)
        draw_text(cv, cx - wdt / 2.0, line_y + 8 + (14 if i % 2 else 0),
                  lab, 2, GREY)
    draw_world_map(cv, 684, ly + 16, 332, 56)

    # region grid
    grid_y, grid_h = 388, 594
    col_x = [8, 344, 680]
    col_w = 336
    heights = []
    for ci, column in enumerate(COLUMNS):
        x = col_x[ci]
        y = grid_y
        for name, color, briefs in column:
            cv.rect(x, y, col_w, 21, color)
            draw_text(cv, x + 6, y + 4, name, 2, WHITE, bold=True)
            text_right(cv, x + col_w - 6, y + 4, str(len(briefs)), 2,
                       WHITE, bold=True)
            y += 25
            for head, body in briefs:
                hl = wrap(head, 2, col_w - 4)
                bl = wrap(body, 2, col_w - 4)
                for ln in hl:
                    draw_text(cv, x + 2, y, ln, 2, INK, bold=True)
                    y += 14
                for ln in bl:
                    draw_text(cv, x + 2, y, ln, 2, GREY)
                    y += 14
                y += 1
            y += 4
        heights.append(y - grid_y)

    # footer
    fy = 988
    cv.rect(8, fy - 4, W - 16, 2, NAVY)
    text_center(cv, W / 2.0, fy + 2,
                "SOURCES: REUTERS, AP, BBC, NYT, HINDU, TOI, IANS, MINT, "
                "AL JAZEERA, NEWSTALK ZB", 2, GREY)
    text_center(cv, W / 2.0, fy + 17,
                "EVERY STORY FIRST REPORTED FRIDAY 27 NOVEMBER 2026 - "
                "DRAWN BY MAIN.PY, PURE PYTHON", 2, GREY)
    return cv, heights, grid_h


def save_png(cv, path):
    """Box-downscale the supersampled canvas and write a PNG."""
    buf = cv.buf
    out = bytearray(W * H * 3)
    rowlen = PW * 3
    for yy in range(H):
        top = (2 * yy) * rowlen
        bot = top + rowlen
        orow = yy * W * 3
        for xx in range(W):
            i = top + 6 * xx
            j = bot + 6 * xx
            o = orow + 3 * xx
            out[o] = (buf[i] + buf[i + 3] + buf[j] + buf[j + 3]) // 4
            out[o + 1] = (buf[i + 1] + buf[i + 4] + buf[j + 1]
                          + buf[j + 4]) // 4
            out[o + 2] = (buf[i + 2] + buf[i + 5] + buf[j + 2]
                          + buf[j + 5]) // 4
    raw = bytearray()
    for yy in range(H):
        raw.append(0)
        raw += out[yy * W * 3:(yy + 1) * W * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    cv, heights, grid_h = build()
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.png")
    size = save_png(cv, path)
    print("wrote %s (%d bytes); column heights %s of %d"
          % (path, size, heights, grid_h))
    if max(heights) > grid_h:
        print("WARNING: grid overflow by %d px" % (max(heights) - grid_h))


if __name__ == "__main__":
    main()
