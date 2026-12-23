#!/usr/bin/env python3
"""Closed for Humans - a cat secretly running a Christmas bakery.

Pure standard-library picture generator.  A tiny software rasteriser
(rectangles, ellipses, polygons, thick strokes, alpha blending and a
hand-made 5x7 bitmap font) paints a warm storybook scene and writes it
as a 1024x1024 PNG using only zlib + struct.
"""

import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)


def blend(x, y, colour, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            px[i], px[i + 1], px[i + 2] = colour
        elif alpha > 0.0:
            keep = 1.0 - alpha
            px[i] = int(px[i] * keep + colour[0] * alpha)
            px[i + 1] = int(px[i + 1] * keep + colour[1] * alpha)
            px[i + 2] = int(px[i + 2] * keep + colour[2] * alpha)


def rect(x0, y0, x1, y1, colour, alpha=1.0):
    for y in range(max(0, int(y0)), min(H, int(y1))):
        for x in range(max(0, int(x0)), min(W, int(x1))):
            blend(x, y, colour, alpha)


def ellipse(cx, cy, rx, ry, colour, alpha=1.0):
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        t = (y - cy) / ry
        half = rx * math.sqrt(max(0.0, 1.0 - t * t))
        for x in range(max(0, int(cx - half)), min(W, int(cx + half) + 1)):
            blend(x, y, colour, alpha)


def circle(cx, cy, r, colour, alpha=1.0):
    ellipse(cx, cy, r, r, colour, alpha)


def ring(cx, cy, rx, ry, width, colour, alpha=1.0):
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        for x in range(max(0, int(cx - rx)), min(W, int(cx + rx) + 1)):
            d = math.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
            if abs(d - 1.0) * min(rx, ry) <= width / 2:
                blend(x, y, colour, alpha)


def polygon(points, colour, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            for x in range(max(0, int(a)), min(W, int(b) + 1)):
                blend(x, y, colour, alpha)


def line(x0, y0, x1, y1, width, colour, alpha=1.0):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, colour, alpha)


def curve(points, width, colour, alpha=1.0):
    """Quadratic-ish smooth stroke through a list of points (Catmull-Rom)."""
    pts = [points[0]] + list(points) + [points[-1]]
    for i in range(len(pts) - 3):
        p0, p1, p2, p3 = pts[i:i + 4]
        for j in range(24):
            t = j / 24
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t * t +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t ** 3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t * t +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t ** 3)
            circle(x, y, width / 2, colour, alpha)


def rounded(x0, y0, x1, y1, r, colour, alpha=1.0):
    rect(x0 + r, y0, x1 - r, y1, colour, alpha)
    rect(x0, y0 + r, x1, y1 - r, colour, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, colour, alpha)


def heart(cx, cy, s, colour, alpha=1.0):
    circle(cx - s * 0.45, cy - s * 0.25, s * 0.52, colour, alpha)
    circle(cx + s * 0.45, cy - s * 0.25, s * 0.52, colour, alpha)
    polygon([(cx - s * 0.92, cy), (cx + s * 0.92, cy), (cx, cy + s * 1.15)],
            colour, alpha)


def star(cx, cy, r, colour, alpha=1.0):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    polygon(pts, colour, alpha)


# --- tiny 5x7 bitmap font (only the glyphs the signs need) -----------------
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    " ": ["....."] * 7,
}


def text(s, cx, cy, scale, colour, alpha=1.0):
    width = len(s) * 6 * scale - scale
    x = cx - width / 2
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row, line_ in enumerate(glyph):
            for col, bit in enumerate(line_):
                if bit == "#":
                    rect(x + col * scale, cy + row * scale,
                         x + (col + 1) * scale, cy + (row + 1) * scale,
                         colour, alpha)
        x += 6 * scale


# Palette: warm browns, Christmas red / pine green, cream and gold.
CREAM = (250, 238, 205)
PAPER = (255, 248, 226)
RED = (178, 38, 44)
DARKRED = (122, 26, 34)
GREEN = (38, 94, 58)
PINE = (24, 66, 44)
GOLD = (238, 178, 66)
WOOD = (128, 79, 45)
DARKWOOD = (86, 50, 30)
ORANGE = (238, 146, 52)
DARKORANGE = (198, 102, 34)
NIGHT = (28, 44, 86)


# --- room -------------------------------------------------------------------

