import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from px import (CHAR, DIRT, EMIT, GRASS, H, LUSH, OUT, SAND, SCALE, W, apply_lighting, box3d, bush, draw_labels, ellipse, flowers, gatepost,
                get, hfence, hx, label, lamppost, light, mixc, outline_rect, path, put, rect, rock, shade, shadow, signboard, textured, tree,
                tufts, vfence)
import art
import px
from px import BAYER, N1, N2

rng = random.Random(7)
WALL = "#3e4a58"
WALL_HI = "#5e6e80"


def ground():
    textured(0, 0, W, H, GRASS, 1, speck=["#2a5a2e", "#5aa24c"], speck_rate=0.03)
    tufts(0, 0, W, 400, 420, "#62aa50", "#2a5a2e", 2)


def tall_grass(x0, y0, x1, y1, seed):
    r = random.Random(seed)
    rect(x0, y0, x1, y1, "#24552a")
    for row in range(y0, y1 + 3, 3):
        for x in range(x0, x1, 3):
            off = r.randint(0, 1)
            top = row - 4 - r.randint(0, 2)
            for yy in range(top, row + 1):
                c = "#3a7e3c" if yy > top + 1 else "#5aa84e"
                put(x + off, yy, c)
                put(x + off + 1, yy, "#24552a" if yy > top + 2 else "#468e42")
            put(x + off, top, "#8ad070")
    for x in range(x0, x1):
        put(x, y1, "#1a3a20")
        put(x, y1 + 1, shade(get(x, y1 + 1), 0.7))


def route():
    path(0, 16, W, 40, 5)
    for x in range(0, W, 7):
        put(x + 3, 28, "#c8a878")
        put(x, 34, "#6e5030")
    tall_grass(0, 0, 96, 11, 21)
    tall_grass(132, 0, W, 12, 22)
    tall_grass(96, 0, 132, 6, 23)
    signboard(6, 22, 34, 31, legs=True, color="#7a4a28")
    label("ROUTE 1", 20, 26.5, 6, "#ffe7a6", "small")
    rect(104, 38, 124, 46, "#c04a4a")
    rect(105, 39, 123, 45, "#d85a5a")
    rect(106, 41, 122, 43, "#f0d27a")
    outline_rect(103, 37, 125, 47)


