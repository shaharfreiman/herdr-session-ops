import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cast as C

W, H = 224, 528
SCALE = 2
ITEM = (18, 16)
STAFF = (12, 21)
OUT = "#1a1020"
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def hx(h):
    if not isinstance(h, str):
        return tuple(int(v) for v in h)
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in hx(c))


def mixc(a, b, t):
    a, b = hx(a), hx(b)
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


img = np.zeros((H, W, 3), float)
kind = np.zeros((H, W), np.uint8)
EMIT = 2
LIGHTS = []
LABELS = []


def put(x, y, c, k=0):
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H:
        img[y, x] = hx(c)
        kind[y, x] = k


def rect(x0, y0, x1, y1, c, k=0):
    x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(W, int(x1)), min(H, int(y1))
    if x1 > x0 and y1 > y0:
        img[y0:y1, x0:x1] = hx(c)
        kind[y0:y1, x0:x1] = k


def orect(x0, y0, x1, y1, c=OUT):
    rect(x0, y0, x1, y0 + 1, c)
    rect(x0, y1 - 1, x1, y1, c)
    rect(x0, y0, x0 + 1, y1, c)
    rect(x1 - 1, y0, x1, y1, c)


def mul(x0, y0, x1, y1, f):
    x0, y0, x1, y1 = max(0, int(x0)), max(0, int(y0)), min(W, int(x1)), min(H, int(y1))
    if x1 > x0 and y1 > y0:
        img[y0:y1, x0:x1] *= f


def ellipse(cx, cy, rx, ry, c, k=0):
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                put(x, y, c, k)


def shadow(cx, cy, rx, ry, f=0.6):
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if 0 <= x < W and 0 <= y < H and ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                img[y, x] *= f


