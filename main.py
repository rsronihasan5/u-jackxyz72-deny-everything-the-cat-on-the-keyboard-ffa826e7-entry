#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

A stdlib-only program that hand-draws one 1024x1024 picture-book frame:
an orange tabby caught sitting on a keyboard, one paw still planted on
the keys, the other raised palm-out in denial, huge innocent eyes aimed
at the viewer, while the monitor behind it glows with the gibberish
e-mail it just sent to the boss.  Everything is rasterised from scratch
(shapes + a tiny 5x7 bitmap font) at 2x and box-downsampled for smooth
edges, then written as a PNG with zlib/struct.  No assets, no network.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor
CW, CH = W * SS, H * SS
px = bytearray(CW * CH * 3)


def C(hexs):
    return (int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16))


# ---- palette -------------------------------------------------------------
INK = C("2b1a12")        # warm near-black outline
WALL_T, WALL_B = C("26355c"), C("141d38")
DESK_T, DESK_B = C("8a5a33"), C("5f3c20")
FRAME = C("1c2233")
SCREEN = C("0d2b26")
GLOW = C("7dffb0")
GLOW_DIM = C("2f9e63")
AMBER = C("ffc94d")
CAT = C("f59a3c")
CAT_D = C("d97a24")
CAT_L = C("ffb765")
CREAM = C("fff1dc")
PINK = C("ff8fa8")
WHITE = C("ffffff")
KEY = C("e8e4da")
KEY_D = C("b9b2a4")
RED = C("e5484d")
BLUE = C("6ec3ff")
YELLOW = C("ffe066")
BROWN = C("6b4423")


def blend(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def set_px(x, y, col):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        px[i:i + 3] = bytes(col)


def span(y, x0, x1, col):
    """Fill a horizontal run on supersampled row y (1024-space coords)."""
    yy = int(y * SS)
    if yy < 0 or yy >= CH:
        return
    xa = max(0, int(x0 * SS))
    xb = min(CW - 1, int(x1 * SS))
    if xb < xa:
        return
    row = bytes(col) * (xb - xa + 1)
    i = (yy * CW + xa) * 3
    px[i:i + len(row)] = row


def rect(x, y, w, h, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        xa, xb = max(0, int(x * SS)), min(CW - 1, int((x + w) * SS))
        if 0 <= yy < CH and xb >= xa:
            row = bytes(col) * (xb - xa + 1)
            i = (yy * CW + xa) * 3
            px[i:i + len(row)] = row


def rrect(x, y, w, h, r, col):
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, col)


def ellipse(cx, cy, rx, ry, col):
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
    for yy in range(y0, y1 + 1):
        if yy < 0 or yy >= CH:
            continue
        t = ((yy / SS) - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        xa = max(0, int((cx - dx) * SS))
        xb = min(CW - 1, int((cx + dx) * SS))
        if xb >= xa:
            row = bytes(col) * (xb - xa + 1)
            i = (yy * CW + xa) * 3
            px[i:i + len(row)] = row


def ring(cx, cy, rx, ry, thick, col):
    steps = max(48, int(2 * math.pi * max(rx, ry) / 3))
    for i in range(steps + 1):
        a = 2 * math.pi * i / steps
        ellipse(cx + rx * math.cos(a), cy + ry * math.sin(a),
                thick / 2, thick / 2, col)


def polygon(pts, col):
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(pts)
    for yy in range(y0, y1 + 1):
        if yy < 0 or yy >= CH:
            continue
        y = yy / SS
        nodes = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                nodes.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            xa = max(0, int(nodes[i] * SS))
            xb = min(CW - 1, int(nodes[i + 1] * SS))
            if xb >= xa:
                row = bytes(col) * (xb - xa + 1)
                j = (yy * CW + xa) * 3
                px[j:j + len(row)] = row


def line(x1, y1, x2, y2, thick, col):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / 2))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                thick / 2, thick / 2, col)


def arc(cx, cy, rx, ry, a0, a1, thick, col):
    steps = max(12, int(abs(a1 - a0) * max(rx, ry) / 3))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], thick, col)
        prev = p