def tiles(x0, y0, x1, y1, a, b, line, n=6):
    for y in range(y0, y1):
        for x in range(x0, x1):
            t = ((x - x0) // n + (y - y0) // n) % 2
            put(x, y, a if t else b)
            if (x - x0) % n == 0 or (y - y0) % n == 0:
                put(x, y, line)


def building():
    shadow(114, 163, 116, 4, 0.55)
    rect(0, 46, W, 162, WALL)
    tiles(6, 62, 92, 150, "#d8eeea", "#bcded8", "#a2c8c2")
    tiles(98, 62, 218, 150, "#f4e8dc", "#e8d6c6", "#d4bfae", 8)
    tiles(104, 46, 124, 62, "#f4e8dc", "#e8d6c6", "#d4bfae", 8)
    tiles(36, 150, 60, 162, "#d8eeea", "#bcded8", "#a2c8c2")
    tiles(140, 150, 166, 162, "#f4e8dc", "#e8d6c6", "#d4bfae", 8)
    rect(6, 50, 92, 62, "#cfe8e2")
    for x in range(6, 92, 4):
        rect(x, 50, x + 1, 58, "#c0ddd6")
    rect(6, 58, 92, 60, "#8ac0b8")
    rect(6, 60, 92, 62, "#5e9890")
    rect(98, 50, 104, 62, "#f2dcc8")
    rect(124, 50, 218, 62, "#f2dcc8")
    for x in list(range(98, 104, 5)) + list(range(124, 218, 5)):
        rect(x, 50, x + 1, 58, "#e6ccb4")
    rect(98, 58, 104, 60, "#d88a8a")
    rect(124, 58, 218, 60, "#d88a8a")
    rect(98, 60, 104, 62, "#a85a5e")
    rect(124, 60, 218, 62, "#a85a5e")
    rect(0, 46, 104, 50, WALL)
    rect(124, 46, W, 50, WALL)
    rect(1, 47, 103, 48, WALL_HI)
    rect(125, 47, W - 1, 48, WALL_HI)
    rect(0, 46, 6, 154, WALL)
    rect(218, 46, W, 154, WALL)
    rect(1, 47, 2, 153, WALL_HI)
    rect(222, 47, 223, 153, WALL_HI)
    rect(92, 46, 98, 106, WALL)
    rect(92, 126, 98, 154, WALL)
    rect(93, 47, 94, 105, WALL_HI)
    rect(93, 127, 94, 153, WALL_HI)
    rect(92, 106, 98, 112, "#9ab0b8")
    rect(92, 106, 98, 107, OUT)
    for (a, b) in ((0, 36), (60, 140), (166, W)):
        rect(a, 150, b, 154, WALL)
        rect(a + 1, 151, b - 1, 152, WALL_HI)
        rect(a, 154, b, 162, "#d8d0c4")
        for x in range(a, b, 8):
            rect(x, 154, x + 1, 158, "#b8ae9e")
        for x in range(a + 4, b, 8):
            rect(x, 158, x + 1, 162, "#b8ae9e")
        rect(a, 158, b, 159, "#b8ae9e")
        rect(a, 161, b, 162, "#8a8070")
        outline_rect(a - 1, 149, b + 1, 163)
    for x in (103, 124):
        rect(x, 46, x + 1, 62, OUT)
    rect(102, 46, 103, 62, "#a0b8c8")
    rect(125, 46, 126, 62, "#a0b8c8")
    outline_rect(-1, 45, 105, 47)
    outline_rect(123, 45, W + 1, 47)
    for x in (35, 60, 139, 166):
        rect(x, 150, x + 1, 163, OUT)
    rect(36, 162, 60, 166, "#c04a4a")
    rect(37, 163, 59, 165, "#d85a5a")
    outline_rect(35, 161, 61, 167)
    rect(140, 162, 166, 166, "#c04a4a")
    rect(141, 163, 165, 165, "#d85a5a")
    outline_rect(139, 161, 167, 167)
    signboard(4, 154, 32, 161, legs=False, color="#2a6a62")
    label("RECOVERY", 18, 157.5, 6, "#e0fff8", "small")
    signboard(68, 153, 132, 161, legs=False, color="#a83a4a")
    label("HEALING CENTER", 100, 157, 7, "#fff0f0", "small")
    signboard(176, 154, 210, 161, legs=False, color="#a83a4a")
    label("LOBBY", 193, 157.5, 6, "#fff0f0", "small")
    wing()
    lobby()
    light(48, 100, 70, (0.92, 1.0, 0.98), 0.9)
    light(158, 100, 80, (1.0, 0.95, 0.85), 0.95)
    light(114, 50, 20, s=0.5)


def pod(cx):
    ellipse(cx, 69, 12, 11, OUT)
    ellipse(cx, 69, 11, 10, "#8fd0cc")
    ellipse(cx, 69, 9, 8, "#a6e2dc")
    for y in range(60, 66):
        put(cx - 6 + (y - 60) // 2, y, "#e8fffa")
    rect(cx - 12, 70, cx + 13, 72, OUT)
    box3d(cx - 11, 72, 22, 6, 5, "#eef6f6", "#7aa8b0")
    rect(cx - 10, 73, cx + 10, 77, "#cfeee8")
    rect(cx - 8, 79, cx - 4, 81, "#5adca0", EMIT)
    rect(cx + 3, 79, cx + 9, 80, "#9ae0ff", EMIT)
    light(cx, 70, 16, (0.55, 1.0, 0.9), 0.55)


def wing():
    for cx in (25, 51, 77):
        pod(cx)
    for mx in (37, 63):
        rect(mx - 1, 51, mx + 3, 56, "#1a2a2a", EMIT)
        rect(mx, 52, mx + 2, 55, "#2a4a40", EMIT)
        put(mx, 54, "#5adca0", EMIT)
        put(mx + 1, 53, "#5adca0", EMIT)
        put(mx + 2, 54, "#5adca0", EMIT)
        outline_rect(mx - 2, 50, mx + 4, 57)
    rect(12, 138, 38, 150, "#3a3a44")
    for x in range(12, 38, 4):
        for y in range(138, 150):
            if (x + y) % 8 < 3:
                put(x + (y % 4), y, "#f0c030")
    rect(14, 140, 36, 148, "#2a2a34")
    rect(16, 142, 34, 146, "#3a5a6a")
    rect(24, 143, 26, 145, "#7affd8", EMIT)
    outline_rect(11, 137, 39, 151)
    light(25, 144, 14, (0.5, 1.0, 0.9), 0.5)
    box3d(72, 132, 16, 4, 12, "#e8f0f0", "#b8c8d2")
    for i, c in enumerate(["#e04a4a", "#4aa0e0", "#f0c040", "#5ac080", "#d070d0"]):
        put(74 + i * 3, 133, c)
        put(74 + i * 3, 134, shade(c, 0.7))
    rect(79, 138, 81, 145, "#8aa0ac")
    rect(38, 100, 88, 128, "#3a8a82")
    rect(40, 102, 86, 126, "#5ab0a8")
    for x in range(40, 86, 4):
        put(x, 101, "#e8fff8")
        put(x + 2, 126, "#e8fff8")
    rect(60, 108, 66, 120, "#e8fff8")
    rect(57, 111, 69, 117, "#e8fff8")


def lobby():
    for bx in range(130, 208, 7):
        rect(bx, 51, bx + 5, 52, "#7a4a28")
    for i, bx in enumerate(range(131, 207, 7)):
        c = ["#e85a6a", "#5ab0e8", "#f0c040", "#6ad08a", "#c070e0"][i % 5]
        rect(bx, 52, bx + 2, 56, c)
        put(bx, 52, "#ffffff")
        rect(bx + 3, 53, bx + 4, 56, shade(c, 0.8))
    rect(128, 56, 210, 57, "#7a4a28")
    outline_rect(127, 50, 211, 58, "#5a3a22")
    rect(106, 51, 116, 59, "#ffffff")
    rect(110, 52, 112, 58, "#e05a6a")
    rect(107, 54, 115, 56, "#e05a6a")
    outline_rect(105, 50, 117, 60)
    rect(212, 52, 216, 56, "#f4f0e0")
    put(214, 53, OUT)
    put(214, 54, OUT)
    put(215, 54, OUT)
    outline_rect(211, 51, 217, 57)
    shadow(170, 91, 44, 3, 0.6)
    box3d(128, 72, 82, 6, 12, "#f4ece4", "#d86a7a")
    rect(128, 78, 210, 79, "#f08a98")
    rect(128, 83, 210, 84, "#a84a5a")
    for dy, row in enumerate([".X.X.", "XXXXX", ".XXX.", "..X.."]):
        for dx, ch in enumerate(row):
            if ch == "X":
                put(167 + dx, 79 + dy, "#ffffff")
    rect(134, 66, 146, 73, "#2a2a34")
    rect(135, 67, 145, 72, "#7ac8f0", EMIT)
    rect(136, 68, 140, 69, "#dff4ff", EMIT)
    outline_rect(133, 65, 147, 74)
    rect(139, 74, 141, 76, "#2a2a34")
    rect(176, 73, 186, 76, "#c8a070")
    for i, c in enumerate(["#e85a6a", "#5ab0e8", "#6ad08a"]):
        rect(177 + i * 3, 70, 179 + i * 3, 75, c)
        put(177 + i * 3, 70, "#ffffff")
    rect(198, 72, 204, 74, "#f0c040")
    rect(200, 70, 202, 72, "#ffd860")
    put(201, 69, "#fff0a0")
    for (sx, sy) in ((134, 90), (158, 90), (182, 90), (134, 114), (158, 114), (182, 114)):
        cx, cy = sx + 9, sy + 15
        ellipse(cx, cy, 10, 4, OUT)
        ellipse(cx, cy, 9, 3.2, "#5a8ad0")
        ellipse(cx - 1, cy - 1, 6, 1.8, "#7aa8e8")
    for (px_, py) in ((104, 148), (212, 148)):
        shadow(px_ + 2, py, 5, 1.5, 0.6)
        rect(px_ - 3, py - 6, px_ + 4, py, "#c8603a")
        rect(px_ - 3, py - 6, px_ + 4, py - 5, "#e08050")
        outline_rect(px_ - 4, py - 7, px_ + 5, py + 1)
        ellipse(px_, py - 10, 5, 4, OUT)
        ellipse(px_, py - 10, 4, 3, "#3e8240")
        put(px_ - 2, py - 12, "#64a856")
        put(px_ + 1, py - 13, "#64a856")
    ellipse(153, 136, 12, 5, "#c87a8a")
    ellipse(153, 136, 10, 3.6, "#e8a0aa")


def corridor():
    path(0, 166, W, 184, 8, edges=False)
    path(100, 184, 124, 300, 9)
    path(0, 298, W, 318, 10)
    path(152, 166, 172, 186, 11, edges=False)
    path(48, 166, 68, 186, 12, edges=False)
    path(48, 300, 68, 322, 13, edges=False)


def ball_pit(x0, y0, x1, y1):
    shadow((x0 + x1) / 2 + 2, y1 + 1, (x1 - x0) / 2 + 2, 2, 0.6)
    rect(x0, y0, x1, y1, "#e8e0d0")
    r = random.Random(5)
    cols = ["#e85a5a", "#5ab0e8", "#f0d040", "#6ad08a", "#e080d0", "#ff9a3a"]
    for y in range(y0 + 3, y1 - 5, 2):
        for x in range(x0 + 2, x1 - 2, 2):
            c = r.choice(cols)
            rect(x, y, x + 2, y + 2, c)
            put(x, y, mixc(c, "#ffffff", 0.5))
    rect(x0, y0, x1, y0 + 2, "#5ab0e8")
    rect(x0, y1 - 5, x1, y1, "#3a80c0")
    rect(x0, y1 - 5, x1, y1 - 4, "#6ac0f8")
    rect(x0, y0, x0 + 2, y1, "#5ab0e8")
    rect(x1 - 2, y0, x1, y1, "#5ab0e8")
    outline_rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1)


def log(x0, y0, x1, y1):
    shadow((x0 + x1) / 2 + 2, y1 + 1, (x1 - x0) / 2 + 2, 2, 0.6)
    rect(x0, y0, x1, y1, "#7a4a28")
    rect(x0, y0, x1, y0 + 2, "#a8703e")
    rect(x0, y1 - 2, x1, y1, "#5a3420")
    for x in range(x0 + 3, x1, 5):
        put(x, y0 + 3, "#5a3420")
        put(x + 1, y0 + 3, "#5a3420")
    outline_rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1)
    ellipse(x0, (y0 + y1) / 2, 3, (y1 - y0) / 2 + 0.5, OUT)
    ellipse(x0, (y0 + y1) / 2, 2.2, (y1 - y0) / 2 - 0.4, "#d8a868")
    put(x0, (y0 + y1) // 2, "#8a5a32")


def yard():
    x0, y0, x1, y1 = 8, 184, 100, 296
    textured(x0, y0, x1, y1, ["#8a7a48", "#9a8a52", "#a8965a", "#b4a264"], 31, speck=["#6a5a34", "#c8b478"], speck_rate=0.05)
    for _ in range(18):
        cx, cy = rng.randrange(x0 + 6, x1 - 6), rng.randrange(y0 + 8, y1 - 6)
        ellipse(cx, cy, 4, 2, LUSH[1])
        put(cx - 1, cy - 1, LUSH[3])
    ball_pit(20, 200, 50, 226)
    log(70, 208, 88, 216)
    log(26, 256, 44, 264)
    ellipse(60, 266, 6, 2.5, "#2a2a30")
    ellipse(60, 264, 6, 3, OUT)
    ellipse(60, 264, 5, 2.2, "#3a3a44")
    ellipse(60, 264, 2.5, 1, "#8a7a48")
    for (bx, by, c) in ((72, 254, "#e85a5a"), (84, 270, "#5ab0e8"), (52, 246, "#f0d040")):
        shadow(bx + 1, by + 3, 3, 1, 0.6)
        ellipse(bx, by, 3, 3, OUT)
        ellipse(bx, by, 2.2, 2.2, c)
        put(bx - 1, by - 1, "#ffffff")
    rect(78, 238, 86, 240, "#f4ecd8")
    for (bx, by) in ((77, 237), (77, 240), (86, 237), (86, 240)):
        ellipse(bx, by, 1.6, 1.6, "#f4ecd8")
    outline_rect(76, 236, 88, 242, "#8a7a68")
    hfence(x0, x1, y0 + 4, gaps=[(48, 69)])
    vfence(x0 + 1, y0 + 4, y1 - 2)
    vfence(x1 - 4, y0 + 4, y1 - 2)
    hfence(x0, x1, y1 - 1)
    gatepost(45, y0 + 5, lamp=True)
    gatepost(70, y0 + 5, lamp=True)
    signboard(14, 172, 42, 181, legs=False, color="#7a4a28")
    label("PLAY YARD", 28, 176.5, 6, "#ffe7a6", "small")


def dummy(x, by):
    shadow(x + 3, by, 6, 2, 0.6)
    rect(x - 1, by - 14, x + 1, by, "#6a4226")
    outline_rect(x - 2, by - 15, x + 2, by + 1)
    ellipse(x, by - 10, 5, 4, OUT)
    ellipse(x, by - 10, 4, 3, "#d8b060")
    put(x - 2, by - 11, "#f0d080")
    ellipse(x, by - 17, 3.5, 3.5, OUT)
    ellipse(x, by - 17, 2.6, 2.6, "#e0c070")
    rect(x - 6, by - 12, x + 7, by - 11, "#a87838")
    put(x - 1, by - 18, OUT)
    put(x + 1, by - 18, OUT)
    put(x - 3, by - 8, "#c04a4a")
    put(x + 3, by - 8, "#c04a4a")


def field():
    x0, y0, x1, y1 = 124, 184, 216, 296
    for y in range(y0, y1):
        band = ((y - y0) // 8) % 2
        for x in range(x0, x1):
            v = N(x, y)
            put(x, y, (LUSH[1] if band else LUSH[2]) if v > 0.35 else (LUSH[0] if band else LUSH[1]))
    chalk = "#e8f0e0"
    rect(x0 + 8, 240, x1 - 8, 241, chalk)
    for a in range(0, 360, 4):
        put(170 + 14 * math.cos(math.radians(a)), 240 + 10 * math.sin(math.radians(a)), chalk)
    outline_rect(x0 + 8, y0 + 12, x1 - 8, y1 - 8, chalk)
    dummy(196, 208)
    dummy(138, 280)
    for (tx, ty) in ((182, 274), (150, 210)):
        ellipse(tx, ty, 5, 2, OUT)
        ellipse(tx, ty, 4, 1.4, "#f08a3a")
        rect(tx - 1, ty - 6, tx + 1, ty, "#f08a3a")
        outline_rect(tx - 2, ty - 7, tx + 2, ty)
    hfence(x0, x1, y0 + 4, gaps=[(152, 173)])
    vfence(x0 + 1, y0 + 4, y1 - 2)
    vfence(x1 - 4, y0 + 4, y1 - 2)
    hfence(x0, x1, y1 - 1)
    gatepost(149, y0 + 5, lamp=True)
    gatepost(174, y0 + 5, lamp=True)
    signboard(182, 172, 212, 181, legs=False, color="#7a4a28")
    label("TRAINING", 197, 176.5, 6, "#ffe7a6", "small")


def N(x, y):
    return N1[y % H, x % W] * 0.7 + N2[y % H, x % W] * 0.3


def hedge(x0, x1, y, gaps=()):
    for x in range(x0, x1):
        if any(a <= x < b for a, b in gaps):
            continue
        rect(x, y - 7, x + 1, y, "#2c6a34")
        put(x, y - 7, OUT)
        put(x, y - 6, "#4e9a48" if (x // 3) % 2 else "#3e8240")
        put(x, y - 5, "#3e8240")
        put(x, y - 1, "#1e4a26")
        put(x, y, OUT)
        put(x, y + 1, shade(get(x, y + 1), 0.65))
        if x % 5 == 0:
            put(x, y - 4, "#64a856")
    for a, b in gaps:
        for x in (a - 1, b):
            rect(x, y - 7, x + 1, y + 1, OUT)


def vhedge(x, y0, y1):
    for y in range(y0 - 7, y1):
        rect(x, y, x + 4, y + 1, "#3e8240" if (y // 3) % 2 else "#2c6a34")
        put(x - 1, y, OUT)
        put(x + 4, y, OUT)
        put(x + 1, y, "#4e9a48")
        put(x + 5, y + 2, shade(get(x + 5, y + 2), 0.7))


def sanctuary():
    x0, y0, x1, y1 = 8, 320, 108, 396
    textured(x0, y0, x1, y1, LUSH, 41, speck=["#2a5a2e", "#72b860"], speck_rate=0.03)
    flowers(x0 + 6, y0 + 8, x1 - 6, y1 - 6, 60, ["#f06a8a", "#f0d040", "#ffffff", "#c08aff", "#ff9a5a"], 9)
    ellipse(87, 372, 13, 10, OUT)
    ellipse(87, 372, 12, 9, "#2a5a9a")
    ellipse(86, 371, 10, 7, "#3a72b8")
    for (lx, ly) in ((82, 368), (92, 375), (88, 366)):
        ellipse(lx, ly, 2.2, 1.4, "#4a9a46")
        put(lx + 1, ly - 1, "#f08aa8")
    rect(80, 370, 84, 371, "#a8d0f8")
    rect(90, 377, 93, 378, "#a8d0f8")
    for (mx, my) in ((22, 344), (98, 336)):
        ellipse(mx, my, 8, 5, OUT)
        ellipse(mx, my, 7, 4.2, "#7a5a3a")
        ellipse(mx - 1, my - 1, 5, 2.6, "#9a7448")
        ellipse(mx, my + 1, 3, 2.6, OUT)
        ellipse(mx, my + 1.4, 2.2, 1.8, "#1a1018")
    for (sx, sy) in ((40, 386), (64, 388)):
        rect(sx, sy, sx + 10, sy + 3, "#a8a090")
        outline_rect(sx - 1, sy - 1, sx + 11, sy + 4)
    tree(20, 390, 7, 44)
    hedge(x0, x1, y0 + 6, gaps=[(48, 69)])
    vhedge(x0, y0 + 6, y1 - 1)
    vhedge(x1 - 4, y0 + 6, y1 - 1)
    hedge(x0, x1, y1)
    for gx in (46, 69):
        gatepost(gx, y0 + 7, col="#4a6a3a", hi="#6a8a4a", cap="#8ab060")
    rect(44, y0 - 14, 74, y0 - 10, "#5a8a3a")
    rect(45, y0 - 13, 73, y0 - 12, "#7aaa4a")
    outline_rect(43, y0 - 15, 75, y0 - 9)
    for fx in range(46, 74, 4):
        put(fx, y0 - 15, "#f06a8a")
        put(fx + 2, y0 - 9, "#f0d040")
    signboard(14, 308, 46, 317, legs=False, color="#4a6a3a")
    label("SANCTUARY", 30, 312.5, 6, "#f0ffd0", "small")


def pad():
    cx, cy = 164, 352
    shadow(cx + 3, cy + 5, 27, 6, 0.55)
    ellipse(cx, cy + 3, 27, 18, OUT)
    ellipse(cx, cy + 3, 26, 17, "#6a6a78")
    ellipse(cx, cy, 27, 18, OUT)
    ellipse(cx, cy, 26, 17, "#9a9aa8")
    ellipse(cx, cy, 22, 14, "#8a8a98")
    ellipse(cx, cy, 20, 12.5, "#f0c040")
    ellipse(cx, cy, 18, 11, "#8a8a98")
    rect(cx - 8, cy - 5, cx + 8, cy + 6, "#f0c040")
    rect(cx - 7, cy - 4, cx + 7, cy + 5, "#8a8a98")
    for i in range(8):
        put(cx - 7 + i, cy - 4 + i // 2, "#f0c040")
        put(cx + 6 - i, cy - 4 + i // 2, "#f0c040")
    for a in range(0, 360, 30):
        x = cx + 25 * math.cos(math.radians(a))
        y = cy + 16 * math.sin(math.radians(a))
        put(x, y, "#ffe080", EMIT)
        light(x, y, 4, (1.0, 0.9, 0.5), 0.4)


def hut():
    x0, x1 = 192, 220
    shadow(207, 345, 16, 2.5, 0.55)
    rect(x0 + 2, 326, x1 - 2, 344, "#9a6a3e")
    for y in range(326, 344, 3):
        rect(x0 + 2, y, x1 - 2, y + 1, "#6e4626")
    rect(x0 + 2, 342, x1 - 2, 344, "#5e3a20")
    outline_rect(x0 + 1, 325, x1 - 1, 345)
    rect(203, 333, 211, 344, "#5a3420")
    rect(204, 334, 210, 344, "#7a4a2a")
    put(209, 339, "#ffd23a", EMIT)
    outline_rect(202, 332, 212, 345)
    rect(195, 331, 201, 337, "#ffcf6a", EMIT)
    rect(196, 332, 200, 336, "#ffe08e", EMIT)
    rect(198, 331, 199, 337, "#7a4a28")
    outline_rect(194, 330, 202, 338)
    light(198, 336, 22, s=0.8)
    for y in range(312, 327):
        t = (y - 312) / 14
        inset = int((1 - t) * 4)
        for x in range(x0 + inset - 2, x1 - inset + 2):
            c = "#3a6a9a" if (x + (y // 3) * 3) % 6 else "#2a4a7a"
            if (y - 312) % 3 == 2:
                c = "#2a4a7a"
            put(x, y, c)
        put(x0 + inset - 3, y, OUT)
        put(x1 - inset + 2, y, OUT)
    rect(x0 + 2, 311, x1 - 2, 312, OUT)
    rect(x0 - 3, 326, x1 + 3, 327, OUT)
    signboard(186, 300, 218, 309, legs=False, color="#2a4a7a")
    label("SKY POST", 202, 304.5, 6, "#f0f4ff", "small")
    rect(126, 312, 128, 336, "#8a8a98")
    outline_rect(125, 311, 129, 337)
    for i, c in enumerate(["#f06a4a", "#ffffff", "#f06a4a", "#ffffff"]):
        rect(129 + i * 3, 313 + i // 2, 132 + i * 3, 318 - i // 2, c)
    outline_rect(128, 312, 141, 319)
    for (bx, by) in ((118, 390), (126, 392), (121, 384)):
        box3d(bx, by - 7, 8, 2, 5, "#d8b080", "#a87838")
        rect(bx + 3, by - 5, bx + 5, by, "#6a4226")


def beach():
    textured(0, 396, W, 424, SAND, 51, speck=["#b89858", "#f0dca0"], speck_rate=0.05)
    for x in range(0, W):
        put(x, 396, mixc(get(x, 396), "#4e9a48", 0.5))
    for (rx, ry, rr) in ((20, 410, 5), (40, 418, 3), (100, 408, 4)):
        rock(rx, ry, rr)
    for (sx, sy) in ((70, 406), (112, 414)):
        put(sx, sy, "#f08a7a")
        put(sx + 1, sy, "#f08a7a")
        put(sx, sy + 1, "#c05a4a")


def water():
    for y in range(420, H):
        for x in range(W):
            v = N(x, y) * 0.8 + (BAY(x, y) - 0.5) * 0.25
            c = "#1a3a6a" if v < 0.35 else "#22487a" if v < 0.55 else "#2a5888"
            put(x, y, c)
    for x in range(W):
        y = 420 + int(2 + 1.5 * math.sin(x / 6))
        rect(x, 420, x + 1, y, "#c8d8e0")
        put(x, y, "#e8f4f8")
    r = random.Random(3)
    for _ in range(70):
        x, y = r.randrange(0, W - 4), r.randrange(428, H)
        rect(x, y, x + r.randint(2, 5), y + 1, "#4a7ab0")
    for y in range(432, 500, 5):
        w = r.randint(1, 4)
        x = 60 + r.randint(-4, 4)
        rect(x - w, y, x + w, y + 1, "#c8d8f0", EMIT)


def BAY(x, y):
    return BAYER[y % 4, x % 4]


def pier():
    x0, x1 = 140, 204
    for px_ in range(x0 + 2, x1, 12):
        rect(px_, 444, px_ + 4, 452, "#4a3020")
        outline_rect(px_ - 1, 443, px_ + 5, 453)
        rect(px_ - 1, 451, px_ + 5, 452, "#8ab0d0")
    shadow((x0 + x1) / 2, 446, 34, 3, 0.6)
    rect(x0, 390, x1, 444, "#a8784a")
    for y in range(390, 444, 4):
        rect(x0, y, x1, y + 1, "#7a5232")
        rect(x0, y + 1, x1, y + 2, "#c08a58")
    r = random.Random(4)
    for y in range(390, 444, 4):
        x = x0 + r.randint(6, 40)
        rect(x, y, x + 1, y + 4, "#7a5232")
        for nx in (x0 + 3, x1 - 4):
            put(nx, y + 2, "#5a3a22")
    rect(x0, 444, x1, 448, "#6a4426")
    rect(x0, 444, x1, 445, "#8a5a32")
    outline_rect(x0 - 1, 389, x1 + 1, 449)
    for (bx, by) in ((x0 + 2, 440), (x1 - 6, 440), (x0 + 2, 400), (x1 - 6, 400)):
        rect(bx, by - 4, bx + 4, by, "#3a3446")
        rect(bx, by - 4, bx + 4, by - 3, "#6a6478")
        outline_rect(bx - 1, by - 5, bx + 5, by + 1)
    lamppost(x0 - 6, 436, 18)
    lamppost(x1 + 4, 436, 18)
    signboard(146, 380, 198, 388, legs=False, color="#2a4a7a")
    label("FERRY PIER", 172, 384, 6, "#f0f4ff", "small")


def island():
    ellipse(196, 520, 40, 14, OUT)
    ellipse(196, 520, 39, 13, "#3a6a3a")
    ellipse(194, 517, 34, 9, "#4e8a46")
    ellipse(196, 528, 40, 6, "#c8a868")
    for (tx, ty) in ((166, 512), (176, 508)):
        tree(tx, ty, 5, tx)
    rect(196, 492, 208, 514, "#f4f0ea")
    for y in range(495, 514, 7):
        rect(196, y, 208, y + 3, "#d84a4a")
    rect(196, 492, 198, 514, "#ffffff")
    outline_rect(195, 491, 209, 515)
    rect(194, 485, 210, 492, "#2a2a34")
    rect(196, 486, 208, 491, "#fff4b0", EMIT)
    outline_rect(193, 484, 211, 493)
    rect(195, 480, 209, 484, "#d84a4a")
    outline_rect(194, 479, 210, 485)
    light(202, 488, 40, (1.0, 0.92, 0.6), 1.0)
    for i in range(50):
        x = 194 - i
        for dy in range(-1 - i // 10, 2 + i // 10):
            y = 488 + dy - i // 8
            if 0 <= x < W and 0 <= y < H:
                img_mix(x, y, "#fff4c0", 0.3 * (1 - i / 50))
    signboard(146, 499, 182, 507, legs=True, color="#2a4a7a")
    label("LEAGUE ISLAND", 164, 503, 6, "#f0f4ff", "small")


def img_mix(x, y, c, t):
    px.img[y, x] = np.array(mixc(get(x, y), c, t))


def framing():
    tree(214, 312, 8, 91)
    tree(6, 312, 6, 15)
    bush(116, 324, 4, 11)
    bush(112, 396, 4, 17, "#ffd23a")
    bush(4, 166 + 18, 4, 13, "#e04a5a")
    for (lx, ly) in ((24, 182), (210, 182), (112, 300), (6, 318), (124, 396)):
        lamppost(lx, ly, 16, 0.9)


def scene():
    ground()
    route()
    corridor()
    building()
    yard()
    field()
    sanctuary()
    beach()
    water()
    pier()
    pad()
    hut()
    framing()
    island()


def main(out_dir):
    scene()
    lit = apply_lighting()
    im = Image.fromarray(lit.astype(np.uint8))
    big = im.resize((W * SCALE, H * SCALE), Image.NEAREST)
    draw_labels(ImageDraw.Draw(big))
    big.save(os.path.join(out_dir, "world.png"))
    art.write_all(os.path.join(out_dir, "sprites"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