def draw_room():
    # Warm wall, darker towards the top; a cream arch halo behind the cat
    # keeps the hero readable even as a thumbnail.
    for y in range(0, 812):
        t = y / 812
        rect(0, y, W, y + 1,
             (int(74 + 66 * t), int(44 + 42 * t), int(38 + 30 * t)))
    ellipse(512, 470, 300, 360, (146, 96, 58))
    ellipse(512, 470, 272, 334, (196, 138, 82))
    ellipse(512, 470, 244, 308, (232, 182, 116))
    # Wooden floor with plank seams converging slightly.
    for y in range(812, H):
        t = (y - 812) / 212
        rect(0, y, W, y + 1,
             (int(112 - 34 * t), int(70 - 22 * t), int(42 - 14 * t)))
    for i in range(-4, 9):
        line(512 + i * 90, 812, 512 + i * 170, H, 4, DARKWOOD, 0.55)
    for y in (852, 902, 962):
        line(0, y, W, y, 3, DARKWOOD, 0.4)
    # Red rug with a cream border and paw-print pattern.
    ellipse(512, 952, 330, 62, DARKRED)
    ellipse(512, 952, 306, 50, RED)
    for x in (300, 430, 600, 725):
        ellipse(x, 952, 17, 12, CREAM, 0.5)
        for dx in (-18, -6, 6, 18):
            circle(x + dx, 934, 6, CREAM, 0.5)