def value_noise(seed, sc):
    r = np.random.RandomState(seed)
    g = r.rand(H // sc + 2, W // sc + 2)
    ys, xs = np.mgrid[0:H, 0:W] / sc
    x0, y0 = xs.astype(int), ys.astype(int)
    fx, fy = xs - x0, ys - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = g[y0, x0] * (1 - fx) + g[y0, x0 + 1] * fx
    b = g[y0 + 1, x0] * (1 - fx) + g[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


N1 = value_noise(3, 9)
N2 = value_noise(5, 4)


def textured(x0, y0, x1, y1, shades, seed=1, speck=None, rate=0.0):
    r = random.Random(seed)
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            v = N1[y, x] * 0.7 + N2[y, x] * 0.3 + (BAYER[y % 4, x % 4] - 0.5) * 0.18
            put(x, y, shades[min(len(shades) - 1, max(0, int(v * len(shades))))])
            if speck and r.random() < rate:
                put(x, y, r.choice(speck))


def light(x, y, r, color=(1.0, 0.78, 0.45), s=1.0):
    LIGHTS.append((x, y, r, color, s))


WARM = (1.0, 0.74, 0.42)
GREEN = (0.45, 1.0, 0.6)
FIRE = (1.0, 0.55, 0.25)
COLD = (0.6, 0.75, 1.0)


def label(text, cx, cy, size=9, color="#ffe7a6", font="title"):
    LABELS.append((text, cx, cy, size, color, font))


def plaque(x0, y0, x1, y1, text, size=7, color="#ffe7a6", bg="#4a2a1a", trim="#c9a24a"):
    rect(x0, y0, x1, y1, bg)
    rect(x0 + 1, y0 + 1, x1 - 1, y0 + 2, shade(bg, 1.35))
    rect(x0 + 1, y1 - 2, x1 - 1, y1 - 1, shade(bg, 0.7))
    orect(x0 - 1, y0 - 1, x1 + 1, y1 + 1, trim)
    orect(x0 - 2, y0 - 2, x1 + 2, y1 + 2)
    label(text, (x0 + x1) / 2, (y0 + y1) / 2, size, color, "small")


WALLPAPER = ("#4e2446", "#5e2e56", "#3e1a38")
CAP = "#2a1e30"
CAPL = "#4a3a54"
GOLD = "#c9a24a"
WOOD = ("#3a2016", "#4e2c1c", "#6a3e26")


def wallpaper(x0, y0, x1, y1, base=WALLPAPER, wains=6, seed=0):
    rect(x0, y0, x1, y1, base[0])
    for y in range(y0, y1 - wains):
        for x in range(x0, x1):
            if ((x - x0) % 6 == 3 and (y - y0) % 6 in (1, 3)) or ((x - x0) % 6 in (2, 4) and (y - y0) % 6 == 2):
                put(x, y, base[1])
            if (x - x0) % 12 == 0:
                put(x, y, base[2])
    rect(x0, y1 - wains - 1, x1, y1 - wains, GOLD)
    rect(x0, y1 - wains, x1, y1, WOOD[1])
    for x in range(x0, x1, 8):
        rect(x, y1 - wains + 1, x + 1, y1 - 1, WOOD[0])
        rect(x + 1, y1 - wains + 1, x + 2, y1 - 1, WOOD[2])
    rect(x0, y1 - 1, x1, y1, WOOD[0])
    rect(x0, y0, x1, y0 + 1, shade(base[0], 0.6))


def hcap(x0, x1, y0, y1):
    rect(x0, y0, x1, y1, CAP)
    rect(x0, y0, x1, y0 + 1, CAPL)
    rect(x0, y1 - 1, x1, y1, OUT)


def vwall(x0, x1, y0, y1, face=8):
    rect(x0, y0, x1, y1, CAP)
    rect(x0, y0, x0 + 1, y1, CAPL)
    rect(x1 - 1, y0, x1, y1, OUT)
    if face:
        rect(x0, y1, x1, y1 + face, WALLPAPER[0])
        rect(x0, y1 + face - 3, x1, y1 + face, WOOD[1])
        rect(x0, y1 + face - 4, x1, y1 + face - 3, GOLD)
        rect(x0, y1 + face - 1, x1, y1 + face, OUT)
        rect(x1 - 1, y1, x1, y1 + face, OUT)
        rect(x0, y1, x0 + 1, y1 + face, OUT)


def candle_sconce(x, y):
    rect(x - 1, y, x + 2, y + 3, GOLD)
    rect(x, y - 3, x + 1, y, "#f4ecd4")
    put(x, y - 4, "#ffd870", EMIT)
    put(x, y - 5, "#fff6c0", EMIT)
    light(x, y - 3, 16, WARM, 0.55)


def checker(x0, y0, x1, y1, a, b, s=6):
    for y in range(y0, y1):
        for x in range(x0, x1):
            put(x, y, a if ((x - x0) // s + (y - y0) // s) % 2 else b)


def box3d(x, y, w, d, h, top, front, line=OUT):
    rect(x, y, x + w, y + d, top)
    rect(x, y + d, x + w, y + d + h, front)
    rect(x, y + d, x + w, y + d + 1, shade(front, 1.2))
    orect(x - 1, y - 1, x + w + 1, y + d + h + 1, line)


SPRITE_TINT = np.array([0.9, 0.9, 1.0])


def render_grid(sp, accent=None):
    g = sp["grid"]
    h, w = len(g), len(g[0])
    pal = dict(sp["pal"])
    pal.update(accent or {})
    a = np.zeros((h + 2, w + 2), bool)
    c = np.zeros((h + 2, w + 2, 3))
    for y in range(h):
        for x in range(w):
            ch = g[y][x]
            if ch != ".":
                a[y + 1, x + 1] = True
                c[y + 1, x + 1] = hx(pal[ch])
    return outline(a, c, sp["outline"])


def outline(a, c, col=OUT):
    h, w = a.shape
    out = a.copy()
    ol = hx(col)
    for y in range(h):
        for x in range(w):
            if a[y, x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and a[yy, xx]:
                    out[y, x] = True
                    c[y, x] = ol
                    break
    return out, c


def stamp(a, c, cx, by, flip=False, emit_cols=()):
    if flip:
        a, c = a[:, ::-1], c[:, ::-1]
    h, w = a.shape
    x0, y0 = int(cx - w // 2), int(by - h + 1)
    for y in range(h):
        for x in range(w):
            if a[y, x]:
                col = tuple(int(v) for v in c[y, x])
                put(x0 + x, y0 + y, col, EMIT if col in emit_cols else 0)


def sky():
    for y in range(0, 26):
        t = y / 26
        rect(0, y, W, y + 1, mixc("#0c0a20", "#24183e", t))
    r = random.Random(4)
    for _ in range(60):
        x, y = r.randrange(W), r.randrange(0, 22)
        put(x, y, r.choice(["#ffffff", "#c8c8ff", "#8a8ab0", "#ffe8c0"]), EMIT)
    ellipse(204, 9, 6, 6, "#f4f0d0", EMIT)
    ellipse(206, 8, 5, 5, "#24183e")
    light(202, 10, 40, (0.8, 0.85, 1.0), 0.6)
    for bx, by in ((22, 6), (34, 10), (178, 5)):
        put(bx, by, "#05040a", EMIT)
        put(bx - 1, by - 1, "#05040a", EMIT)
        put(bx + 1, by - 1, "#05040a", EMIT)
        put(bx - 2, by - 1, "#05040a", EMIT)
        put(bx + 2, by - 1, "#05040a", EMIT)
    rect(0, 16, W, 24, "#1a1428")
    for x in range(0, W, 8):
        rect(x, 13, x + 4, 16, "#1a1428")
    for x in range(2, 222):
        put(x, 22, "#2a2038")
    for cx in (14, 210):
        rect(cx - 3, 4, cx + 3, 22, "#2e2236")
        rect(cx - 3, 4, cx - 2, 22, "#4a3a54")
        orect(cx - 4, 3, cx + 4, 23)
        rect(cx - 5, 2, cx + 5, 4, "#3a2e44")
        orect(cx - 6, 1, cx + 6, 5)
    rect(52, 4, 172, 19, "#2a1626")
    rect(53, 5, 171, 6, "#5a3446")
    rect(53, 17, 171, 18, "#1a0c16")
    orect(51, 3, 173, 20, GOLD)
    orect(50, 2, 174, 21)
    for x in (56, 168):
        put(x, 11, "#ffd870", EMIT)
        light(x, 11, 14, WARM, 0.6)
    label("THE GRAND GHOUL", 112, 11.5, 11, "#b8ffcc", "title")
    light(112, 12, 50, GREEN, 0.35)


def kitchen():
    x0, x1 = 8, 96
    r = random.Random(7)
    rect(x0, 30, x1, 48, "#4a4650")
    for y in range(30, 46):
        for x in range(x0, x1):
            row = (y - 30) // 4
            if (y - 30) % 4 == 0 or (x + row * 3) % 8 == 0:
                put(x, y, "#34303c")
            elif r.random() < 0.05:
                put(x, y, "#5a5664")
    rect(x0, 46, x1, 48, "#2a2630")
    for sy in (35, 41):
        rect(50, sy, 93, sy + 1, "#6a3e26")
        rect(50, sy + 1, 93, sy + 2, "#3a2016")
        for i, x in enumerate(range(52, 92, 5)):
            col = r.choice(["#5aff8a", "#ff6ad0", "#ffd04a", "#7ab8ff", "#c88aff", "#ff8a4a"])
            hgt = r.choice([3, 4])
            rect(x, sy - hgt, x + 3, sy, "#c8d8e0")
            rect(x, sy - hgt + 1, x + 3, sy, col, EMIT if i % 3 == 0 else 0)
            put(x + 1, sy - hgt - 1, "#6a4a2a")
    for x in range(12, 48, 3):
        rect(x, 30, x + 1, 32 + (x % 3), "#4a7a3a")
        put(x, 32 + (x % 3), "#6aaa4a")
    plaque(14, 35, 46, 42, "KITCHEN", 7, "#b8ffcc", "#1e2a22", "#5a8a5a")
    textured(x0, 48, x1, 104, ["#3a3e3a", "#444a44", "#4e544c", "#585e56"], 8, speck=["#2a2e2a", "#646a60"], rate=0.05)
    for y in range(48, 104):
        for x in range(x0, x1):
            if (y - 48) % 8 == 0 or (x + ((y - 48) // 8) * 5) % 10 == 0:
                img[y, x] *= 0.78
    rect(10, 92, 26, 103, "#4e2c1c")
    for x in range(10, 26, 3):
        rect(x, 92, x + 1, 103, "#3a2016")
    rect(10, 97, 26, 98, "#7a7a86")
    orect(9, 91, 27, 104)
    put(18, 95, GOLD)
    for cx in (18, 47, 76):
        cauldron(cx, 86)


def cauldron(cx, by):
    shadow(cx + 2, by, 11, 3, 0.55)
    for dx in (-6, 5):
        rect(cx + dx, by - 2, cx + dx + 2, by + 1, "#2a2a32")
    rect(cx - 5, by - 1, cx + 5, by + 1, "#ff8a2a", EMIT)
    put(cx - 3, by - 2, "#ffd060", EMIT)
    put(cx + 1, by - 2, "#ffd060", EMIT)
    put(cx - 1, by - 3, "#ff6a1a", EMIT)
    light(cx, by, 20, FIRE, 0.7)
    ellipse(cx, by - 9, 9, 7.5, OUT)
    ellipse(cx, by - 9, 8, 6.5, "#2c2c36")
    ellipse(cx - 2, by - 10, 4, 4, "#3e3e4a")
    put(cx - 4, by - 12, "#6a6a7a")
    put(cx - 5, by - 11, "#5a5a68")
    rect(cx - 8, by - 15, cx + 9, by - 13, "#4a4a56")
    ellipse(cx, by - 15, 8, 3, OUT)
    ellipse(cx, by - 15, 7, 2.2, "#5ae07a", EMIT)
    ellipse(cx - 1, by - 15.5, 4, 1.2, "#9affb0", EMIT)
    put(cx + 3, by - 16, "#e0ffe8", EMIT)
    put(cx - 3, by - 15, "#e0ffe8", EMIT)
    for i, (dx, dy) in enumerate(((-2, -20), (2, -23), (0, -26))):
        put(cx + dx, by + dy, "#8affa0", EMIT)
    rect(cx + 3, by - 24, cx + 4, by - 15, "#7a5a3a")
    light(cx, by - 15, 26, GREEN, 0.9)


def hall():
    rect(102, 30, 124, 52, "#3a2e3a")
    rect(104, 32, 122, 52, "#8a7040")
    rect(105, 33, 112, 52, "#b8944a")
    rect(114, 33, 121, 52, "#b8944a")
    rect(112, 33, 114, 52, "#4a3a22")
    for y in range(36, 50, 3):
        put(108, y, "#d8b86a")
        put(117, y, "#d8b86a")
    orect(103, 31, 123, 53)
    rect(108, 27, 118, 31, "#1a1420")
    label("UP", 113, 29.2, 5, "#ff9a5a", "small")
    put(106, 29, "#ff6a3a", EMIT)
    light(113, 30, 10, FIRE, 0.5)
    rect(102, 52, 124, 238, WOOD[1])
    for y in range(52, 238):
        for x in range(102, 124):
            if (y + (x - 102) // 7 * 5) % 10 == 0:
                put(x, y, WOOD[0])
    rect(105, 52, 121, 238, "#7a1a28")
    for y in range(52, 238):
        put(105, y, GOLD)
        put(120, y, GOLD)
        if y % 6 == 0:
            put(112, y, "#9a2a3a")
            put(113, y, "#9a2a3a")
        if y % 6 == 3:
            put(110, y, "#5a1020")
            put(115, y, "#5a1020")


def corridor():
    x0, x1 = 130, 216
    wallpaper(x0, 30, x1, 56, ("#2e2448", "#3e3060", "#241c3a"), 6)
    for i, (cx, num) in enumerate(((148, "13"), (173, "237"), (198, "404"))):
        rect(cx - 8, 34, cx + 8, 56, "#5a2a1a")
        rect(cx - 7, 35, cx + 7, 56, "#7a3a22")
        orect(cx - 7, 37, cx + 7, 45, "#5a2a1a")
        orect(cx - 7, 46, cx + 7, 55, "#5a2a1a")
        rect(cx - 6, 38, cx - 5, 44, "#9a5232")
        put(cx + 5, 47, GOLD)
        put(cx + 5, 48, "#ffe7a6")
        orect(cx - 9, 33, cx + 9, 56)
        rect(cx - 9, 32, cx + 9, 34, GOLD)
        rect(cx - 4, 38, cx + 4, 43, "#2a1408")
        orect(cx - 5, 37, cx + 5, 44, GOLD)
        label(num, cx, 40.5, 5.5, "#ffe7a6", "small")
        rect(cx - 9, 56, cx + 9, 58, "#3a2a1a")
    for x in (160, 186):
        candle_sconce(x, 42)
    rect(x0, 56, x1, 112, "#3a2a5a")
    for y in range(56, 112):
        for x in range(x0, x1):
            u, v = (x - x0) % 10, (y - 56) % 10
            if abs(u - 5) + abs(v - 5) == 4:
                put(x, y, "#4e3a78")
            elif u == 5 and v == 5:
                put(x, y, GOLD)
    for y in range(56, 112):
        put(x0 + 2, y, GOLD)
        put(x1 - 3, y, GOLD)
    armor(210, 108)


def armor(cx, by):
    shadow(cx + 1, by, 5, 2, 0.6)
    rect(cx - 3, by - 3, cx + 3, by, "#3a3a46")
    rect(cx - 2, by - 10, cx + 2, by - 3, "#9aa2b4")
    rect(cx - 3, by - 16, cx + 3, by - 10, "#b8c0d0")
    rect(cx - 2, by - 21, cx + 2, by - 16, "#c8d0de")
    rect(cx - 1, by - 19, cx + 1, by - 18, "#1a1420")
    put(cx, by - 22, "#c42a3a")
    rect(cx + 4, by - 24, cx + 5, by, "#6a5a4a")
    put(cx + 4, by - 25, "#d8dce8")


def ballroom():
    x0, x1 = 8, 96
    wallpaper(x0, 108, x1, 124, WALLPAPER, 5)
    for wx in (52,):
        rect(wx - 6, 108, wx + 6, 119, "#1a2a5a", EMIT)
        rect(wx - 5, 109, wx + 5, 119, "#3a5aa0", EMIT)
        rect(wx - 1, 108, wx, 119, "#2a1a24", EMIT)
        rect(wx - 6, 113, wx + 6, 114, "#2a1a24", EMIT)
        put(wx + 3, 110, "#f4f0d0", EMIT)
        orect(wx - 7, 107, wx + 7, 120)
        light(wx, 116, 18, COLD, 0.5)
    rect(x0, 124, x1, 222, "#5a3a22")
    for y in range(124, 222):
        for x in range(x0, x1):
            u = (x - x0 + ((y - 124) // 3) * 4) % 12
            if u == 0:
                put(x, y, "#3e2614")
            elif (y - 124) % 3 == 0:
                put(x, y, "#4a2e1a")
            elif u in (3, 7):
                put(x, y, "#6a4428")
    checker(26, 148, 86, 208, "#d8d0e0", "#2a2234", 6)
    orect(25, 147, 87, 209, GOLD)
    for y in range(148, 208):
        for x in range(26, 86):
            d = ((x - 56) / 30) ** 2 + ((y - 178) / 30) ** 2
            if d < 1:
                img[y, x] = np.array(hx("#d8d0e0") if ((x - 26) // 6 + (y - 148) // 6) % 2 else hx("#2a2234"))
    piano(10, 140)
    punch(66, 136)
    for cx in (14, 90):
        candelabra(cx, 214)
    chandelier(56, 162)
    plaque(36, 212, 76, 218, "BALLROOM", 7)


def piano(x, by):
    shadow(x + 20, by, 20, 3, 0.55)
    rect(x + 1, by - 20, x + 35, by - 8, "#14101a")
    rect(x + 2, by - 19, x + 34, by - 17, "#3a3044")
    rect(x + 3, by - 25, x + 33, by - 20, "#1e1826")
    orect(x + 2, by - 26, x + 34, by - 19)
    rect(x + 6, by - 24, x + 30, by - 21, "#f4ecd4")
    for k in range(7, 30, 3):
        rect(k, by - 24, k + 1, by - 22, "#14101a")
    rect(x + 2, by - 8, x + 34, by - 6, "#2a2234")
    rect(x + 1, by - 13, x + 35, by - 12, "#4a4058")
    for lx in (x + 3, x + 31):
        rect(lx, by - 6, lx + 2, by, "#1e1826")
    orect(x, by - 21, x + 36, by - 5)
    rect(x + 4, by - 11, x + 32, by - 10, "#f4ecd4")
    for k in range(x + 4, x + 32, 2):
        put(k, by - 11, "#14101a")
    for cx in (x + 6, x + 30):
        rect(cx, by - 30, cx + 1, by - 26, "#f4ecd4")
        put(cx, by - 31, "#ffd870", EMIT)
        light(cx, by - 30, 14, WARM, 0.5)
    rect(x + 14, by - 4, x + 22, by - 1, "#4a1a2a")
    orect(x + 13, by - 5, x + 23, by)


def punch(x, by):
    shadow(x + 14, by, 15, 2.5, 0.55)
    box3d(x, by - 12, 28, 4, 7, "#e8e2ea", "#b8aec0")
    for k in range(x, x + 28, 4):
        put(k + 1, by - 2, "#d8d0dc")
    ellipse(x + 14, by - 13, 6, 3, OUT)
    ellipse(x + 14, by - 13, 5, 2, "#5ae07a", EMIT)
    put(x + 12, by - 14, "#c8ffd0", EMIT)
    light(x + 14, by - 13, 18, GREEN, 0.7)
    for gx in (x + 4, x + 22, x + 25):
        rect(gx, by - 15, gx + 2, by - 12, "#c8d8e8")
        put(gx, by - 14, "#5ae07a")


def candelabra(cx, by):
    shadow(cx + 1, by, 3, 1.5, 0.6)
    rect(cx - 1, by - 14, cx + 1, by, GOLD)
    rect(cx - 3, by - 1, cx + 3, by, "#8a6a2a")
    rect(cx - 4, by - 14, cx + 4, by - 13, GOLD)
    for dx in (-4, 0, 3):
        rect(cx + dx, by - 17, cx + dx + 1, by - 14, "#f4ecd4")
        put(cx + dx, by - 18, "#ffd870", EMIT)
    light(cx, by - 17, 22, WARM, 0.7)


def chandelier(cx, cy):
    shadow(cx, cy + 22, 12, 3, 0.75)
    rect(cx, 124, cx + 1, cy - 6, "#4a3a2a")
    ellipse(cx, cy, 11, 4, OUT)
    ellipse(cx, cy, 10, 3, GOLD)
    ellipse(cx, cy, 6, 1.5, "#8a6a2a")
    for a in range(8):
        t = a / 8 * math.tau
        x, y = cx + math.cos(t) * 9, cy + math.sin(t) * 3
        put(x, y - 1, "#f4ecd4")
        put(x, y - 2, "#fff0a0", EMIT)
    for dx in (-3, 0, 3):
        put(cx + dx, cy + 4, "#c8e8ff", EMIT)
        put(cx + dx, cy + 5, "#9ac8ff", EMIT)
    light(cx, cy, 70, WARM, 1.0)


def gallery():
    x0, x1 = 130, 216
    wallpaper(x0, 116, x1, 136, ("#4a1a26", "#5a2432", "#3a121c"), 5)
    cols = ["#7a9ad0", "#c86a6a", "#9ac87a", "#c8a8e0"]
    for i, px in enumerate((140, 160, 180, 200)):
        portrait(px, 118, cols[i], i)
    rect(x0, 136, x1, 222, "#5a1420")
    for y in range(136, 222):
        for x in range(x0, x1):
            u, v = (x - x0) % 12, (y - 136) % 12
            if abs(u - 6) + abs(v - 6) == 5:
                put(x, y, "#7a2030")
            elif abs(u - 6) + abs(v - 6) == 0:
                put(x, y, GOLD)
    shadow(174, 184, 18, 3, 0.55)
    box3d(158, 172, 32, 5, 5, "#8a1a2a", "#5a1020")
    for lx in (160, 186):
        rect(lx, 182, lx + 2, 185, "#3a2016")
    for sx in (134, 212):
        bust(sx, 220)
    plaque(148, 211, 200, 217, "PORTRAIT GALLERY", 6, "#ffc8d0", "#3a0e18")


def portrait(cx, y0, col, i):
    rect(cx - 7, y0, cx + 7, y0 + 14, "#8a6a2a")
    rect(cx - 6, y0 + 1, cx + 6, y0 + 13, GOLD)
    rect(cx - 5, y0 + 2, cx + 5, y0 + 12, shade(col, 0.5))
    ellipse(cx, y0 + 6, 2.5, 3, "#e8e0d0")
    put(cx - 1, y0 + 6, "#1a1020")
    put(cx + 1, y0 + 6, "#1a1020")
    rect(cx - 4, y0 + 10, cx + 4, y0 + 12, shade(col, 0.8))
    if i % 2:
        rect(cx - 3, y0 + 2, cx + 3, y0 + 4, "#2a1a14")
    orect(cx - 8, y0 - 1, cx + 8, y0 + 15)
    put(cx, y0 - 3, "#ffd870", EMIT)
    light(cx, y0 + 6, 16, WARM, 0.55)


def bust(cx, by):
    shadow(cx + 1, by, 4, 1.5, 0.6)
    rect(cx - 3, by - 7, cx + 3, by, "#6a6474")
    rect(cx - 3, by - 7, cx - 2, by, "#8a8494")
    ellipse(cx, by - 11, 3, 3.5, "#c8c4d0")
    put(cx - 1, by - 11, "#4a4454")
    put(cx + 1, by - 11, "#4a4454")
    orect(cx - 4, by - 8, cx + 4, by + 1)


def lobby():
    x0, x1 = 8, 216
    rect(x0, 238, x1, 304, "#4a4458")
    for y in range(238, 304):
        for x in range(x0, x1):
            t = ((x - x0) // 8 + (y - 238) // 8) % 2
            put(x, y, "#5a5468" if t else "#3a3448")
            if (x - x0) % 8 == 0 or (y - 238) % 8 == 0:
                put(x, y, "#2e2a3a")
    r = random.Random(12)
    for _ in range(80):
        x, y = r.randrange(x0, x1), r.randrange(238, 304)
        put(x, y, "#6e687e")
    rect(102, 238, 124, 304, "#7a1a28")
    for y in range(238, 304):
        put(102, y, GOLD)
        put(123, y, GOLD)
        if y % 6 == 0:
            put(112, y, "#9a2a3a")
            put(113, y, "#9a2a3a")
    wallpaper(x0, 226, 34, 238, WALLPAPER, 4)
    wallpaper(70, 226, 96, 238, WALLPAPER, 4)
    wallpaper(130, 226, x1, 238, WALLPAPER, 4)
    rect(34, 222, 70, 238, "#5a3a22")
    for y in range(222, 238):
        for x in range(34, 70):
            if (x + ((y - 222) // 3) * 4) % 12 == 0:
                put(x, y, "#3e2614")
    rect(34, 236, 70, 238, "#3a2016")
    fireplace(22, 248)
    ellipse(22, 262, 15, 7, "#6a1a2a")
    ellipse(22, 262, 13, 5.5, "#8a2a3a")
    ellipse(22, 262, 9, 3.5, "#6a1a2a")
    armchair(12, 266, False)
    armchair(36, 266, True)
    clock(84, 246)
    rug(140, 278, 214, 302)
    desk()
    for cx in (60, 92):
        plant(cx, 300)


def fireplace(cx, by):
    rect(cx - 12, by - 22, cx + 12, by, "#6a6474")
    for y in range(by - 22, by):
        for x in range(cx - 12, cx + 12):
            if (y - by) % 4 == 0 or (x + ((y - by) // 4) * 3) % 6 == 0:
                put(x, y, "#4e4a58")
    rect(cx - 14, by - 21, cx + 14, by - 18, "#3a2016")
    rect(cx - 14, by - 21, cx + 14, by - 20, "#6a3e26")
    orect(cx - 15, by - 22, cx + 15, by - 17)
    rect(cx - 7, by - 15, cx + 7, by, "#140c10")
    ellipse(cx, by - 4, 5, 4, "#ff7a1a", EMIT)
    ellipse(cx, by - 4, 3, 3, "#ffc84a", EMIT)
    put(cx - 3, by - 9, "#ff9a2a", EMIT)
    put(cx + 2, by - 10, "#ffd870", EMIT)
    rect(cx - 6, by - 1, cx + 6, by, "#3a2016")
    orect(cx - 8, by - 16, cx + 8, by + 1)
    orect(cx - 13, by - 18, cx + 13, by + 1)
    rect(cx - 9, by - 26, cx - 6, by - 21, "#c8d8e0")
    put(cx - 8, by - 25, "#5ae07a", EMIT)
    ellipse(cx + 4, by - 24, 2.5, 2.5, "#e8e2d0")
    put(cx + 3, by - 24, "#1a1020")
    put(cx + 5, by - 24, "#1a1020")
    light(cx, by - 4, 46, FIRE, 1.0)


def armchair(cx, by, flip):
    shadow(cx + 1, by, 8, 2, 0.6)
    rect(cx - 6, by - 14, cx + 6, by - 6, "#7a1a2a")
    rect(cx - 5, by - 13, cx + 5, by - 7, "#9a2a3a")
    rect(cx - 7, by - 8, cx + 7, by - 2, "#7a1a2a")
    rect(cx - 5, by - 7, cx + 5, by - 5, "#ae3a4a")
    for lx in (cx - 6, cx + 5):
        rect(lx, by - 2, lx + 1, by, "#3a2016")
    orect(cx - 7, by - 15, cx + 7, by - 5)
    orect(cx - 8, by - 9, cx + 8, by - 1)


def clock(cx, by):
    shadow(cx + 1, by, 6, 2, 0.6)
    rect(cx - 5, by - 34, cx + 5, by, "#4e2c1c")
    rect(cx - 5, by - 34, cx - 4, by, "#6a3e26")
    rect(cx - 6, by - 36, cx + 6, by - 34, "#3a2016")
    ellipse(cx, by - 28, 4, 4, "#e8e0c8")
    put(cx, by - 30, "#1a1020")
    put(cx, by - 29, "#1a1020")
    put(cx + 1, by - 28, "#1a1020")
    rect(cx - 3, by - 20, cx + 3, by - 4, "#2a1810")
    rect(cx, by - 20, cx + 1, by - 9, GOLD)
    ellipse(cx + 0.5, by - 8, 2, 2, GOLD)
    orect(cx - 6, by - 37, cx + 6, by + 1)


def plant(cx, by):
    shadow(cx + 1, by, 5, 1.5, 0.6)
    rect(cx - 3, by - 6, cx + 3, by, "#5a4a5a")
    orect(cx - 4, by - 7, cx + 4, by + 1)
    for dx, dy in ((-4, -12), (-2, -14), (1, -15), (3, -12), (0, -10)):
        x, y = cx, by - 7
        n = max(abs(dx), abs(dy))
        for k in range(n + 1):
            put(x + round(dx * k / n), y + round(dy * k / n) * 0.7, "#4a3a2a")


def desk():
    rect(150, 225, 196, 236, "#3a2016")
    for i, x in enumerate(range(152, 194, 6)):
        for j, y in enumerate((226, 231)):
            rect(x, y, x + 5, y + 4, "#1e1008")
            if (i + j) % 3:
                rect(x + 2, y, x + 3, y + 3, GOLD)
                put(x + 2, y + 3, "#ffe7a6")
    orect(149, 224, 197, 237)
    candle_sconce(140, 230)
    candle_sconce(206, 230)
    x0, x1 = 144, 212
    shadow((x0 + x1) / 2 + 2, 274, 36, 3, 0.55)
    rect(x0, 254, x1, 262, "#6a3e26")
    rect(x0, 254, x1, 255, "#9a6436")
    for x in range(x0, x1, 9):
        put(x + 3, 257, "#5a3020")
    rect(x0, 262, x1, 274, "#4e2c1c")
    rect(x0, 262, x1, 263, GOLD)
    rect(x0, 273, x1, 274, "#2a1810")
    for x in range(x0 + 4, x1, 12):
        orect(x, 265, x + 9, 272, "#3a2016")
        rect(x + 1, 266, x + 2, 271, "#6a3e26")
    orect(x0 - 1, 253, x1 + 1, 275)
    plaque(160, 264, 196, 271, "FRONT DESK", 6)
    rect(150, 252, 160, 256, "#e8e0c8")
    rect(155, 252, 156, 256, "#8a6a4a")
    orect(149, 251, 161, 257)
    rect(170, 250, 171, 254, "#f4ecd4")
    put(170, 249, "#ffd870", EMIT)
    light(170, 250, 26, WARM, 0.8)
    ellipse(204, 254, 4, 2, "#8a6a20")
    ellipse(204, 252, 3, 2.5, "#f0c84a")
    put(203, 251, "#fff6c0")
    put(204, 249, "#8a6a20")


def facade():
    hcap(2, 100, 304, 308)
    hcap(124, 222, 304, 308)
    for x0, x1 in ((2, 100), (124, 222)):
        rect(x0, 308, x1, 320, "#4a4252")
        for y in range(308, 320):
            for x in range(x0, x1):
                if (y - 308) % 4 == 3 or (x + ((y - 308) // 4) * 4) % 8 == 0:
                    put(x, y, "#3a3444")
        rect(x0, 319, x1, 320, OUT)
    for wx in (20, 50, 80, 144, 174, 204):
        rect(wx - 5, 309, wx + 5, 317, "#ffc86a", EMIT)
        rect(wx - 4, 310, wx + 4, 316, "#ffe09a", EMIT)
        rect(wx - 1, 309, wx, 317, "#3a2016", EMIT)
        rect(wx - 5, 313, wx + 5, 314, "#3a2016", EMIT)
        orect(wx - 6, 308, wx + 6, 318)
        light(wx, 318, 16, WARM, 0.45)
    rect(100, 304, 124, 320, "#5a5464")
    for y in range(306, 320, 3):
        rect(100, y, 124, y + 1, "#3e3a48")
    rect(103, 300, 121, 304, "#7a1a28")
    rect(96, 302, 100, 320, "#2a2232")
    rect(124, 302, 128, 320, "#2a2232")
    orect(95, 301, 101, 321)
    orect(123, 301, 129, 321)
    for lx in (98, 126):
        rect(lx - 2, 296, lx + 2, 301, "#ffe09a", EMIT)
        orect(lx - 3, 295, lx + 3, 302)
        light(lx, 299, 26, WARM, 0.85)
    for x in range(2, 222):
        put(x, 320, shade("#2a2632", 1.0))


def outer_walls():
    vwall(2, 8, 24, 304, 0)
    vwall(216, 222, 24, 304, 0)
    hcap(2, 222, 24, 30)
    vwall(96, 102, 30, 58)
    vwall(96, 102, 94, 142)
    vwall(96, 102, 186, 226, 12)
    vwall(124, 130, 30, 58)
    vwall(124, 130, 108, 152)
    vwall(124, 130, 192, 226, 12)
    hcap(8, 96, 104, 108)
    hcap(130, 216, 112, 116)
    hcap(8, 34, 222, 226)
    hcap(70, 96, 222, 226)
    hcap(130, 216, 222, 226)
    for y0, y1 in ((66, 94),):
        rect(96, y0, 102, y1, "#4e2c1c")
    rect(96, 150, 102, 186, WOOD[1])
    rect(124, 66, 130, 108, WOOD[1])
    rect(124, 160, 130, 192, WOOD[1])
    rect(34, 222, 70, 226, "#5a3a22")
    for x in (33, 70):
        rect(x, 218, x + 1, 238, GOLD)


def grounds():
    textured(0, 320, W, 528, ["#1e3022", "#243a28", "#2a4430", "#305036"], 21, speck=["#18281c", "#3a5a40"], rate=0.03)
    rect(0, 0, 2, 320, "#141a18")
    rect(222, 0, W, 320, "#141a18")
    textured(0, 321, W, 356, ["#3a3644", "#423e4c", "#4a4656", "#524e5e"], 22)
    for y in range(321, 356):
        for x in range(W):
            if (x + ((y - 321) // 4) * 3) % 7 == 0 or (y - 321) % 4 == 0:
                img[y, x] *= 0.8
    rect(0, 321, W, 323, "#2a2632")
    rect(0, 354, W, 356, "#2a2632")
    for lx in (30, 196):
        gaslamp(lx, 352)


def gaslamp(x, by, col=(0.6, 1.0, 0.75), glass="#c8ffd8"):
    shadow(x + 2, by, 3, 1.5, 0.6)
    rect(x, by - 20, x + 2, by, "#2a2632")
    rect(x, by - 20, x + 1, by, "#4a4656")
    rect(x - 1, by - 2, x + 3, by, "#2a2632")
    rect(x - 2, by - 26, x + 4, by - 20, glass, EMIT)
    rect(x - 1, by - 25, x + 3, by - 21, "#ffffff", EMIT)
    orect(x - 3, by - 27, x + 5, by - 19)
    rect(x - 3, by - 29, x + 5, by - 27, "#2a2632")
    put(x + 1, by - 30, "#2a2632")
    light(x + 1, by - 23, 34, col, 0.85)


def iron_fence(x0, x1, y, gaps=()):
    for x in range(x0, x1):
        if any(a <= x < b for a, b in gaps):
            continue
        put(x, y - 7, "#1a1622")
        put(x, y - 3, "#1a1622")
        if x % 3 == 0:
            rect(x, y - 9, x + 1, y + 1, "#2a2434")
            put(x, y - 10, "#5a5468")
        put(x, y + 1, shade(img[min(H - 1, y + 1), x], 0.6))


def iron_vfence(x, y0, y1):
    for y in range(y0, y1):
        put(x, y, "#2a2434")
        put(x + 1, y, "#1a1622")
        if y % 3 == 0:
            put(x - 1, y, "#5a5468")
            put(x + 2, y, "#1a1622")


def tomb(cx, by, kind_=0):
    shadow(cx + 2, by, 5, 2, 0.55)
    if kind_ == 0:
        rect(cx - 4, by - 9, cx + 4, by, "#8a8896")
        ellipse(cx, by - 9, 4, 3, "#8a8896")
        rect(cx - 4, by - 9, cx - 3, by, "#a8a6b4")
        rect(cx - 2, by - 7, cx + 2, by - 6, "#5a5866")
        rect(cx - 1, by - 5, cx + 1, by - 4, "#5a5866")
        ellipse(cx, by - 9, 5, 4, OUT)
        ellipse(cx, by - 9, 4, 3, "#8a8896")
        rect(cx - 4, by - 9, cx + 4, by, "#8a8896")
        rect(cx - 4, by - 9, cx - 3, by, "#a8a6b4")
        rect(cx - 2, by - 7, cx + 2, by - 6, "#5a5866")
        orect(cx - 5, by - 9, cx + 5, by + 1)
    elif kind_ == 1:
        rect(cx - 1, by - 13, cx + 1, by, "#9a98a6")
        rect(cx - 4, by - 10, cx + 4, by - 8, "#9a98a6")
        orect(cx - 2, by - 14, cx + 2, by + 1)
        orect(cx - 5, by - 11, cx + 5, by - 7)
        rect(cx - 1, by - 13, cx + 1, by, "#9a98a6")
        rect(cx - 4, by - 10, cx + 4, by - 8, "#9a98a6")
    else:
        rect(cx - 3, by - 7, cx + 3, by, "#7a7886")
        rect(cx - 2, by - 8, cx + 2, by - 7, "#7a7886")
        orect(cx - 4, by - 8, cx + 4, by + 1)
        put(cx, by - 4, "#4a4856")
    for dx in (-3, 2):
        put(cx + dx, by - 1, "#3a5a3a")


def graveyard():
    textured(4, 358, 116, 452, ["#202c22", "#26342a", "#2c3a2e", "#324232"], 31, speck=["#3a3a2e", "#1a221c"], rate=0.05)
    textured(44, 358, 72, 376, ["#3a3640", "#423e48", "#4a4652"], 32)
    for (cx, by, k) in ((16, 384, 0), (30, 386, 1), (88, 382, 0), (102, 386, 2), (14, 404, 2), (64, 410, 0), (16, 430, 1), (34, 440, 0), (54, 438, 2)):
        tomb(cx, by, k)
    x0, y0, x1, y1 = 26, 402, 50, 412
    rect(x0 - 2, y0 - 4, x1 + 2, y0, "#4a3422")
    for x in range(x0 - 2, x1 + 2, 2):
        put(x, y0 - 4 + (x % 3), "#6a4a30")
    rect(x0, y0, x1, y1, "#0c0806")
    rect(x0, y0, x1, y0 + 2, "#2a1c12")
    orect(x0 - 1, y0 - 1, x1 + 1, y1 + 1)
    ellipse(38, 407, 8, 2.5, "#2a8a4a", EMIT)
    ellipse(38, 407, 4, 1.2, "#7affa0", EMIT)
    light(38, 404, 30, GREEN, 0.9)
    rect(52, 398, 53, 412, "#7a5a3a")
    rect(50, 410, 56, 413, "#8a8a96")
    orect(49, 409, 57, 414)
    crypt(93, 450)
    iron_fence(4, 116, 362, gaps=((44, 72),))
    iron_vfence(4, 356, 454)
    iron_vfence(114, 356, 454)
    iron_fence(4, 116, 454)
    for gx in (43, 72):
        rect(gx - 2, 346, gx + 2, 364, "#4a4652")
        rect(gx - 2, 346, gx - 1, 364, "#6a6676")
        orect(gx - 3, 345, gx + 3, 365)
        rect(gx - 3, 343, gx + 3, 346, "#5a5664")
        orect(gx - 4, 342, gx + 4, 347)
    for x in range(44, 72):
        y = 344 - int(5 * math.sin((x - 44) / 28 * math.pi))
        put(x, y, "#2a2434")
        put(x, y + 1, "#1a1622")
    label("GRAVEYARD", 58, 452.5, 7, "#c8d8d0", "small")
    for (x, y) in ((20, 418), (80, 396), (60, 430), (100, 404), (12, 446)):
        put(x, y, "#b8ffd8", EMIT)
        light(x, y, 10, (0.6, 1.0, 0.85), 0.5)


def crypt(cx, by):
    x0, x1 = cx - 18, cx + 18
    shadow(cx + 3, by, 20, 3, 0.5)
    rect(x0, by - 30, x1, by - 14, "#5a5866")
    for y in range(by - 30, by - 14):
        for x in range(x0, x1):
            if (y - by) % 4 == 0 or (x + ((y - by) // 4) * 4) % 8 == 0:
                put(x, y, "#4a4856")
    rect(x0 - 2, by - 33, x1 + 2, by - 29, "#3e3c48")
    rect(x0 - 2, by - 33, x1 + 2, by - 32, "#6a6876")
    for x in range(x0, x1 + 1):
        y = by - 34 - int(6 * (1 - abs(x - cx) / 18))
        rect(x, y, x + 1, by - 33, "#3e3c48")
        put(x, y, "#6a6876")
    orect(x0 - 3, by - 41, x1 + 3, by - 13)
    rect(x0, by - 14, x1, by, "#6a6876")
    for y in range(by - 14, by):
        for x in range(x0, x1):
            if (y - by) % 4 == 0 or (x + ((y - by) // 4) * 4) % 8 == 0:
                put(x, y, "#545262")
    for px in (x0 + 2, x1 - 6):
        rect(px, by - 14, px + 4, by, "#8a8896")
        rect(px, by - 14, px + 1, by, "#a8a6b4")
    rect(cx - 6, by - 12, cx + 6, by, "#0c0a10")
    ellipse(cx, by - 12, 6, 4, "#0c0a10")
    rect(cx - 4, by - 9, cx + 4, by, "#1a3a2a", EMIT)
    put(cx - 1, by - 6, "#7affa0", EMIT)
    put(cx + 1, by - 6, "#7affa0", EMIT)
    orect(x0 - 1, by - 15, x1 + 1, by + 1)
    rect(cx - 1, by - 46, cx + 1, by - 38, "#a8a6b4")
    rect(cx - 3, by - 44, cx + 3, by - 42, "#a8a6b4")
    light(cx, by - 6, 22, GREEN, 0.7)


def lawn():
    textured(118, 358, W, 452, ["#1c3020", "#223a26", "#28442c", "#2e4c32"], 41, speck=["#3a4a2a", "#18281a"], rate=0.04)
    r = random.Random(42)
    for _ in range(60):
        x, y = r.randrange(120, W), r.randrange(358, 450)
        put(x, y, "#3a5a3a")
        put(x - 1, y - 1, "#3a5a3a")
    gravel(121, 356, 137, 446)
    gravel(121, 434, 179, 460)
    dead_tree(200, 392)
    fountain(156, 416)
    for (x, y) in ((150, 372), (212, 424), (190, 438)):
        pumpkin(x, y)
    hedge(118, 140, 452)
    hedge(180, W, 452)
    for x in (140, 180):
        rect(x - 2, 444, x + 2, 458, "#5a5664")
        orect(x - 3, 443, x + 3, 459)
        put(x, 442, "#ffd870", EMIT)
        light(x, 442, 14, WARM, 0.6)
    label("LAWN", 166, 368, 7, "#a8c8a8", "small")


def gravel(x0, y0, x1, y1):
    textured(x0, y0, x1, y1, ["#5a5260", "#625a68", "#6a6270", "#726a78"], x0 + y0)
    r = random.Random(x0 * 7 + y0)
    for y in range(y0, y1):
        for x in (x0, x1 - 1):
            if r.random() < 0.6:
                put(x, y, "#2a4430")
    for x in range(x0, x1):
        for y in (y0, y1 - 1):
            if r.random() < 0.4:
                put(x, y, "#2a4430")


def mist(x0, y0, x1, y1, a=0.22):
    for y in range(y0, y1):
        for x in range(x0, x1):
            v = N1[y, x] * 0.8 + N2[y, x] * 0.2 + (BAYER[y % 4, x % 4] - 0.5) * 0.25
            if v > 0.62 and kind[y, x] == 0:
                img[y, x] = img[y, x] * (1 - a) + np.array(hx("#c8d8f0")) * a


def web(x, y, sx):
    for ang in (0.0, 0.5, 1.0):
        for i in range(9):
            put(x + sx * i * math.cos(ang * math.pi / 2), y + i * math.sin(ang * math.pi / 2), "#a8a8bc")
    for r_ in (4, 7):
        for t in range(0, 12):
            th = t / 11 * math.pi / 2
            put(x + sx * r_ * math.cos(th), y + r_ * math.sin(th), "#8a8a9e")


def rug(x0, y0, x1, y1):
    rect(x0, y0, x1, y1, "#5a1424")
    orect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, GOLD)
    for y in range(y0 + 3, y1 - 3):
        for x in range(x0 + 3, x1 - 3):
            u, v = (x - x0) % 8, (y - y0) % 8
            if abs(u - 4) + abs(v - 4) == 3:
                put(x, y, "#7a2234")
    for x in range(x0, x1, 2):
        put(x, y0 - 1, "#c9a24a")
        put(x, y1, "#c9a24a")


def hedge(x0, x1, y):
    for x in range(x0, x1):
        h = 7 + int(2 * math.sin(x * 0.9) + N2[y, x] * 2)
        rect(x, y - h, x + 1, y + 4, "#1e4a26")
        put(x, y - h, OUT)
        put(x, y - h + 1, "#3a7a40")
        if x % 4 == 0:
            put(x, y - h + 3, "#2e6a36")
    rect(x0, y + 4, x1, y + 5, OUT)


def dead_tree(cx, by):
    shadow(cx + 3, by, 12, 3, 0.5)
    rect(cx - 2, by - 22, cx + 2, by, "#4a3424")
    rect(cx - 2, by - 22, cx - 1, by, "#6a4a30")
    orect(cx - 3, by - 23, cx + 3, by + 1)
    branches = [((0, -22), (-10, -34)), ((0, -20), (11, -32)), ((-6, -28), (-12, -28)), ((6, -27), (13, -38)), ((0, -22), (2, -40)), ((-10, -34), (-14, -38))]
    for (ax, ay), (bx, byy) in branches:
        n = max(abs(bx - ax), abs(byy - ay))
        for k in range(n + 1):
            x = cx + ax + (bx - ax) * k / n
            y = by + ay + (byy - ay) * k / n
            put(x, y, "#4a3424")
            put(x + 1, y, OUT)
    put(cx + 9, by - 33, "#05040a")
    put(cx + 8, by - 34, "#05040a")
    put(cx + 10, by - 34, "#05040a")
    rect(cx + 3, by - 30, cx + 4, by - 26, "#8a6a4a")
    ellipse(cx + 3.5, by - 24, 2, 2.5, "#f08a24", EMIT)
    put(cx + 3, by - 24, "#ffe86a", EMIT)
    light(cx + 3, by - 24, 14, FIRE, 0.6)


def fountain(cx, cy):
    shadow(cx + 2, cy + 6, 15, 4, 0.5)
    ellipse(cx, cy, 14, 7, OUT)
    ellipse(cx, cy, 13, 6, "#8a8896")
    ellipse(cx, cy - 1, 11, 4.5, "#2a8a6a", EMIT)
    ellipse(cx - 2, cy - 2, 6, 2, "#5affc0", EMIT)
    rect(cx - 13, cy, cx + 13, cy + 4, "#6a6876")
    ellipse(cx, cy + 4, 13, 2.5, "#6a6876")
    rect(cx - 1, cy - 14, cx + 2, cy - 1, "#a8a6b4")
    ellipse(cx, cy - 14, 4, 2, "#a8a6b4")
    for dx in (-3, 3):
        put(cx + dx, cy - 16, "#9affe0", EMIT)
        put(cx + dx * 1.5, cy - 13, "#9affe0", EMIT)
    light(cx, cy - 2, 34, (0.4, 1.0, 0.85), 0.8)


def pumpkin(cx, by):
    shadow(cx + 1, by, 5, 1.5, 0.6)
    ellipse(cx, by - 3, 5, 3.5, OUT)
    ellipse(cx, by - 3, 4, 2.8, "#e07a1a")
    put(cx - 2, by - 3, "#b85a14")
    put(cx + 2, by - 3, "#b85a14")
    put(cx - 1, by - 4, "#ffe86a", EMIT)
    put(cx + 1, by - 4, "#ffe86a", EMIT)
    rect(cx - 1, by - 2, cx + 2, by - 1, "#ffd040", EMIT)
    put(cx, by - 7, "#3a7a2a")
    light(cx, by - 3, 14, FIRE, 0.7)


def station():
    textured(0, 458, W, 492, ["#4a4652", "#524e5c", "#5a5664", "#625e6c"], 51)
    for y in range(458, 492):
        for x in range(W):
            if (y - 458) % 8 == 0 or (x + ((y - 458) // 8) * 8) % 16 == 0:
                img[y, x] *= 0.8
    rect(0, 458, W, 460, "#3a3644")
    for x in range(W):
        put(x, 488, "#e8c030" if x % 6 < 3 else "#2a2632")
        put(x, 489, "#e8c030" if x % 6 < 3 else "#2a2632")
    rect(0, 490, W, 494, "#6a6676")
    rect(0, 490, W, 491, "#8a8696")
    rect(0, 494, W, 495, OUT)
    textured(0, 495, W, 518, ["#24202a", "#2a2630", "#302c38", "#36323e"], 52)
    for x in range(0, W, 7):
        rect(x, 500, x + 4, 516, "#3a281c")
        rect(x, 500, x + 4, 501, "#5a3e2a")
    for y in (502, 512):
        rect(0, y, W, y + 2, "#8a8a98")
        rect(0, y, W, y + 1, "#c8c8d6")
        rect(0, y + 2, W, y + 3, "#14101a")
    for y in range(495, 528):
        for x in range(186, W):
            t = (x - 186) / 38
            if random.Random(x * 1000 + y).random() < t * 0.9:
                put(x, y, random.Random(x + y * 7).choice(["#5affb0", "#2a8a6a", "#c8ffe8", "#3ac88a"]), EMIT)
    ellipse(222, 506, 14, 16, "#5affb0", EMIT)
    ellipse(222, 506, 10, 12, "#c8ffe8", EMIT)
    ellipse(222, 506, 6, 8, "#ffffff", EMIT)
    light(218, 506, 60, GREEN, 1.0)
    rect(0, 518, 186, 528, "#14101a")
    label("TO THE OTHER SIDE", 96, 523, 8, "#9affb0", "title")
    for lx in (34, 112, 190):
        gaslamp(lx, 466, (0.55, 1.0, 0.7))
    plaque(70, 461, 96, 467, "PLATFORM", 5, "#b8ffcc", "#1e2a22", "#5a8a5a")
    rect(4, 462, 22, 468, "#4e2c1c")
    rect(4, 462, 22, 463, "#6a3e26")
    orect(3, 461, 23, 469)
    for lx in (5, 20):
        rect(lx, 468, lx + 1, 471, "#2a1810")


def fireflies():
    r = random.Random(99)
    for _ in range(18):
        x, y = r.randrange(0, W), r.randrange(358, 456)
        put(x, y, "#c8ffa0", EMIT)
        light(x, y, 6, (0.8, 1.0, 0.6), 0.4)


def scene():
    sky()
    kitchen()
    hall()
    corridor()
    ballroom()
    gallery()
    lobby()
    outer_walls()
    grounds()
    facade()
    graveyard()
    lawn()
    station()
    fireflies()
    mist(4, 364, 116, 452, 0.25)
    mist(118, 420, W, 450, 0.18)
    mist(0, 495, 186, 518, 0.15)
    for (x, y, sx) in ((8, 30, 1), (95, 30, -1), (215, 30, -1), (8, 108, 1), (215, 116, -1), (130, 116, 1), (8, 226, 1)):
        web(x, y, sx)


def apply_lighting():
    ys, xs = np.mgrid[0:H, 0:W]
    lm = np.zeros((H, W, 3))
    for (lx, ly, r, col, s) in LIGHTS:
        d = np.sqrt(((xs - lx) / r) ** 2 + ((ys - ly) / (r * 0.8)) ** 2)
        f = np.clip(1 - d, 0, 1) ** 1.4 * s
        lm += f[..., None] * np.array(col)[None, None, :]
    inside = ((ys >= 24) & (ys < 320) & (xs >= 2) & (xs < 222))[..., None]
    amb = np.where(inside, np.array([0.62, 0.56, 0.78]), np.array([0.52, 0.56, 0.84]))
    total = amb + lm * 0.8
    q = 0.08
    dith = (BAYER[ys % 4, xs % 4] - 0.5)[..., None] * q
    total = np.floor((total + dith) / q + 0.5) * q
    total = np.minimum(total, 1.15)
    out = img.copy()
    world = kind == 0
    out[world] = img[world] * total[world]
    return np.clip(out, 0, 255)


FONTS = {"title": ("/System/Library/Fonts/Avenir Next.ttc", 2), "small": ("/System/Library/Fonts/Avenir Next Condensed.ttc", 2)}


def font(k, size):
    path, idx = FONTS[k]
    try:
        return ImageFont.truetype(path, size, index=idx)
    except Exception:
        return ImageFont.truetype("/System/Library/Fonts/SFNSMono.ttf", size)


def text_center(d, cx, cy, text, f, fill, stroke):
    bb = d.textbbox((0, 0), text, font=f)
    x = cx - (bb[2] - bb[0]) / 2 - bb[0]
    y = cy - (bb[3] - bb[1]) / 2 - bb[1]
    d.text((round(x), round(y)), text, font=f, fill=fill, stroke_width=1, stroke_fill=stroke)


def ui(big):
    d = ImageDraw.Draw(big)
    for (text, cx, cy, size, color, fk) in LABELS:
        if text:
            text_center(d, cx * SCALE + 0.5, cy * SCALE, text, font(fk, int(size * 1.5)), hx(color), (20, 12, 24))


def svg_write(rgba, path):
    h, w = rgba.shape[:2]
    rects = []
    for y in range(h):
        x = 0
        while x < w:
            if rgba[y, x, 3] == 0:
                x += 1
                continue
            c = tuple(int(v) for v in rgba[y, x, :3])
            run = 1
            while x + run < w and rgba[y, x + run, 3] and tuple(int(v) for v in rgba[y, x + run, :3]) == c:
                run += 1
            rects.append(f'<rect x="{x}" y="{y}" width="{run}" height="1" fill="#{c[0]:02x}{c[1]:02x}{c[2]:02x}"/>')
            x += run
    with open(path, "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" shape-rendering="crispEdges">{"".join(rects)}</svg>')


def to_rgba(a, c, tint=True):
    out = np.zeros(a.shape + (4,), np.uint8)
    out[..., :3] = np.clip(c * (SPRITE_TINT if tint else 1.0), 0, 255).astype(np.uint8)
    out[..., 3] = np.where(a, 255, 0)
    return out


def fit(rgba, w, h):
    sh, sw = rgba.shape[:2]
    out = np.zeros((h, w, 4), np.uint8)
    ox = (w - sw) // 2
    oy = h - sh
    for y in range(sh):
        for x in range(sw):
            yy, xx = y + oy, x + ox
            if 0 <= yy < h and 0 <= xx < w and rgba[y, x, 3]:
                out[yy, xx] = rgba[y, x]
    return out


class Pix:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = np.zeros((h, w), bool)
        self.c = np.zeros((h, w, 3))

    def put(self, x, y, col):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = True
            self.c[y, x] = hx(col)

    def rect(self, x0, y0, x1, y1, col):
        for y in range(int(y0), int(y1)):
            for x in range(int(x0), int(x1)):
                self.put(x, y, col)

    def ellipse(self, cx, cy, rx, ry, col):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                    self.put(x, y, col)

    def outlined(self, col=OUT):
        a, c = outline(self.a.copy(), self.c.copy(), col)
        return a, c

    def save(self, path, outline_=True, tint=True):
        a, c = self.outlined() if outline_ else (self.a, self.c)
        svg_write(to_rgba(a, c, tint), path)


def hearse():
    p = Pix(44, 22)
    body, dark, chrome = "#2a2236", "#1a1424", "#b8bccc"
    p.rect(3, 3, 32, 5, "#4a3e5a")
    p.rect(2, 5, 33, 13, body)
    p.rect(30, 6, 41, 13, body)
    p.rect(33, 6, 38, 10, "#8ab0d8")
    p.rect(34, 6, 36, 8, "#c8e0ff")
    for wx in (5, 13, 21):
        p.rect(wx, 6, wx + 7, 11, "#6a3a8a")
        p.rect(wx, 6, wx + 7, 7, "#9a5ab8")
        for k in range(wx, wx + 7, 2):
            p.put(k, 8, "#4a2a6a")
            p.put(k + 1, 10, "#4a2a6a")
    p.rect(26, 6, 29, 11, "#8ab0d8")
    p.rect(1, 13, 42, 17, dark)
    p.rect(1, 13, 42, 14, chrome)
    p.rect(40, 12, 43, 15, "#fff6c0")
    p.rect(0, 14, 2, 16, "#c02030")
    for x in (6, 12, 18, 24):
        p.put(x, 4, chrome)
    p.rect(9, 1, 20, 3, "#3a3048")
    p.rect(13, 0, 15, 1, "#d8dce8")
    for wx in (9, 34):
        p.ellipse(wx, 17, 3.6, 3.6, "#14101a")
        p.ellipse(wx, 17, 2, 2, "#8a8a98")
        p.put(wx, 17, "#d8dce8")
    p.rect(3, 15, 6, 16, chrome)
    return p


def ghost_train():
    p = Pix(112, 30)
    pale, pale2, edge, glow = "#d8f4e4", "#a8d8c0", "#5a8a78", "#7affb0"
    p.rect(2, 4, 54, 23, pale2)
    p.rect(2, 4, 54, 5, pale)
    p.rect(1, 2, 55, 4, "#4a6a5e")
    p.rect(2, 1, 33, 10, "#f4ecd0")
    p.rect(2, 9, 33, 10, "#c8b890")
    for wx in (6, 18, 30, 42):
        p.rect(wx, 12, wx + 8, 19, "#2a4a3e")
        p.rect(wx + 1, 13, wx + 7, 18, "#3a8a6a")
        p.put(wx + 2, 14, glow)
        p.put(wx + 5, 16, glow)
    p.rect(36, 5, 52, 10, pale2)
    for x in range(36, 52, 3):
        p.put(x, 7, edge)
    p.rect(2, 22, 54, 24, "#3a5a4e")
    p.rect(55, 18, 59, 20, "#3a5a4e")
    p.rect(60, 8, 104, 23, pale2)
    p.rect(60, 8, 104, 9, pale)
    p.rect(62, 2, 78, 23, pale)
    p.rect(62, 2, 78, 3, "#ffffff")
    p.rect(64, 5, 76, 12, "#2a4a3e")
    p.rect(65, 6, 75, 11, "#5affb0")
    p.rect(60, 0, 80, 2, "#4a6a5e")
    p.rect(80, 10, 104, 12, edge)
    p.rect(90, 1, 96, 8, "#4a6a5e")
    p.rect(89, 0, 97, 2, "#5a7a6e")
    p.ellipse(104, 15, 3, 4, "#fff6c0")
    p.rect(104, 20, 110, 25, "#4a6a5e")
    for x in range(105, 111, 2):
        p.put(x, 24, "#2a3a34")
    for wx in (10, 26, 44):
        p.ellipse(wx, 25, 3.6, 3.6, "#2a3a34")
        p.ellipse(wx, 25, 2, 2, "#8ab0a0")
    for wx in (68, 84, 98):
        p.ellipse(wx, 24, 5, 5, "#2a3a34")
        p.ellipse(wx, 24, 3, 3, "#8ab0a0")
        p.put(wx, 24, "#d8f4e4")
    p.rect(66, 22, 100, 23, "#c8d0d8")
    return p


def luggage_cart():
    p = Pix(22, 20)
    brass, brass2 = "#e0b040", "#8a6a20"
    p.rect(1, 0, 21, 2, brass)
    p.rect(1, 1, 21, 2, brass2)
    for x in (1, 19):
        p.rect(x, 0, x + 2, 17, brass)
        p.rect(x + 1, 0, x + 2, 17, brass2)
    for x in (5, 16):
        p.rect(x, 0, x + 1, 2, "#fff0a0")
    p.rect(0, 15, 22, 18, "#7a1a28")
    p.rect(0, 15, 22, 16, "#a02a3a")
    for x in (3, 18):
        p.ellipse(x + 0.5, 18.5, 1.5, 1.5, "#2a2032")
    p.rect(14, 11, 19, 15, "#6a3e26")
    p.rect(14, 11, 19, 12, "#9a6436")
    p.put(16, 13, brass)
    return p


def jar():
    p = Pix(10, 10)
    p.rect(3, 0, 7, 2, "#8a5a2a")
    p.rect(2, 2, 8, 10, "#b8d8e8")
    p.rect(3, 3, 7, 9, "#5ae07a")
    p.rect(4, 4, 6, 7, "#d8ffe8")
    p.put(4, 5, OUT)
    p.put(5, 5, OUT)
    p.put(2, 3, "#ffffff")
    return p


def lantern():
    p = Pix(10, 10)
    p.rect(4, 0, 6, 1, "#4a4652")
    p.rect(2, 1, 8, 3, "#4a4652")
    p.rect(2, 3, 8, 8, "#ffd04a")
    p.rect(4, 4, 6, 7, "#fff6c0")
    p.rect(2, 3, 3, 8, "#4a4652")
    p.rect(7, 3, 8, 8, "#4a4652")
    p.rect(1, 8, 9, 10, "#4a4652")
    return p


def duster():
    p = Pix(10, 10)
    for (x, y, c) in ((2, 0, "#c88aff"), (4, 0, "#e0c8f0"), (6, 1, "#8a4ab0"), (1, 2, "#8a4ab0"), (3, 1, "#c88aff"), (5, 2, "#e0c8f0"), (7, 3, "#c88aff"), (2, 3, "#e0c8f0"), (4, 3, "#8a4ab0")):
        p.rect(x, y, x + 2, y + 2, c)
    p.rect(4, 5, 6, 10, "#6a4420")
    p.rect(4, 5, 5, 10, "#8a5a2a")
    return p


def bell():
    p = Pix(12, 8)
    p.rect(5, 0, 7, 1, "#8a6a20")
    p.ellipse(6, 4.5, 4, 3.5, "#f0c84a")
    p.rect(2, 4, 10, 6, "#f0c84a")
    p.put(4, 3, "#fff6c0")
    p.rect(0, 6, 12, 8, "#4e2c1c")
    p.rect(0, 6, 12, 7, "#6a3e26")
    return p


def drink():
    p = Pix(6, 8)
    p.rect(2, 0, 4, 1, "#8a5a2a")
    p.rect(2, 1, 4, 3, "#c8d8e8")
    p.rect(0, 3, 6, 8, "#c8d8e8")
    p.rect(1, 4, 5, 7, "#5ae07a")
    p.put(1, 4, "#d8ffe8")
    return p


def sprites(dst):
    os.makedirs(dst, exist_ok=True)

    def item(name, sp, acc):
        a, c = render_grid(sp(), acc)
        svg_write(fit(to_rgba(a, c), *ITEM), f"{dst}/{name}.svg")

    for i, sp in enumerate(C.ITEMS):
        item(f"rc_{i}", sp, C.RC)
        item(f"cmt_{i}", sp, C.CMT)
    for i, sp in enumerate(C.TASKS):
        item(f"task_{i}", sp, C.TASK)
    for i, sp in enumerate(C.WALKERS):
        item(f"walker_{i}", sp, {})
    for name, sp in (("bartender", C.VAMPIRE), ("chef", C.WITCH), ("promoter", C.BELLHOP), ("driver", C.UNDERTAKER)):
        a, c = render_grid(sp)
        svg_write(fit(to_rgba(a, c), *STAFF), f"{dst}/{name}.svg")
    for name, fn, ol in (("taxi", hearse, True), ("bus", ghost_train, True), ("crate", luggage_cart, True), ("jar", jar, True), ("lantern", lantern, True), ("duster", duster, True), ("bell", bell, False), ("drink", drink, False)):
        p = fn()
        a, c = outline(p.a.copy(), p.c.copy()) if ol else outline_inside(p)
        svg_write(to_rgba(a, c), f"{dst}/{name}.svg")


def outline_inside(p):
    a, c = p.a.copy(), p.c.copy()
    h, w = a.shape
    ol = np.array(hx(OUT))
    edge = np.zeros_like(a)
    for y in range(h):
        for x in range(w):
            if not a[y, x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if not (0 <= xx < w and 0 <= yy < h) or not a[yy, xx]:
                    edge[y, x] = True
                    break
    c[edge] = ol
    return a, c


def main():
    scene()
    lit = apply_lighting()
    im = Image.fromarray(lit.astype(np.uint8))
    big = im.resize((W * SCALE, H * SCALE), Image.NEAREST)
    ui(big)
    big.save(os.path.join(HERE, "world.png"))
    sprites(os.path.join(HERE, "sprites"))
    print("ok")


if __name__ == "__main__":
    main()