def curve(pts, thick, col):
    """Quadratic-bezier-ish smooth path through control points (Catmull-Rom)."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    prev = None
    for i in range(len(p) - 3):
        for s in range(21):
            t = s / 20
            x = 0.5 * ((2 * p[i + 1][0]) + (-p[i][0] + p[i + 2][0]) * t +
                       (2 * p[i][0] - 5 * p[i + 1][0] + 4 * p[i + 2][0] - p[i + 3][0]) * t * t +
                       (-p[i][0] + 3 * p[i + 1][0] - 3 * p[i + 2][0] + p[i + 3][0]) * t ** 3)
            y = 0.5 * ((2 * p[i + 1][1]) + (-p[i][1] + p[i + 2][1]) * t +
                       (2 * p[i][1] - 5 * p[i + 1][1] + 4 * p[i + 2][1] - p[i + 3][1]) * t * t +
                       (-p[i][1] + 3 * p[i + 1][1] - 3 * p[i + 2][1] + p[i + 3][1]) * t ** 3)
            if prev:
                line(prev[0], prev[1], x, y, thick, col)
            prev = (x, y)


# ---- tiny 5x7 font -------------------------------------------------------
FONT = {
    'A': "01110 10001 10001 11111 10001 10001 10001",
    'B': "11110 10001 10001 11110 10001 10001 11110",
    'C': "01110 10001 10000 10000 10000 10001 01110",
    'D': "11100 10010 10001 10001 10001 10010 11100",
    'E': "11111 10000 10000 11110 10000 10000 11111",
    'F': "11111 10000 10000 11110 10000 10000 10000",
    'G': "01110 10001 10000 10111 10001 10001 01111",
    'H': "10001 10001 10001 11111 10001 10001 10001",
    'I': "01110 00100 00100 00100 00100 00100 01110",
    'J': "00111 00010 00010 00010 00010 10010 01100",
    'K': "10001 10010 10100 11000 10100 10010 10001",
    'L': "10000 10000 10000 10000 10000 10000 11111",
    'M': "10001 11011 10101 10101 10001 10001 10001",
    'N': "10001 11001 10101 10011 10001 10001 10001",
    'O': "01110 10001 10001 10001 10001 10001 01110",
    'P': "11110 10001 10001 11110 10000 10000 10000",
    'Q': "01110 10001 10001 10001 10101 10010 01101",
    'R': "11110 10001 10001 11110 10100 10010 10001",
    'S': "01111 10000 10000 01110 00001 00001 11110",
    'T': "11111 00100 00100 00100 00100 00100 00100",
    'U': "10001 10001 10001 10001 10001 10001 01110",
    'V': "10001 10001 10001 10001 10001 01010 00100",
    'W': "10001 10001 10001 10101 10101 10101 01010",
    'X': "10001 01010 00100 00100 00100 01010 10001",
    'Y': "10001 10001 01010 00100 00100 00100 00100",
    'Z': "11111 00001 00010 00100 01000 10000 11111",
    '0': "01110 10001 10011 10101 11001 10001 01110",
    '1': "00100 01100 00100 00100 00100 00100 01110",
    '2': "01110 10001 00001 00110 01000 10000 11111",
    '3': "11111 00010 00100 00010 00001 10001 01110",
    '4': "00010 00110 01010 10010 11111 00010 00010",
    '5': "11111 10000 11110 00001 00001 10001 01110",
    '6': "00110 01000 10000 11110 10001 10001 01110",
    '7': "11111 00001 00010 00100 01000 01000 01000",
    '8': "01110 10001 10001 01110 10001 10001 01110",
    '9': "01110 10001 10001 01111 00001 00010 01100",
    ';': "00000 00110 00110 00000 00110 00110 01000",
    ':': "00000 00110 00110 00000 00110 00110 00000",
    '!': "00100 00100 00100 00100 00100 00000 00100",
    '?': "01110 10001 00001 00110 00100 00000 00100",
    '.': "00000 00000 00000 00000 00000 00110 00110",
    "'": "00100 00100 01000 00000 00000 00000 00000",
    '-': "00000 00000 00000 01110 00000 00000 00000",
    '/': "00001 00010 00010 00100 01000 01000 10000",
    ' ': "00000 00000 00000 00000 00000 00000 00000",
}


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def text(x, y, s, scale, col, align="left"):
    if align == "center":
        x -= text_w(s, scale) / 2
    elif align == "right":
        x -= text_w(s, scale)
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split()
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(cx + gx * scale, y + gy * scale, scale, scale, col)
        cx += 6 * scale


def paw_print(cx, cy, s, col):
    ellipse(cx, cy + 0.35 * s, 0.55 * s, 0.42 * s, col)
    for dx, dy in ((-0.62, -0.25), (-0.22, -0.55), (0.22, -0.55), (0.62, -0.25)):
        ellipse(cx + dx * s, cy + dy * s, 0.20 * s, 0.27 * s, col)


# ---- scene ---------------------------------------------------------------
def draw():
    # wall + desk gradients
    for y in range(0, 720, 4):
        rect(0, y, W, 4, blend(WALL_T, WALL_B, y / 720))
    for y in range(700, H, 4):
        rect(0, y, W, 4, blend(DESK_T, DESK_B, (y - 700) / 324))
    rect(0, 696, W, 10, C("4a2f18"))
    for x in range(60, W, 190):                      # desk plank seams
        line(x, 712, x - 46, 1024, 4, blend(DESK_B, INK, 0.35))
    # screen glow halo on the wall
    for r, t in ((470, 0.10), (400, 0.14), (335, 0.18)):
        ellipse(512, 300, r, r * 0.72, blend(WALL_B, GLOW_DIM, t))

    # wall clock, 3:14 a.m. energy
    ellipse(82, 118, 64, 64, INK)
    ellipse(82, 118, 55, 55, CREAM)
    for i in range(12):
        a = i * math.pi / 6
        ellipse(82 + 45 * math.cos(a), 118 + 45 * math.sin(a), 4, 4, INK)
    line(82, 118, 82 + 26, 118 + 13, 10, INK)        # hour just past 3
    line(82, 118, 82 + 43, 118 + 9, 6, RED)          # minute on 14
    ellipse(82, 118, 7, 7, RED)

    # monitor
    rrect(148, 46, 740, 512, 26, INK)
    rrect(160, 58, 716, 488, 18, FRAME)
    rrect(182, 80, 672, 430, 10, SCREEN)
    # window dots + title bar
    for i, col in enumerate((RED, AMBER, GLOW)):
        ellipse(214 + i * 34, 108, 11, 11, col)
    text(838, 94, "MAIL", 4, GLOW_DIM, "right")
    line(182, 134, 854, 134, 4, GLOW_DIM)
    # the crime, glowing
    text(206, 152, "EMAIL SENT!", 8, AMBER)
    line(700, 176, 728, 204, 13, GLOW)               # big tick
    line(728, 204, 786, 146, 13, GLOW)
    text(206, 222, "TO: THE BOSS", 5, GLOW)
    text(512, 258, ";;;ASDF;;;", 9, GLOW, "center")
    text(206, 356, "QWERTYUIOP LKJHGFD", 4, GLOW_DIM)
    text(830, 356, "ZXCVBNM;;;;", 4, GLOW_DIM, "right")
    text(206, 396, "PPPPPPPPPPPPPPPP", 4, GLOW_DIM)
    text(838, 222, "I QUIT!", 5, RED, "right")       # the resignation
    paw_print(806, 322, 22, AMBER)                   # signed with a paw
    # monitor stand (mostly behind the cat)
    polygon([(462, 558), (562, 558), (596, 640), (428, 640)], FRAME)
    rrect(398, 632, 228, 22, 10, FRAME)
    # sticky note on the bezel: the rule that was broken
    polygon([(104, 392), (212, 378), (226, 486), (118, 500)], YELLOW)
    text(165, 408, "NO", 6, INK, "center")
    text(165, 454, "CATS!", 4, INK, "center")

    # knocked-over mug + coffee spill, left of the keyboard
    ellipse(150, 792, 104, 24, C("3d2412"))
    ellipse(132, 787, 66, 15, C("5a3517"))
    arc(128, 730, 30, 34, -1.25, 1.25, 15, RED)
    rrect(30, 692, 96, 84, 14, RED)
    rrect(30, 692, 96, 22, 10, C("c23338"))
    ellipse(78, 700, 40, 10, C("5a3517"))
    paw_print(78, 740, 20, WHITE)
    for dx, dy in ((196, 776), (226, 798), (168, 812)):
        ellipse(dx, dy, 10, 6, C("5a3517"))

    # keyboard, in slight perspective
    polygon([(64, 786), (848, 786), (884, 996), (30, 996)], INK)
    polygon([(76, 796), (838, 796), (870, 986), (44, 986)], C("333a4d"))
    rows = ["1234567890", "QWERTYUIOP", "ASDFGHJKL;", "ZXCVBNM,./"]
    for ri, row in enumerate(rows):
        ky = 808 + ri * 44
        kw = 66 + ri * 5
        x0 = 457 - (len(row) * (kw + 8) - 8) / 2
        for ki, ch in enumerate(row):
            kx = x0 + ki * (kw + 8)
            hot = ch in "ASDF;" and ri == 2
            rrect(kx, ky, kw, 36, 8, AMBER if hot else KEY)
            rrect(kx, ky + 26, kw, 10, 5, blend(AMBER if hot else KEY, INK, 0.25))
            if ch.isalpha() or ch in ";":
                text(kx + kw / 2, ky + 8, ch, 3, INK, "center")
    rrect(300, 950, 314, 30, 9, KEY)                 # spacebar
    text(457, 958, "SPACE", 2, KEY_D, "center")

    # mouse + the tail curled possessively around it
    curve([(700, 880), (830, 930), (950, 920), (964, 852), (916, 910)],
          34, CAT_D)
    curve([(700, 880), (830, 930), (950, 920), (964, 852), (916, 910)],
          24, CAT)
    for t in (0.55, 0.72, 0.88):                     # tail stripes
        pass
    ellipse(928, 856, 52, 68, INK)
    ellipse(928, 856, 45, 61, C("454e66"))
    line(928, 800, 928, 848, 5, INK)
    rrect(920, 812, 16, 30, 8, AMBER)

    # ---- the cat ---------------------------------------------------------
    # body sitting squarely ON the keyboard
    ellipse(512, 792, 252, 196, INK)
    ellipse(512, 786, 240, 186, CAT)
    ellipse(512, 838, 138, 122, CREAM)               # belly
    for dx in (-196, 196):                           # haunch stripes
        arc(512 + dx, 800, 44, 74, 2.6, 3.9, 13, CAT_D)
        arc(512 + dx, 812, 30, 54, 2.6, 3.9, 11, CAT_D)
    # planted foreleg + paw crushing the home row
    line(392, 760, 338, 856, 92, INK)
    line(392, 760, 338, 856, 78, CAT)
    ellipse(332, 872, 68, 46, INK)
    ellipse(332, 868, 60, 40, CAT_L)
    for dx in (-34, -12, 12, 34):                    # toes pressing the keys
        ellipse(332 + dx, 892, 13, 16, CAT)
        line(332 + dx, 872, 332 + dx, 892, 5, CAT_D)
    # flying keycaps the paw just launched
    for kx, ky, ch, col in ((196, 742, "A", KEY), (248, 690, "S", AMBER),
                             (150, 664, ";", KEY)):
        rrect(kx - 30, ky - 30, 60, 60, 12, INK)
        rrect(kx - 24, ky - 24, 48, 48, 9, col)
        text(kx, ky - 14, ch, 4, INK, "center")
    arc(332, 876, 92, 54, 3.6, 5.5, 7, WHITE)        # impact arcs
    arc(332, 876, 118, 70, 3.8, 5.3, 6, AMBER)

    for fx in (286, 738):                            # hind feet on the keys
        ellipse(fx, 952, 62, 38, INK)
        ellipse(fx, 948, 54, 32, CAT_L)
        for dx in (-30, -10, 10, 30):
            line(fx + dx, 932, fx + dx, 950, 5, CAT_D)
    # ears: left up, right flopped in surrender
    polygon([(292, 430), (318, 252), (452, 348)], INK)
    polygon([(306, 414), (328, 282), (430, 352)], CAT)
    polygon([(330, 388), (342, 308), (404, 354)], PINK)
    polygon([(640, 340), (806, 300), (724, 452)], INK)
    polygon([(646, 356), (778, 322), (714, 434)], CAT)
    polygon([(668, 368), (748, 344), (706, 414)], PINK)

    # head: the whole gag lives here
    ellipse(512, 552, 268, 238, INK)
    ellipse(512, 546, 256, 227, CAT)
    ellipse(512, 640, 168, 118, CREAM)               # muzzle patch
    for dx, ln in ((-70, 64), (0, 78), (70, 64)):    # forehead stripes
        line(512 + dx, 338, 512 + dx, 338 + ln, 17, CAT_D)
    for sgn in (-1, 1):                              # cheek stripes
        line(512 + sgn * 238, 560, 512 + sgn * 196, 576, 14, CAT_D)
        line(512 + sgn * 232, 612, 512 + sgn * 192, 618, 14, CAT_D)
    ellipse(330, 632, 42, 26, blend(CAT, PINK, 0.55))   # blush
    ellipse(694, 632, 42, 26, blend(CAT, PINK, 0.55))

    # raised brows: pure, wounded innocence
    arc(418, 452, 66, 40, 3.5, 5.9, 15, INK)
    arc(606, 452, 66, 40, 3.5, 5.9, 15, INK)
    # enormous eyes, pupils up and pleading, aimed at the viewer
    for cx in (418, 606):
        ellipse(cx, 548, 74, 90, INK)
        ellipse(cx, 548, 66, 82, WHITE)
        ellipse(cx, 532, 40, 52, C("3a7d4f"))        # iris
        ellipse(cx, 528, 27, 40, INK)                # pupil
        ellipse(cx - 14, 506, 13, 17, WHITE)         # highlights
        ellipse(cx + 16, 552, 7, 9, WHITE)
        arc(cx, 540, 68, 84, 3.6, 5.8, 10, INK)      # upper lid line
    # nose + tiny denying mouth
    polygon([(486, 636), (538, 636), (512, 664)], INK)
    polygon([(492, 639), (532, 639), (512, 660)], PINK)
    arc(488, 664, 26, 20, 0.3, 2.6, 9, INK)          # wobbly "w" mouth
    arc(536, 664, 26, 20, 0.5, 2.9, 9, INK)
    ellipse(512, 692, 15, 11, INK)                   # small shocked o
    ellipse(512, 692, 8, 6, C("7a2e35"))
    # whiskers
    for sgn in (-1, 1):
        for dy, tilt in ((-26, -34), (0, 0), (26, 34)):
            line(512 + sgn * 120, 648 + dy // 2,
                 512 + sgn * 300, 648 + dy + tilt // 2, 7, WHITE)
    # sweat drops of the truly innocent
    for dx, dy, s in ((-262, -150, 20), (268, -128, 16), (-288, -64, 14)):
        cx, cy = 512 + dx, 552 + dy
        polygon([(cx, cy - s * 1.5), (cx - s * 0.75, cy + s * 0.4),
                 (cx + s * 0.75, cy + s * 0.4)], BLUE)
        ellipse(cx, cy + s * 0.35, s * 0.75, s * 0.75, BLUE)
        ellipse(cx - s * 0.25, cy + s * 0.2, s * 0.22, s * 0.3, WHITE)

    # raised denying paw, palm out, toe beans to camera
    line(668, 742, 792, 636, 88, INK)
    line(668, 742, 792, 636, 74, CAT)
    ellipse(806, 612, 74, 82, INK)
    ellipse(806, 612, 65, 73, CAT_L)
    for dx, dy in ((-44, -34), (-15, -52), (15, -52), (44, -34)):
        ellipse(806 + dx, 612 + dy, 14, 19, PINK)
    ellipse(806, 634, 30, 24, PINK)

    # speech bubble: the denial, in writing
    polygon([(726, 168), (806, 128), (742, 104)], INK)
    polygon([(732, 156), (792, 126), (744, 112)], WHITE)
    rrect(648, 22, 356, 112, 44, INK)
    rrect(656, 30, 340, 96, 38, WHITE)
    text(826, 60, "WASN'T ME!", 5, INK, "center")


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = ((y * SS) * CW + x * SS) * 3
            j = (y * W + x) * 3
            for ch in range(3):
                out[j + ch] = (px[i + ch] + px[i + 3 + ch] +
                               px[i + CW * 3 + ch] +
                               px[i + CW * 3 + 3 + ch]) // 4
    return bytes(out)


def write_png(path, raw):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    rows = b"".join(b"\x00" + raw[y * W * 3:(y + 1) * W * 3]
                    for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(rows, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