def draw_lights():
    # Two swags of coloured string lights with a soft glow, plus garland.
    bulbs = [RED, GOLD, (84, 190, 120), (96, 168, 232), (244, 130, 170)]
    for swag, (x0, x1, sag) in enumerate(((10, 512, 96), (512, 1014, 96))):
        pts = []
        for i in range(41):
            t = i / 40
            pts.append((x0 + (x1 - x0) * t,
                        26 + sag * 4 * t * (1 - t)))
        curve(pts, 5, PINE)
        for i in range(1, 12):
            t = i / 12
            x = x0 + (x1 - x0) * t
            y = 26 + sag * 4 * t * (1 - t)
            colour = bulbs[(i + swag * 2) % len(bulbs)]
            circle(x, y + 16, 26, colour, 0.20)          # glow
            rect(x - 4, y, x + 4, y + 9, DARKWOOD)       # socket
            ellipse(x, y + 19, 10, 13, colour)
            circle(x - 3, y + 14, 3, PAPER, 0.9)
    # Pine garland along the top edge with berries.
    for x in range(16, W, 34):
        circle(x, 14 + (x // 34 % 2) * 8, 24, GREEN)
        circle(x + 8, 20 + (x // 34 % 2) * 8, 5, RED)
        circle(x - 10, 26, 4, GOLD)


def draw_oven():
    # Brick oven on the left, mouth glowing, loaves baking inside.
    rect(96, 196, 168, 420, (112, 62, 48))               # chimney
    for y in range(214, 420, 34):
        line(96, y, 168, y, 4, (80, 42, 34))
    rounded(34, 408, 316, 820, 26, (146, 82, 58))
    for row, y in enumerate(range(438, 800, 42)):
        line(40, y, 310, y, 4, (104, 56, 40), 0.8)
        for x in range(70 + (row % 2) * 44, 310, 88):
            line(x, y - 40, x, y, 4, (104, 56, 40), 0.8)
    # Arched mouth: dark rim, fire glow, loaves, flames.
    ellipse(175, 598, 104, 128, (58, 32, 26))
    rect(71, 598, 279, 742, (58, 32, 26))
    ellipse(175, 604, 88, 112, (240, 120, 34))
    rect(87, 604, 263, 730, (240, 120, 34))
    ellipse(175, 646, 70, 84, (252, 176, 62))
    rect(105, 646, 245, 724, (252, 176, 62))
    for fx, fh in ((122, 118), (160, 148), (198, 126), (228, 96)):
        polygon([(fx - 17, 722), (fx, 722 - fh), (fx + 17, 722)],
                (255, 214, 96))
    # Jars and a candle on the oven mantel.
    rounded(52, 356, 92, 408, 8, (196, 224, 238), 0.6)
    circle(72, 388, 13, RED)
    circle(64, 368, 10, GOLD)
    rounded(104, 368, 140, 408, 8, (196, 224, 238), 0.6)
    circle(122, 392, 11, GREEN)
    rect(84, 716, 266, 734, DARKWOOD)                    # oven shelf
    for lx in (126, 178, 226):                           # loaves
        ellipse(lx, 700, 34, 22, (222, 158, 82))
        for dx in (-14, 0, 14):
            line(lx + dx - 6, 690, lx + dx + 6, 682, 5, (250, 226, 170))
    ellipse(175, 618, 150, 170, (255, 150, 50), 0.10)    # spill of light
    # Wood pile and a leaning peel (long-handled paddle).
    for i, (lx, ly) in enumerate(((66, 792), (122, 792), (94, 762))):
        rounded(lx - 34, ly - 14, lx + 34, ly + 14, 13, WOOD)
        circle(lx + 30, ly, 12, (222, 184, 128))
        circle(lx + 30, ly, 6, (188, 142, 92))
    line(300, 812, 248, 560, 11, WOOD)
    ellipse(244, 540, 30, 40, (196, 146, 92))
    # Heart-shaped smoke puffs drifting from the chimney.
    for hx, hy, s, a in ((150, 168, 17, 0.85), (178, 118, 23, 0.65),
                         (218, 64, 29, 0.45)):
        heart(hx, hy, s, (250, 226, 216), a)


def draw_window():
    # Arched snowy window on the right: night sky, moon, rooftops, wreath.
    ellipse(858, 330, 128, 168, DARKWOOD)
    rect(730, 330, 986, 572, DARKWOOD)
    ellipse(858, 330, 112, 152, NIGHT)
    rect(746, 330, 970, 556, NIGHT)
    circle(916, 252, 34, (250, 240, 196))                # moon
    circle(900, 240, 30, NIGHT)
    for sx, sy in ((790, 238), (830, 300), (776, 350), (944, 348),
                   (806, 430), (934, 452), (856, 214)):
        star(sx, sy, 9, PAPER, 0.9)
    # Snowy rooftops outside.
    polygon([(746, 556), (746, 492), (824, 452), (902, 492), (902, 556)],
             (52, 66, 104))
    polygon([(860, 556), (860, 508), (922, 478), (970, 508), (970, 556)],
             (44, 58, 96))
    line(746, 492, 824, 452, 12, PAPER)
    line(824, 452, 902, 492, 12, PAPER)
    line(860, 508, 922, 478, 11, PAPER)
    line(922, 478, 970, 508, 11, PAPER)
    for wx, wy in ((800, 516), (846, 516), (910, 524)):  # lit windows
        rect(wx, wy, wx + 20, wy + 26, GOLD)
    # Falling snow.
    import random
    rng = random.Random(7)
    for _ in range(70):
        circle(rng.randint(756, 960), rng.randint(196, 548),
               rng.randint(2, 5), PAPER, 0.85)
    # Mullions and snowy sill.
    line(858, 182, 858, 556, 12, DARKWOOD)
    line(746, 382, 970, 382, 12, DARKWOOD)
    rounded(718, 552, 998, 586, 14, WOOD)
    ellipse(858, 554, 132, 11, PAPER)
    for ix in (760, 820, 900, 956):                      # icicles
        polygon([(ix - 8, 578), (ix + 8, 578), (ix, 578 + 34 + ix % 3 * 9)],
                (214, 236, 250), 0.9)
    # Holly wreath hanging on the glass.
    ring(858, 300, 62, 62, 30, GREEN)
    ring(858, 300, 62, 62, 14, PINE, 0.7)
    for ang in range(0, 360, 30):
        bx = 858 + 62 * math.cos(math.radians(ang))
        by = 300 + 62 * math.sin(math.radians(ang))
        circle(bx, by, 8, RED)
        circle(bx - 3, by - 3, 3, PAPER, 0.8)
    polygon([(858, 366), (826, 344), (830, 382)], RED)   # bow
    polygon([(858, 366), (890, 344), (886, 382)], RED)
    circle(858, 364, 10, DARKRED)


def draw_clock_and_menu():
    # Wall clock striking midnight - the humans are long gone.
    circle(318, 162, 52, DARKWOOD)
    circle(318, 162, 44, CREAM)
    for ang in range(0, 360, 30):
        x = 318 + 35 * math.cos(math.radians(ang))
        y = 162 + 35 * math.sin(math.radians(ang))
        circle(x, y, 4, DARKWOOD)
    line(318, 162, 318, 130, 8, DARKWOOD)                 # both hands up
    line(318, 162, 330, 134, 6, RED)
    circle(318, 162, 7, GOLD)
    # Chalk menu board with paw-print prices, on the wall by the chimney.
    rounded(176, 238, 312, 394, 10, DARKWOOD)
    rounded(188, 250, 300, 382, 6, (44, 62, 54))
    text("MEOW", 244, 260, 4, GOLD)
    text("MENU", 244, 294, 4, GOLD)
    for i, item in enumerate(("PIE", "CAKE", "BUN")):
        y = 334 + i * 20
        text(item, 224, y, 2, PAPER)
        ellipse(280, y + 8, 8, 6, PAPER, 0.85)           # price = one paw
        for dx in (-8, -3, 3, 8):
            circle(280 + dx, y - 1, 3, PAPER, 0.85)


# --- baked goods --------------------------------------------------------------

def gingerbread(cx, cy, s, icing=PAPER):
    brown = (166, 102, 52)
    circle(cx, cy - s * 0.72, s * 0.34, brown)           # head
    rounded(cx - s * 0.30, cy - s * 0.42, cx + s * 0.30, cy + s * 0.42,
            int(s * 0.26), brown)                        # body
    line(cx - s * 0.28, cy - s * 0.28, cx - s * 0.78, cy - s * 0.52,
         s * 0.34, brown)                                # arms
    line(cx + s * 0.28, cy - s * 0.28, cx + s * 0.78, cy - s * 0.52,
         s * 0.34, brown)
    line(cx - s * 0.16, cy + s * 0.36, cx - s * 0.42, cy + s * 0.86,
         s * 0.36, brown)                                # legs
    line(cx + s * 0.16, cy + s * 0.36, cx + s * 0.42, cy + s * 0.86,
         s * 0.36, brown)
    circle(cx - s * 0.12, cy - s * 0.78, s * 0.055, icing)
    circle(cx + s * 0.12, cy - s * 0.78, s * 0.055, icing)
    curve([(cx - s * 0.13, cy - s * 0.62), (cx, cy - s * 0.54),
           (cx + s * 0.13, cy - s * 0.62)], max(2, s * 0.07), icing)
    for i, c in enumerate((RED, GREEN, GOLD)):           # buttons
        circle(cx, cy - s * 0.22 + i * s * 0.24, s * 0.085, c)


def mince_pie(cx, cy, s):
    ellipse(cx, cy, s, s * 0.62, (214, 152, 84))
    ellipse(cx, cy - s * 0.14, s * 0.86, s * 0.50, (236, 184, 106))
    star(cx, cy - s * 0.20, s * 0.34, (250, 232, 190))
    circle(cx, cy - s * 0.20, s * 0.10, RED)


def croissant(cx, cy, s):
    for dx, r in ((-0.72, 0.34), (-0.38, 0.48), (0, 0.56),
                  (0.38, 0.48), (0.72, 0.34)):
        ellipse(cx + dx * s, cy + abs(dx) * s * 0.30, r * s, r * s * 0.78,
                (226, 164, 86))
    for dx in (-0.38, 0, 0.38):
        curve([(cx + dx * s - 8, cy - s * 0.30), (cx + dx * s, cy),
               (cx + dx * s - 8, cy + s * 0.30)], 5, (184, 118, 56))


def steam(cx, cy, s=1.0, alpha=0.75):
    for dx in (-16, 14):
        curve([(cx + dx, cy), (cx + dx - 12 * s, cy - 26 * s),
               (cx + dx + 10 * s, cy - 50 * s), (cx + dx - 4 * s, cy - 76 * s)],
              6 * s, PAPER, alpha)


def candle(cx, cy, s=1.0):
    rounded(cx - 13 * s, cy, cx + 13 * s, cy + 52 * s, int(6 * s), RED)
    rect(cx - 13 * s, cy + 14 * s, cx + 13 * s, cy + 22 * s, PAPER, 0.85)
    ellipse(cx, cy - 16 * s, 9 * s, 17 * s, (255, 196, 84))
    ellipse(cx, cy - 12 * s, 4.5 * s, 9 * s, (255, 240, 190))
    circle(cx, cy - 14 * s, 34 * s, (255, 190, 90), 0.14)


# --- the secret baker ---------------------------------------------------------

def paw_print(cx, cy, s, colour, alpha=0.8):
    ellipse(cx, cy, s, s * 0.78, colour, alpha)
    for dx, dy in ((-1.05, -0.75), (-0.38, -1.05), (0.38, -1.05), (1.05, -0.75)):
        circle(cx + dx * s, cy + dy * s, s * 0.34, colour, alpha)


def draw_cat():
    # Tail curling up beside the counter, striped, cream tip.
    curve([(648, 760), (742, 730), (776, 620), (742, 520), (700, 492)],
          46, ORANGE)
    for tx, ty in ((758, 668), (766, 596), (738, 532)):
        line(tx - 20, ty + 12, tx + 20, ty - 12, 13, DARKORANGE)
    circle(698, 490, 25, CREAM)
    # Torso behind the counter.
    ellipse(512, 652, 178, 196, ORANGE)
    ellipse(512, 700, 128, 140, (250, 196, 128))
    # Left arm reaching out with a tray of gingerbread men.
    line(392, 592, 306, 548, 66, ORANGE)
    line(352, 572, 330, 560, 14, DARKORANGE)
    ellipse(292, 532, 128, 27, (92, 66, 52))             # tray shadow edge
    ellipse(292, 524, 128, 27, (206, 198, 188))
    ellipse(292, 520, 112, 21, (232, 226, 214))
    for gx, gs in ((216, 40), (292, 48), (368, 40)):
        gingerbread(gx, 462, gs)
    steam(292, 408, 0.8, 0.55)
    ellipse(300, 552, 34, 26, CREAM)                     # paw under tray
    for dx in (-20, 0, 20):
        circle(300 + dx, 534, 11, CREAM)
    # Right arm raised: caught in the act, paw up in a "shh!".
    line(636, 596, 696, 478, 66, ORANGE)
    line(668, 536, 690, 516, 14, DARKORANGE)
    ellipse(706, 446, 42, 50, CREAM)                     # raised paw
    for dx, dy in ((-30, -42), (-10, -52), (12, -52), (32, -40)):
        circle(706 + dx, 446 + dy, 15, CREAM)
    ellipse(706, 458, 19, 15, (244, 150, 158))           # paw pads
    for dx, dy in ((-24, -16), (-8, -24), (9, -24), (25, -15)):
        circle(706 + dx, 446 + dy, 7, (244, 150, 158))
    # Red apron with cream trim, pocket and a stowaway gingerbread.
    polygon([(428, 548), (596, 548), (632, 788), (392, 788)], RED)
    polygon([(428, 548), (596, 548), (604, 606), (420, 606)], DARKRED)
    line(448, 548, 470, 492, 17, RED)                    # straps
    line(576, 548, 554, 492, 17, RED)
    heart(432, 692, 16, CREAM, 0.9)                      # stitched heart
    heart(594, 692, 16, CREAM, 0.9)
    rounded(462, 640, 562, 728, 14, DARKRED)             # pocket
    rounded(462, 640, 562, 666, 12, CREAM)
    gingerbread(512, 620, 28)
    paw_print(452, 626, 13, PAPER, 0.65)                 # floury paw prints
    paw_print(578, 716, 11, PAPER, 0.55)
    # Green neckerchief.
    polygon([(448, 502), (576, 502), (512, 578)], GREEN)
    circle(512, 512, 17, PINE)
    star(512, 540, 13, GOLD)

    # Head: big, round and unmistakably a cat, with a dark outline so the
    # silhouette survives thumbnail size.
    ellipse(512, 388, 166, 148, (120, 62, 30))
    ellipse(512, 388, 158, 140, ORANGE)
    # Tall ears sticking out well beyond the chef hat on both sides.
    polygon([(368, 348), (344, 168), (486, 262)], (120, 62, 30))
    polygon([(656, 348), (680, 168), (538, 262)], (120, 62, 30))
    polygon([(376, 340), (358, 186), (478, 266)], ORANGE)
    polygon([(648, 340), (666, 186), (546, 266)], ORANGE)
    polygon([(392, 314), (382, 222), (452, 272)], (244, 160, 158))
    polygon([(632, 314), (642, 222), (572, 272)], (244, 160, 158))
    ellipse(512, 452, 96, 66, CREAM)                     # muzzle
    ellipse(402, 436, 34, 22, (244, 138, 130), 0.55)     # blush
    ellipse(622, 436, 34, 22, (244, 138, 130), 0.55)
    for sx in (462, 512, 562):                           # forehead stripes
        line(sx, 272, sx + (sx - 512) // 6, 306, 13, DARKORANGE)
    for sx, sy in ((372, 392), (376, 428), (652, 392), (648, 428)):
        line(sx, sy, sx + (26 if sx < 512 else -26), sy + 6, 11, DARKORANGE)
    paw_print(618, 330, 10, PAPER, 0.6)                  # flour on one cheek
    # Wide caught-in-the-act eyes looking straight at the viewer.
    for ex in (452, 572):
        ellipse(ex, 384, 37, 46, PAPER)
        ellipse(ex, 390, 21, 30, (52, 92, 54))
        ellipse(ex, 392, 11, 20, (24, 20, 18))
        circle(ex - 8, 376, 8, PAPER)
        circle(ex + 9, 404, 4, PAPER)
    curve([(414, 330), (452, 314), (490, 328)], 9, DARKORANGE)   # raised brows
    curve([(534, 328), (572, 314), (610, 330)], 9, DARKORANGE)
    polygon([(494, 438), (530, 438), (512, 458)], (226, 92, 104))  # nose
    ellipse(512, 484, 17, 21, (110, 34, 40))             # little "o" of surprise
    ellipse(512, 494, 10, 9, (240, 128, 140))
    for side in (-1, 1):                                 # whiskers
        for dy, tilt in ((-8, -16), (8, 2), (24, 20)):
            line(512 + side * 62, 452 + dy, 512 + side * 168,
                 452 + dy + tilt, 5, PAPER, 0.9)
    # Puffy chef hat with a holly sprig.
    for hx, hy, hr in ((440, 232, 62), (512, 196, 78), (584, 232, 62),
                       (476, 216, 66), (548, 216, 66)):
        circle(hx, hy, hr, PAPER)
    for hx, hy in ((452, 252), (512, 262), (572, 252)):
        curve([(hx - 34, hy), (hx, hy + 16), (hx + 34, hy)], 7,
              (216, 220, 228))
    rounded(402, 258, 622, 316, 20, PAPER)
    rect(402, 298, 622, 316, (226, 228, 234))
    for dx, dy in ((-16, 0), (0, -12), (16, 0)):         # holly on the band
        ellipse(592 + dx, 282 + dy, 17, 9, GREEN)
    circle(592, 286, 8, RED)
    circle(606, 292, 7, RED)


# --- counter and its Christmas spread -----------------------------------------

def draw_counter():
    rect(146, 716, 884, 918, (104, 62, 38))              # front
    for x in (196, 356, 516, 676):                       # recessed panels
        rounded(x, 752, x + 132, 884, 12, (88, 50, 30))
        rounded(x + 12, 764, x + 120, 872, 10, (116, 70, 42))
    rounded(128, 682, 902, 728, 14, (168, 108, 62))      # top slab
    rect(128, 716, 902, 728, (132, 80, 44))
    # Garland swag with berries and a gold star across the front.
    pts = [(170 + i * 8, 742 + 34 * math.sin(i / 86 * math.pi * 2) ** 2)
           for i in range(87)]
    curve(pts, 13, GREEN)
    for i in range(0, 87, 6):
        x, y = pts[i]
        circle(x, y + 4, 7, RED if i % 12 == 0 else GOLD)
    star(515, 806, 30, GOLD)
    star(515, 806, 19, (252, 206, 110))

    # Candy jar at the far end, candy canes poking out.
    for cx, tilt in ((158, -14), (182, 10)):
        curve([(cx, 640), (cx + tilt, 586), (cx + tilt + 22, 566),
               (cx + tilt + 40, 584)], 15, PAPER)
        for t in (0.25, 0.5, 0.75):
            circle(cx + tilt * t, 640 - 54 * t, 8, RED)
    rounded(128, 626, 212, 694, 16, (196, 224, 238), 0.55)
    for jx, jy, jc in ((150, 668, RED), (178, 652, GREEN), (196, 674, GOLD),
                       (162, 640, (244, 130, 170)), (190, 632, RED)):
        circle(jx, jy, 13, jc)
    rounded(124, 612, 216, 634, 10, GOLD)
    # Christmas pudding on a cake stand.
    line(268, 688, 268, 652, 12, (206, 198, 188))
    ellipse(268, 690, 62, 13, (222, 216, 204))
    ellipse(268, 652, 58, 13, (236, 230, 218))
    ellipse(268, 618, 56, 42, (104, 62, 40))
    ellipse(268, 592, 52, 26, PAPER)                     # icing cap
    for dx in (-38, -14, 12, 36):
        ellipse(268 + dx, 608, 11, 17, PAPER)
    for dx, dy in ((-16, -6), (0, -14), (16, -6)):
        ellipse(268 + dx, 578 + dy, 16, 8, GREEN)
    circle(268, 574, 9, RED)
    candle(352, 640, 0.9)
    # Plate of steaming mince pies.
    ellipse(428, 686, 76, 16, (222, 216, 204))
    mince_pie(392, 664, 34)
    mince_pie(462, 664, 34)
    mince_pie(427, 640, 36)
    steam(427, 596, 0.9)
    # Flour pile, rolling pin and floury paw prints mid-counter.
    ellipse(532, 684, 58, 17, PAPER, 0.92)
    paw_print(518, 680, 9, (216, 196, 168), 0.9)
    paw_print(556, 690, 7, (216, 196, 168), 0.9)
    line(502, 662, 572, 650, 24, (222, 184, 128))
    line(488, 664, 506, 662, 12, WOOD)
    line(568, 651, 588, 648, 12, WOOD)
    # Mug of cocoa with a candy cane, for the hard-working baker.
    curve([(618, 640), (630, 596), (652, 584), (666, 600)], 13, PAPER)
    for t in (0.3, 0.55, 0.8):
        circle(618 + 20 * t, 640 - 48 * t, 7, RED)
    rounded(588, 636, 650, 692, 12, GREEN)
    ellipse(619, 638, 31, 10, (110, 66, 40))
    ellipse(619, 636, 20, 7, CREAM)
    ring(654, 664, 16, 18, 9, GREEN)
    star(619, 666, 13, GOLD)
    steam(612, 622, 0.7, 0.6)
    # Basket of croissants.
    croissant(676, 618, 46)
    croissant(730, 624, 42)
    polygon([(640, 644), (762, 644), (744, 700), (658, 700)], (150, 98, 56))
    for x in range(656, 756, 22):
        line(x, 646, x - 6, 698, 6, (116, 72, 40))
    line(640, 644, 762, 644, 12, (116, 72, 40))


def draw_sign_and_mouse():
    # Hanging CLOSED sign: the humans have gone home for the night.
    line(792, 586, 800, 626, 5, DARKWOOD)
    line(930, 586, 922, 626, 5, DARKWOOD)
    rounded(756, 622, 966, 716, 16, DARKWOOD)
    rounded(768, 634, 954, 704, 12, CREAM)
    text("CLOSED", 861, 648, 5, RED)
    paw_print(861, 694, 7, DARKRED, 0.85)
    # A tiny mouse helper in a Santa hat, sweeping up the flour.
    curve([(912, 936), (962, 922), (986, 884)], 8, (226, 170, 170))
    ellipse(884, 922, 46, 34, (150, 152, 162))
    circle(842, 896, 30, (160, 162, 172))
    circle(856, 868, 17, (150, 152, 162))                # ear
    circle(856, 868, 10, (244, 180, 186))
    polygon([(818, 896), (788, 908), (820, 916)], (160, 162, 172))  # snout
    circle(790, 906, 6, (226, 110, 124))
    circle(838, 892, 6, (30, 26, 26))
    circle(836, 890, 2, PAPER)
    polygon([(820, 874), (872, 862), (896, 812)], RED)   # Santa hat
    line(818, 876, 874, 864, 15, PAPER)
    circle(898, 810, 13, PAPER)
    line(856, 924, 806, 962, 9, WOOD)                    # broom
    for dx in range(-22, 24, 9):
        line(806, 962, 788 + dx, 1000, 6, (222, 184, 104))
    ellipse(756, 992, 44, 13, PAPER, 0.85)               # swept flour pile
    ellipse(880, 958, 20, 9, (226, 170, 170))            # feet
    ellipse(922, 956, 20, 9, (226, 170, 170))


def vignette():
    for i in range(110):
        a = 0.20 * (1 - i / 110) ** 2
        rect(0, i, W, i + 1, (20, 10, 8), a)
        rect(0, H - i - 1, W, H - i, (20, 10, 8), a)
        rect(i, 0, i + 1, H, (20, 10, 8), a)
        rect(W - i - 1, 0, W - i, H, (20, 10, 8), a)


def save_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += px[y * W * 3:(y + 1) * W * 3]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    draw_room()
    draw_oven()
    draw_window()
    draw_clock_and_menu()
    draw_cat()
    draw_counter()
    draw_sign_and_mouse()
    draw_lights()
    vignette()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    save_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
