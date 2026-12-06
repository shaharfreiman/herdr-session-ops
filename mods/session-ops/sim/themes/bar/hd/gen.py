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
ITEM = (14, 20)
STAFF = (12, 21)
OUT = "#160e18"
EMIT = 2
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0

STOOLS = [24 + 22 * i for i in range(8)]
STOOL_Y = 134
ROUND = [(40, 268), (100, 270), (162, 286), (40, 330), (102, 336), (46, 388)]
HIGH = [(200, 156), (200, 204), (200, 250)]
STOVES = [10, 38, 162, 190]
POOL = (96, 148, 130, 222)
JUKE = (10, 140, 32, 176)
DANCE = (8, 186, 74, 236)
BOOTH = (146, 352, 216, 402)
DOOR = (100, 124)
LAMPS_TOP = [(12, 458), (92, 458), (218, 458)]
LAMPS_BOT = [(124, 524), (208, 524)]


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


def frame(x0, y0, x1, y1, c=OUT):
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


def shadow(cx, cy, rx, ry, f=0.55):
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if 0 <= x < W and 0 <= y < H and ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                img[y, x] *= f


def light(x, y, r, color, s=1.0):
    LIGHTS.append((x, y, r, tuple(v / 255 for v in hx(color)), s))


def label(text, cx, cy, size=8, color="#ffe7a6", stroke="#140c10", font="small", sw=1):
    LABELS.append((text, cx, cy, size, color, stroke, font, sw))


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


N1, N2 = value_noise(3, 9), value_noise(5, 3)


def textured(x0, y0, x1, y1, shades, seed=1, speck=None, rate=0.0):
    r = random.Random(seed)
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            v = N1[y, x] * 0.6 + N2[y, x] * 0.4 + (BAYER[y % 4, x % 4] - 0.5) * 0.2
            put(x, y, shades[min(len(shades) - 1, max(0, int(v * len(shades))))])
            if speck and r.random() < rate:
                put(x, y, r.choice(speck))


def box3d(x, y, w, d, h, top, front, line=OUT):
    rect(x, y, x + w, y + d, top)
    rect(x, y, x + w, y + 1, shade(top, 1.25))
    rect(x, y + d, x + w, y + d + h, front)
    rect(x, y + d, x + w, y + d + 1, shade(front, 1.3))
    rect(x, y + d + h - 1, x + w, y + d + h, shade(front, 0.65))
    frame(x - 1, y - 1, x + w + 1, y + d + h + 1, line)


def cap(x0, y0, x1, y1, col="#4a1e1a"):
    rect(x0, y0, x1, y1, col)
    rect(x0, y0, x1, y0 + 1, shade(col, 1.45))
    frame(x0 - 1, y0 - 1, x1 + 1, y1 + 1)


def brick_face(x0, y0, x1, y1, col="#5a2a22"):
    for y in range(y0, y1):
        for x in range(x0, x1):
            row = (y - y0) // 3
            off = 3 if row % 2 else 0
            mortar = (y - y0) % 3 == 2 or (x + off) % 7 == 0
            v = 1 + (N2[y, x] - 0.5) * 0.25
            put(x, y, shade("#2e1612", 1.0) if mortar else shade(col, v))
    rect(x0, y0, x1, y0 + 1, shade(col, 1.4))
    rect(x0, y1 - 1, x1, y1, shade(col, 0.45))


def plaque(x0, y0, x1, y1, text, size=7, color="#ffe7a6", bg="#2a1a14", trim="#c9a24a"):
    rect(x0, y0, x1, y1, bg)
    rect(x0 + 1, y0 + 1, x1 - 1, y0 + 2, shade(bg, 1.4))
    frame(x0 - 1, y0 - 1, x1 + 1, y1 + 1, trim)
    frame(x0 - 2, y0 - 2, x1 + 2, y1 + 2)
    label(text, (x0 + x1) / 2, (y0 + y1) / 2, size, color)


def roof():
    textured(0, 0, W, 26, ["#1c1822", "#221e2a", "#28232f", "#2e2836"], 11, speck=["#3a3444", "#15121a"], rate=0.06)
    for x in range(0, W, 16):
        rect(x, 0, x + 1, 26, "#191520")
    box3d(186, 4, 26, 10, 6, "#6a6e7a", "#4a4e5a")
    for x in range(189, 210, 3):
        rect(x, 6, x + 2, 13, "#3a3e48")
    ellipse(199, 9, 4, 3, "#2a2e36")
    shadow(201, 22, 14, 2.5, 0.6)
    for vx in (16, 34):
        rect(vx, 8, vx + 5, 18, "#5a5e68")
        rect(vx, 8, vx + 5, 10, "#7a7e88")
        frame(vx - 1, 7, vx + 6, 19)
        shadow(vx + 4, 20, 4, 1.5, 0.6)
    sx0, sx1, sy0, sy1 = 54, 170, 2, 23
    shadow((sx0 + sx1) / 2 + 2, sy1 + 2, (sx1 - sx0) / 2, 2.5, 0.5)
    rect(sx0, sy0, sx1, sy1, "#120c16")
    rect(sx0 + 1, sy0 + 1, sx1 - 1, sy0 + 2, "#2a2030")
    frame(sx0 - 1, sy0 - 1, sx1 + 1, sy1 + 1, "#3a2c40")
    frame(sx0 - 2, sy0 - 2, sx1 + 2, sy1 + 2)
    for x in range(sx0 + 3, sx1 - 2, 4):
        put(x, sy0 + 2, "#ff8ad8", EMIT)
        put(x, sy1 - 3, "#ff8ad8", EMIT)
    martini(sx0 + 8, sy0 + 5, "#7af0ff")
    martini(sx1 - 15, sy0 + 5, "#7af0ff")
    label("THE BAR", 112, 12.5, 13, "#ffe4f6", "#ff2fb0", "title", 2)
    light(112, 12, 70, "#ff4fd8", 0.9)
    light(112, 28, 40, "#ff4fd8", 0.35)


def martini(x, y, col):
    for i in range(7):
        put(x + i, y + i // 2, col, EMIT)
        put(x + 6 - i, y + i // 2, col, EMIT)
    for i in range(7):
        put(x + i, y, col, EMIT)
    rect(x + 3, y + 3, x + 4, y + 10, col, EMIT)
    rect(x + 1, y + 10, x + 6, y + 11, col, EMIT)
    put(x + 4, y + 1, "#ff6a8a", EMIT)
    light(x + 3, y + 5, 12, col, 0.5)


def kitchen():
    for y in range(30, 46):
        for x in range(8, 216):
            grout = (y - 30) % 4 == 3 or (x + (4 if ((y - 30) // 4) % 2 else 0)) % 8 == 0
            put(x, y, "#8a929a" if grout else ("#d8dee2" if (x + y) % 11 else "#e8eef0"))
    rect(8, 30, 216, 31, "#5a6068")
    rect(8, 44, 216, 46, "#6a7078")
    for y in range(46, 74):
        for x in range(8, 216):
            t = ((x - 8) // 6 + (y - 46) // 6) % 2
            put(x, y, "#c8ccd0" if t else "#6a7078")
    for x in range(8, 216, 6):
        rect(x, 46, x + 1, 74, "#5a6066")
    mul(8, 46, 216, 49, 0.7)
    for i, sx in enumerate(STOVES):
        stove(sx, i)
    for hx0 in (8, 160):
        rect(hx0 + 2, 30, hx0 + 54, 35, "#a8b0b8")
        rect(hx0 + 2, 30, hx0 + 54, 31, "#d8e0e8")
        rect(hx0 + 2, 34, hx0 + 54, 35, "#6a727a")
        frame(hx0 + 1, 29, hx0 + 55, 36)
        for x in range(hx0 + 6, hx0 + 52, 4):
            put(x, 32, "#5a626a")
    box3d(68, 32, 20, 4, 20, "#d8dce4", "#b8c0c8")
    rect(84, 42, 85, 50, "#6a727a")
    rect(70, 46, 86, 47, "#9aa2aa")
    put(72, 40, "#3aa0ff", EMIT)
    rect(92, 30, 108, 46, "#3a5a4a")
    rect(93, 31, 107, 32, "#5a7a6a")
    rect(99, 31, 100, 46, "#2a4a3a")
    put(105, 38, "#d8c040")
    frame(91, 29, 109, 46)
    rect(95, 27, 105, 30, "#3a0808")
    rect(96, 28, 104, 29, "#ff4040", EMIT)
    light(100, 29, 8, "#ff3030", 0.6)
    box3d(114, 38, 44, 8, 10, "#b8c0c8", "#8a929a")
    rect(118, 39, 132, 45, "#5a6a78")
    rect(119, 40, 131, 44, "#7a9ab0")
    put(122, 41, "#c8e8ff")
    rect(124, 37, 126, 40, "#c8ccd4")
    rect(138, 39, 154, 45, "#c89a5a")
    rect(138, 39, 154, 40, "#e0b878")
    for x, c in ((140, "#e03a2a"), (143, "#58b040"), (147, "#f0d040"), (150, "#e8e8e0")):
        rect(x, 41, x + 2, 43, c)
    for x in range(116, 156, 6):
        rect(x, 31, x + 4, 34, "#9a5a2a")
        rect(x + 1, 31, x + 3, 32, "#c87a3a")
    for lx in (30, 112, 190):
        rect(lx - 10, 26, lx + 10, 28, "#e8f4ff", EMIT)
        light(lx, 54, 46, "#d8ecff", 0.75)
    label("KITCHEN", 52, 70, 6.5, "#8a929a", "#2a2e34")


def stove(x, i):
    w = 24
    shadow(x + w / 2 + 2, 60, 13, 2.5, 0.6)
    box3d(x, 40, w, 9, 10, "#3a3e46", "#a8b0b8")
    for bx in (x + 6, x + 18):
        ellipse(bx, 44.5, 4, 2.6, "#1a1a20")
        hot = (i + bx) % 3 != 0
        ellipse(bx, 44.5, 2.6, 1.6, "#ff6a20" if hot else "#4a4e56", EMIT if hot else 0)
        put(bx - 1, 44, "#ffd070" if hot else "#5a5e66", EMIT if hot else 0)
    if i % 2 == 0:
        ellipse(x + 6, 42, 4.5, 2.4, "#6a6e78")
        ellipse(x + 6, 41.5, 3.5, 1.6, "#9a5a2a")
    else:
        rect(x + 14, 39, x + 23, 43, "#5a5e68")
        rect(x + 15, 39, x + 22, 40, "#9aa0aa")
        rect(x + 22, 40, x + 26, 41, "#2a2a30")
    rect(x + 3, 52, x + w - 3, 57, "#2a2e36")
    rect(x + 4, 53, x + w - 4, 56, "#ff8a3a" if i % 2 else "#4a3a30", EMIT if i % 2 else 0)
    for kx in range(x + 3, x + w - 2, 4):
        put(kx, 50, "#2a2a30")
    light(x + w / 2, 46, 22, "#ff8a3a", 0.6)


def back_bar():
    cap(4, 74, 220, 78, "#4a2e1e")
    for y in range(78, 94):
        for x in range(8, 216):
            put(x, y, "#2e1a12" if (x // 9 + y // 16) % 2 else "#341e14")
    for sy in (82, 88):
        rect(8, sy + 3, 216, sy + 4, "#6a4024")
        rect(8, sy + 4, 216, sy + 5, "#1e100a")
    r = random.Random(12)
    cols = ["#3fa86a", "#b0442e", "#d8a23a", "#5a8fd8", "#e0e0e8", "#6a3a1a", "#c04fa0", "#e8c060", "#58c0b0"]
    for sy in (82, 88):
        for x in range(10, 214, 3):
            if DOOR[0] - 4 <= x <= DOOR[1] + 2:
                continue
            c = r.choice(cols)
            hgt = r.choice([3, 3, 4])
            rect(x, sy + 3 - hgt, x + 2, sy + 3, c)
            put(x, sy + 3 - hgt, shade(c, 1.5))
            put(x, sy + 3 - hgt + 1, mixc(c, "#ffffff", 0.5), EMIT)
    rect(8, 92, 216, 94, "#ffb060", EMIT)
    rect(8, 93, 216, 94, "#c87030", EMIT)
    for lx in range(24, 214, 36):
        light(lx, 90, 22, "#ffb060", 0.5)
    rect(96, 74, 128, 94, "#c8ccd0")
    for y in range(78, 88):
        for x in range(98, 126):
            put(x, y, "#e8eef0" if ((x // 4 + y // 4) % 2) else "#c0c8cc", EMIT)
    rect(96, 86, 128, 90, "#b8c0c8")
    rect(96, 86, 128, 87, "#e8f0f8")
    rect(96, 90, 128, 94, "#6a727a")
    frame(95, 73, 129, 95)
    rect(97, 74, 127, 77, "#4a4e56")
    for hx0 in (102, 116):
        rect(hx0, 77, hx0 + 6, 79, "#3a3a40")
        rect(hx0 + 1, 79, hx0 + 5, 80, "#ff9a3a", EMIT)
        light(hx0 + 3, 86, 12, "#ff8a2a", 0.7)
    for x in range(100, 126, 5):
        rect(x, 80, x + 3, 84, "#fff8e0", EMIT)
        put(x + 1, 81, "#e03a2a", EMIT)
    rect(98, 79, 126, 80, "#8a929a")
    label("PASS", 112, 75.6, 6, "#ffd98a", "#3a1a08")
    neon_glass(24, 79, "#ff5ad8")
    neon_mug(188, 79, "#5ad8ff")


def neon_glass(x, y, col):
    for i in range(5):
        put(x + i, y + i, col, EMIT)
        put(x + 10 - i, y + i, col, EMIT)
    rect(x, y, x + 11, y + 1, col, EMIT)
    rect(x + 5, y + 5, x + 6, y + 11, col, EMIT)
    rect(x + 2, y + 11, x + 9, y + 12, col, EMIT)
    put(x + 7, y + 2, "#9aff5a", EMIT)
    light(x + 5, y + 6, 18, col, 0.7)


def neon_mug(x, y, col):
    rect(x, y + 2, x + 1, y + 12, col, EMIT)
    rect(x + 8, y + 2, x + 9, y + 12, col, EMIT)
    rect(x, y + 11, x + 9, y + 12, col, EMIT)
    for i in range(10):
        put(x - 1 + i, y + 1 - (i % 2), "#f4f8ff", EMIT)
    rect(x + 9, y + 4, x + 12, y + 5, col, EMIT)
    rect(x + 11, y + 4, x + 12, y + 9, col, EMIT)
    rect(x + 9, y + 8, x + 12, y + 9, col, EMIT)
    for k in range(3):
        put(x + 3 + k * 2, y + 6 + (k % 2) * 2, "#ffd040", EMIT)
    light(x + 5, y + 7, 18, col, 0.7)


def lane():
    for y in range(94, 110):
        for x in range(8, 216):
            put(x, y, "#1e1a1c" if (x % 4 == 0 or y % 4 == 0) else "#2a2428")
    mul(8, 94, 216, 97, 0.6)


def counter():
    shadow(112, 131, 104, 3, 0.55)
    top = "#5a2a18"
    rect(10, 110, 212, 120, top)
    for y in range(110, 120):
        for x in range(10, 212):
            if N2[y, x] > 0.72:
                put(x, y, shade(top, 1.12))
    rect(10, 110, 212, 111, "#8a4a2a")
    rect(10, 111, 212, 112, "#a8603a")
    rect(10, 118, 212, 120, "#3a1a0e")
    rect(200, 94, 212, 110, top)
    rect(200, 94, 201, 110, "#8a4a2a")
    for y in range(120, 128):
        for x in range(10, 212):
            panel = (x - 10) % 22 in (0, 21) or y in (120, 127)
            put(x, y, "#2a1208" if panel else ("#4a2212" if (x - 10) % 22 < 11 else "#42200f"))
    rect(10, 120, 212, 121, "#6a3820")
    rect(10, 125, 212, 126, "#d8a040")
    rect(10, 126, 212, 127, "#8a5a1a")
    frame(9, 109, 213, 128)
    frame(199, 93, 213, 111)
    rect(200, 110, 212, 111, top)
    r = random.Random(5)
    for gx in range(16, 196, 9):
        if r.random() < 0.55:
            rect(gx, 113, gx + 2, 116, "#d8eef8")
            put(gx, 113, "#ffffff", EMIT)
            put(gx + 1, 115, r.choice(["#e8a030", "#c03040", "#70d0a0", "#e8e0c0"]))
    for tx in range(60, 76, 4):
        rect(tx, 108, tx + 2, 115, "#c9a24a")
        rect(tx, 108, tx + 2, 109, "#ffe090")
        put(tx, 107, r.choice(["#e03a2a", "#3a7af0", "#f0c040", "#2a2a2a"]))
    rect(58, 114, 78, 116, "#8a6a2a")
    rect(140, 112, 150, 117, "#c8c8d0")
    rect(141, 113, 149, 114, "#e8e8f0")
    put(144, 111, "#ff4040", EMIT)
    rect(196, 112, 204, 117, "#4a2c18")
    ellipse(200, 113.5, 3, 2.2, "#f0c84a")
    put(199, 112, "#fff6c0")
    put(200, 110, "#8a6a20")
    for lx in range(30, 200, 34):
        light(lx, 116, 20, "#ffc070", 0.55)
    for sx in STOOLS:
        stool(sx)


def stool(x):
    shadow(x + 1, STOOL_Y + 4.5, 5, 1.6, 0.55)
    rect(x - 1, STOOL_Y + 1, x + 1, STOOL_Y + 5, "#8a8a94")
    ellipse(x, STOOL_Y + 5, 3, 1, "#5a5a64")
    ellipse(x, STOOL_Y, 5.2, 3.2, OUT)
    ellipse(x, STOOL_Y, 4.4, 2.5, "#b03040")
    ellipse(x - 0.6, STOOL_Y - 0.7, 3, 1.4, "#d85060")
    put(x - 2, STOOL_Y - 1, "#ff8a90")


def floor():
    for y in range(128, 404):
        for x in range(8, 216):
            row = (y - 128) // 5
            off = (row * 13) % 31
            seam = (y - 128) % 5 == 4 or (x + off) % 31 == 0
            v = 1 + (N1[y, x] - 0.5) * 0.3 + (N2[y, x] - 0.5) * 0.12
            put(x, y, "#2a1a0e" if seam else shade("#5a3a20", v))
    mul(8, 128, 216, 132, 0.7)


def walls():
    cap(4, 26, 220, 30)
    for x0, x1 in ((4, 8), (216, 220)):
        rect(x0, 30, x1, 404, "#4a1e1a")
        rect(x0, 30, x0 + 1, 404, "#6a2e26")
        frame(x0 - 1, 25, x1 + 1, 405)
    for y in range(30, 404, 3):
        rect(4, y, 8, y + 1, "#3a1410")
        rect(216, y, 220, y + 1, "#3a1410")
    rect(0, 26, 3, 430, "#141018")
    rect(221, 26, 224, 430, "#141018")
    mul(8, 30, 11, 404, 0.75)
    mul(213, 30, 216, 404, 0.85)


def jukebox():
    x0, y0, x1, y1 = JUKE
    w = x1 - x0
    shadow((x0 + x1) / 2 + 3, y1 + 1, w / 2 + 2, 3, 0.5)
    rect(x0, y0 + 10, x1, y1, "#6a2a1a")
    ellipse((x0 + x1) / 2, y0 + 10, w / 2, 10, "#6a2a1a")
    ellipse((x0 + x1) / 2, y0 + 10, w / 2 - 2, 8, "#2a1430")
    cx = (x0 + x1) / 2
    rainbow = ["#ff3030", "#ff9a3a", "#ffe14a", "#5aff8a", "#5ad8ff", "#7a5cff", "#ff5ad8"]
    for i, a in enumerate(range(180, 361, 6)):
        k = rainbow[(i // 2) % len(rainbow)]
        put(cx + (w / 2 - 1) * math.cos(math.radians(a)), y0 + 10 + 9.5 * math.sin(math.radians(a)), k, EMIT)
    for y in range(y0 + 10, y1 - 3):
        put(x0, y, rainbow[(y // 2) % 7], EMIT)
        put(x0 + 1, y, rainbow[(y // 2 + 1) % 7], EMIT)
        put(x1 - 1, y, rainbow[(y // 2) % 7], EMIT)
        put(x1 - 2, y, rainbow[(y // 2 + 1) % 7], EMIT)
    ellipse(cx, y0 + 11, 6, 5, "#3a1a4a")
    ellipse(cx, y0 + 11, 4.5, 3.5, "#141018")
    ellipse(cx, y0 + 11, 1.6, 1.2, "#ffd040", EMIT)
    for a in range(0, 360, 60):
        put(cx + 3.2 * math.cos(math.radians(a)), y0 + 11 + 2.4 * math.sin(math.radians(a)), "#5a3a6a")
    rect(x0 + 3, y0 + 17, x1 - 3, y0 + 21, "#e8e0c0", EMIT)
    for x in range(x0 + 4, x1 - 3, 2):
        put(x, y0 + 18, "#c0302a", EMIT)
        put(x, y0 + 20, "#3a5ad8", EMIT)
    rect(x0 + 3, y0 + 22, x1 - 3, y0 + 23, "#c9a24a")
    for y in range(y0 + 24, y1 - 3):
        for x in range(x0 + 3, x1 - 3):
            put(x, y, "#2a1a2a" if (x + y) % 2 else "#4a2a3a")
    for x in range(x0 + 4, x1 - 3, 3):
        rect(x, y0 + 24, x + 1, y1 - 3, "#c9a24a")
    rect(x0, y1 - 3, x1, y1, "#c9a24a")
    rect(x0, y1 - 3, x1, y1 - 2, "#ffe090")
    for x in range(x0 + 2, x1 - 1, 3):
        put(x, y1 - 1, "#ff5ad8", EMIT)
    frame(x0 - 1, y0 - 1 + 2, x1 + 1, y1 + 1)
    light(cx, y0 + 16, 26, "#ff5ad8", 0.8)
    light(cx + 6, y0 + 24, 20, "#5ad8ff", 0.5)
    for (nx, ny) in ((40, 150), (46, 160), (36, 166)):
        put(nx, ny, "#ffe14a", EMIT)
        put(nx + 1, ny - 1, "#ffe14a", EMIT)
        rect(nx + 1, ny - 4, nx + 2, ny, "#ffe14a", EMIT)


def dance():
    x0, y0, x1, y1 = DANCE
    cols = ["#ff3a8a", "#3ad8ff", "#ffd03a", "#8a5aff", "#3aff8a", "#ff7a3a"]
    r = random.Random(8)
    for ty in range(y0, y1, 8):
        for tx in range(x0, x1, 8):
            c = r.choice(cols)
            lit = r.random() < 0.55
            base = shade(c, 0.85) if lit else shade(c, 0.32)
            rect(tx, ty, min(x1, tx + 8), min(y1, ty + 8), base, EMIT if lit else 0)
            rect(tx, ty, min(x1, tx + 8), ty + 1, shade(base, 1.35), EMIT if lit else 0)
            rect(tx + 2, ty + 2, tx + 4, ty + 3, mixc(base, "#ffffff", 0.5), EMIT if lit else 0)
            rect(tx, ty, tx + 1, min(y1, ty + 8), "#141018")
            rect(tx, ty + 7, min(x1, tx + 8), ty + 8, "#141018")
            if lit:
                light(tx + 4, ty + 4, 9, c, 0.35)
    frame(x0 - 1, y0 - 1, x1 + 1, y1 + 1, "#c9a24a")
    frame(x0 - 2, y0 - 2, x1 + 2, y1 + 2)


def pool():
    x0, y0, x1, y1 = POOL
    shadow((x0 + x1) / 2 + 3, y1 + 2, (x1 - x0) / 2 + 2, 4, 0.5)
    for lx in (x0 + 6, x1 - 8):
        rect(lx, y1 - 4, lx + 3, y1 + 1, "#2a140a")
    rect(x0, y0, x1, y1 - 5, "#5a2a14")
    rect(x0, y0, x1, y0 + 1, "#8a4a24")
    rect(x0 + 4, y0 + 4, x1 - 4, y1 - 9, "#1e7a44")
    for y in range(y0 + 4, y1 - 9):
        for x in range(x0 + 4, x1 - 4):
            if (x + y * 3) % 7 == 0:
                put(x, y, "#22864a")
    rect(x0 + 4, y0 + 4, x1 - 4, y0 + 5, "#14502c")
    rect(x0 + 4, y0 + 4, x0 + 5, y1 - 9, "#14502c")
    for (px, py) in ((x0 + 4, y0 + 4), (x1 - 6, y0 + 4), (x0 + 4, (y0 + y1) // 2 - 3), (x1 - 6, (y0 + y1) // 2 - 3), (x0 + 4, y1 - 11), (x1 - 6, y1 - 11)):
        rect(px, py, px + 2, py + 2, "#0a0a0c")
    rect(x0, y1 - 5, x1, y1 - 1, "#3a1a0a")
    rect(x0, y1 - 5, x1, y1 - 4, "#6a3418")
    frame(x0 - 1, y0 - 1, x1 + 1, y1)
    for i in range(3):
        put(x0 + 4 + 3 + i * 2, y0 + 8 + i * 3, "#d8c8ff")
    balls = [((x0 + x1) // 2, y0 + 14, "#f4f4f0"), (x0 + 10, y0 + 40, "#e03a2a"), (x0 + 16, y0 + 43, "#f0d040"), (x0 + 13, y0 + 46, "#3a5ad8"),
             (x0 + 19, y0 + 47, "#141014"), (x0 + 9, y0 + 49, "#58b040"), (x1 - 10, y0 + 30, "#a04ad8")]
    for bx, by, c in balls:
        rect(bx, by, bx + 2, by + 2, c)
        put(bx, by, mixc(c, "#ffffff", 0.6))
    for i in range(22):
        put(x0 + 20 - i * 0.2, y0 + 16 + i, "#d8b070")
    lx, ly = (x0 + x1) / 2, (y0 + y1) / 2 - 2
    light(lx, ly, 40, "#e8ffd8", 0.75)


def table(tx, ty):
    shadow(tx + 3, ty + 7, 11, 3, 0.5)
    for cx in (tx - 11, tx + 11):
        ellipse(cx, ty + 3, 4, 2.6, OUT)
        ellipse(cx, ty + 3, 3.2, 1.9, "#7a3a24")
        ellipse(cx - 0.5, ty + 2.4, 2, 1, "#9a5030")
        rect(cx - 1, ty + 5, cx + 1, ty + 7, "#2a140a")
    rect(tx - 1, ty + 3, tx + 2, ty + 8, "#2a140a")
    ellipse(tx, ty + 8, 4, 1.2, "#1e0e08")
    ellipse(tx, ty + 1.2, 9.4, 5.6, OUT)
    ellipse(tx, ty + 1.2, 8.6, 4.8, "#3a1e0e")
    ellipse(tx, ty, 8.6, 4.6, OUT)
    ellipse(tx, ty, 7.8, 3.9, "#6a3a1e")
    ellipse(tx - 1.5, ty - 1, 4.5, 1.8, "#7e4a26")
    rect(tx - 1, ty - 3, tx + 1, ty + 1, "#f4f0e0")
    put(tx, ty - 4, "#ffd36a", EMIT)
    put(tx - 1, ty - 3, "#ffb84a", EMIT)
    rect(tx + 3, ty - 1, tx + 5, ty + 2, "#d8a040")
    put(tx + 3, ty - 1, "#fff4d0")
    light(tx, ty - 2, 20, "#ffc060", 0.85)


def high_table(tx, ty):
    shadow(tx + 3, ty + 9, 6, 2, 0.5)
    rect(tx - 1, ty + 1, tx + 1, ty + 9, "#8a8a94")
    rect(tx - 1, ty + 1, tx, ty + 9, "#b8b8c4")
    ellipse(tx, ty + 9, 3.5, 1.2, "#3a3a40")
    ellipse(tx, ty, 6.2, 3.8, OUT)
    ellipse(tx, ty, 5.4, 3.1, "#2a2a32")
    ellipse(tx - 1, ty - 0.8, 3.5, 1.5, "#4a4a56")
    rect(tx - 2, ty - 3, tx, ty, "#e8b040")
    put(tx - 2, ty - 3, "#fff4d0")
    rect(tx + 1, ty - 2, tx + 3, ty, "#5a2a1a")
    light(tx, ty, 12, "#ffb060", 0.4)


def booth():
    x0, y0, x1, y1 = BOOTH
    shadow((x0 + x1) / 2 + 2, y1 + 1, (x1 - x0) / 2, 3, 0.5)
    for y in range(y0 + 10, y1):
        for x in range(x0 + 2, x1 - 2):
            put(x, y, "#3a1a3a" if (x + y) % 6 else "#4a2448")
    leather, dark = "#8a1a3a", "#5a0e24"
    rect(x0, y0, x1, y0 + 10, leather)
    for x in range(x0 + 4, x1 - 2, 8):
        rect(x, y0 + 1, x + 1, y0 + 9, dark)
    rect(x0, y0, x1, y0 + 1, "#c83a5a")
    rect(x0, y0 + 8, x1, y0 + 10, dark)
    ya = y0 + 32
    shadow(x0 + 6, ya + 2, 6, 2, 0.5)
    rect(x0, y0, x0 + 8, ya, leather)
    rect(x0, y0, x0 + 1, ya, "#c83a5a")
    rect(x0 + 6, y0 + 10, x0 + 8, ya, dark)
    rect(x0, ya - 3, x0 + 8, ya, dark)
    frame(x0 - 1, y0 - 1, x1 + 1, y0 + 11)
    frame(x0 - 1, y0 - 1, x0 + 9, ya + 1)
    tx0, ty0 = x0 + 22, y0 + 20
    shadow(tx0 + 14, ty0 + 12, 15, 2.5, 0.55)
    box3d(tx0, ty0, 28, 7, 4, "#2a2a32", "#14141a")
    rect(tx0 + 4, ty0 + 2, tx0 + 7, ty0 + 5, "#e8b040")
    rect(tx0 + 18, ty0 + 1, tx0 + 21, ty0 + 5, "#a8e0f0")
    put(tx0 + 12, ty0 + 2, "#ffd36a", EMIT)
    light(tx0 + 12, ty0, 26, "#ff6ac8", 0.55)
    for i, x in enumerate(range(x0 + 12, x1 - 4, 14)):
        rect(x, y0 - 3, x + 8, y0 - 1, "#ff4fd8" if i % 2 else "#7a5cff", EMIT)
        light(x + 4, y0 + 2, 14, "#ff4fd8" if i % 2 else "#7a5cff", 0.5)


def rug(x0, y0, x1, y1):
    for y in range(y0, y1):
        for x in range(x0, x1):
            edge = min(x - x0, x1 - 1 - x, y - y0, y1 - 1 - y)
            if edge == 0:
                c = "#2a0c14"
            elif edge in (1, 2):
                c = "#c9a24a" if (x + y) % 2 else "#8a6a2a"
            elif edge == 4:
                c = "#c9a24a"
            else:
                d = abs((x - (x0 + x1) / 2) / (x1 - x0)) + abs((y - (y0 + y1) / 2) / (y1 - y0))
                c = "#7a1a2a" if int(d * 14) % 3 else "#5a1020"
            put(x, y, c)


def arcade(x0, by):
    w = 16
    shadow(x0 + w / 2 + 2, by + 1, 10, 2, 0.5)
    rect(x0, by - 30, x0 + w, by, "#2a2a5a")
    rect(x0, by - 30, x0 + w, by - 29, "#5a5aa8")
    rect(x0 + 1, by - 29, x0 + w - 1, by - 25, "#ff4fd8", EMIT)
    rect(x0 + 3, by - 28, x0 + w - 3, by - 26, "#ffe060", EMIT)
    rect(x0 + 2, by - 24, x0 + w - 2, by - 15, "#101018")
    rect(x0 + 3, by - 23, x0 + w - 3, by - 16, "#1a3a6a", EMIT)
    for (px, py, c) in ((5, 20, "#ffe060"), (9, 18, "#ff4a4a"), (11, 21, "#5aff8a"), (7, 17, "#5ad8ff")):
        put(x0 + px, by - py, c, EMIT)
    rect(x0 + 1, by - 14, x0 + w - 1, by - 10, "#3a3a6a")
    rect(x0 + 1, by - 14, x0 + w - 1, by - 13, "#6a6ab0")
    put(x0 + 4, by - 13, "#ff3030")
    put(x0 + 4, by - 14, "#1a1a1a")
    for bx in (8, 10, 12):
        put(x0 + bx, by - 12, "#ffe060")
    rect(x0 + 2, by - 9, x0 + w - 2, by - 1, "#22224a")
    rect(x0 + 6, by - 7, x0 + 10, by - 5, "#ff8a3a", EMIT)
    rect(x0 - 1, by - 31, x0, by, "#ff4fd8", EMIT)
    rect(x0 + w, by - 31, x0 + w + 1, by, "#5ad8ff", EMIT)
    frame(x0 - 2, by - 32, x0 + w + 2, by + 1)
    light(x0 + w / 2, by - 18, 22, "#5a8aff", 0.7)


def plant(x, by):
    shadow(x + 2, by + 1, 5, 1.5, 0.55)
    box3d(x - 4, by - 7, 8, 2, 5, "#8a5a3a", "#6a3a22")
    r = random.Random(x)
    for _ in range(26):
        a = r.uniform(math.pi, 2 * math.pi)
        d = r.uniform(1, 8)
        px, py = x + d * math.cos(a) * 0.9, by - 8 + d * math.sin(a) * 1.4
        put(px, py, r.choice(["#2a6a3a", "#3a8a4a", "#58a85a"]))
    put(x, by - 18, "#78c06a")


def coat_rack(x, by):
    shadow(x + 2, by, 4, 1.5, 0.5)
    rect(x, by - 18, x + 1, by, "#3a2010")
    ellipse(x, by, 3, 1, "#2a140a")
    rect(x - 3, by - 16, x + 4, by - 15, "#3a2010")
    rect(x - 4, by - 15, x - 1, by - 8, "#7a2a2a")
    rect(x + 2, by - 15, x + 5, by - 10, "#2a4a6a")


def front():
    cap(4, 404, DOOR[0], 408)
    cap(DOOR[1], 404, 220, 408)
    for x0, x1 in ((0, DOOR[0]), (DOOR[1], W)):
        brick_face(x0, 408, x1, 426)
    for x0, x1 in ((16, 86), (138, 208)):
        rect(x0, 410, x1, 422, "#ffc070", EMIT)
        for y in range(410, 422):
            for x in range(x0, x1):
                v = 0.85 + 0.15 * math.sin((x - x0) * 0.25 + y * 0.1)
                put(x, y, shade("#ffb860", v), EMIT)
        rect(x0, 410, x1, 411, "#fff0c8", EMIT)
        for x in range(x0 + 17, x1 - 2, 18):
            rect(x, 410, x + 1, 422, "#2a1410")
        frame(x0 - 1, 409, x1 + 1, 423, "#2a1410")
        rect(x0 - 1, 422, x1 + 1, 424, "#6a3a2a")
        for k in range(6):
            sx = x0 + 6 + k * 11
            rect(sx, 416, sx + 3, 422, "#4a2a20", EMIT)
            rect(sx, 414, sx + 3, 416, "#5a3426", EMIT)
        light((x0 + x1) / 2, 432, 44, "#ffb060", 0.85)
    rect(24, 412, 46, 418, "#2a0a20", EMIT)
    label("OPEN", 35, 415, 6, "#ff6ad8", "#5a0a3a")
    light(35, 415, 12, "#ff4fd8", 0.6)
    rect(DOOR[0], 404, DOOR[1], 426, "#5a3a20")
    for y in range(404, 426):
        for x in range(DOOR[0], DOOR[1]):
            put(x, y, shade("#6a4426", 1 + (N2[y, x] - 0.5) * 0.2))
    rect(DOOR[0] + 2, 416, DOOR[1] - 2, 424, "#4a1418")
    for x in range(DOOR[0] + 3, DOOR[1] - 3, 2):
        put(x, 418, "#6a2428")
        put(x + 1, 421, "#6a2428")
    for x in (DOOR[0] - 2, DOOR[1]):
        rect(x, 398, x + 2, 426, "#2a1410")
        rect(x, 398, x + 1, 426, "#6a3a24")
    rect(DOOR[0] - 4, 396, DOOR[1] + 4, 400, "#c9a24a")
    rect(DOOR[0] - 4, 396, DOOR[1] + 4, 397, "#ffe090")
    frame(DOOR[0] - 5, 395, DOOR[1] + 5, 401)
    put(DOOR[0] + 1, 412, "#ffe090")
    light(112, 414, 30, "#ffc070", 0.9)
    for x in (DOOR[0] - 8, DOOR[1] + 6):
        rect(x, 410, x + 3, 414, "#3a3a40")
        rect(x, 414, x + 3, 416, "#fff0c0", EMIT)
        light(x + 1, 418, 14, "#ffd890", 0.7)


def sidewalk():
    for y in range(426, 460):
        for x in range(W):
            slab = (x % 14 == 0) or ((y - 426) % 10 == 9)
            v = 1 + (N1[y, x] - 0.5) * 0.25 + (BAYER[y % 4, x % 4] - 0.5) * 0.05
            put(x, y, "#2a2a32" if slab else shade("#4a4a56", v))
    mul(0, 426, W, 430, 0.6)
    rect(0, 458, W, 462, "#6a6a76")
    rect(0, 458, W, 459, "#8a8a96")
    rect(0, 461, W, 462, "#2a2a30")
    for y in range(508, H):
        for x in range(W):
            slab = (x % 14 == 7) or ((y - 508) % 10 == 9)
            v = 1 + (N1[y, x] - 0.5) * 0.25
            put(x, y, "#2a2a32" if slab else shade("#4a4a56", v))
    rect(0, 506, W, 510, "#6a6a76")
    rect(0, 506, W, 507, "#8a8a96")
    rect(2, 506, 56, 510, "#d8b020")
    rect(2, 506, 56, 507, "#f0d050")


def road():
    textured(0, 462, W, 506, ["#16161c", "#1a1a22", "#1e1e26", "#22222a"], 21, speck=["#2a2a34", "#101014"], rate=0.05)
    for x in range(-4, W, 18):
        if 58 <= x <= 90:
            continue
        rect(x, 483, x + 9, 485, "#c8a020")
        rect(x, 483, x + 9, 484, "#e8c040")
    for y in range(464, 506, 5):
        rect(60, y, 88, y + 3, "#d8d8dc")
        rect(60, y, 88, y + 1, "#f0f0f4")
        for x in range(60, 88):
            if N2[y + 1, x] > 0.7:
                put(x, y + 1, "#a8a8b0")
    ellipse(110, 498, 5, 2.4, "#2a2a30")
    ellipse(110, 498, 4, 1.7, "#3a3a44")
    for x in range(107, 114, 2):
        put(x, 498, "#22222a")
    for y in range(490, 497):
        for x in range(150, 176):
            d = ((x - 163) / 13) ** 2 + ((y - 493.5) / 3.5) ** 2
            if d < 1:
                img[y, x] = img[y, x] * 0.4 + np.array(hx("#2a3a5a")) * 0.6
    for x in range(154, 172, 3):
        put(x, 493, "#ff6ad8", EMIT)
    rect(0, 462, W, 464, "#101014")


def lamp(x, by):
    shadow(x + 3, by + 1, 4, 1.4, 0.55)
    rect(x - 1, by - 30, x + 1, by, "#3a3a44")
    rect(x - 1, by - 30, x, by, "#6a6a78")
    rect(x - 2, by - 2, x + 2, by, "#2a2a30")
    rect(x - 4, by - 34, x + 4, by - 30, "#2a2a34")
    rect(x - 3, by - 31, x + 3, by - 29, "#fff4c0", EMIT)
    rect(x - 2, by - 30, x + 2, by - 29, "#ffffff", EMIT)
    frame(x - 5, by - 35, x + 5, by - 28)
    light(x, by - 6, 34, "#ffd890", 0.9)
    light(x, by - 30, 10, "#fff4d0", 0.8)


def bench(x0, y0, x1):
    shadow((x0 + x1) / 2 + 2, y0 + 9, (x1 - x0) / 2, 1.8, 0.55)
    for lx in (x0 + 2, x1 - 4):
        rect(lx, y0 + 5, lx + 2, y0 + 9, "#2a2a30")
    rect(x0, y0, x1, y0 + 2, "#7a5030")
    rect(x0, y0 + 3, x1, y0 + 6, "#8a5a34")
    rect(x0, y0 + 3, x1, y0 + 4, "#aa7244")
    frame(x0 - 1, y0 - 1, x1 + 1, y0 + 7)


def bus_stop():
    x0, x1 = 146, 214
    shadow((x0 + x1) / 2 + 3, 444, (x1 - x0) / 2, 2.5, 0.55)
    for y in range(428, 440):
        for x in range(x0, x1):
            img[y, x] = img[y, x] * 0.45 + np.array(hx("#6a9ab8")) * 0.35
    rect(x0, 428, x1, 429, "#a8d0e8")
    rect(x0 + 4, 429, x0 + 22, 439, "#e8f4ff", EMIT)
    rect(x0 + 5, 430, x0 + 21, 438, "#3a7ad8", EMIT)
    rect(x0 + 7, 432, x0 + 19, 434, "#ffe060", EMIT)
    rect(x0 + 7, 435, x0 + 15, 436, "#ffffff", EMIT)
    light(x0 + 13, 442, 18, "#bfe0ff", 0.75)
    rect(x0 - 2, 424, x1 + 2, 428, "#3a4a5a")
    rect(x0 - 2, 424, x1 + 2, 425, "#7a9ab0")
    frame(x0 - 3, 423, x1 + 3, 429)
    for px in (x0 - 1, x1 - 1):
        rect(px, 428, px + 2, 446, "#5a6a7a")
        rect(px, 428, px + 1, 446, "#8aa0b4")
    bench(x0 + 26, 436, x1 - 4)
    sx = 140
    shadow(sx + 2, 455, 3, 1, 0.55)
    rect(sx, 430, sx + 1, 455, "#6a6a78")
    ellipse(sx + 0.5, 430, 5, 5, OUT)
    ellipse(sx + 0.5, 430, 4.2, 4.2, "#2a6ad8")
    ellipse(sx + 0.5, 430, 3, 3, "#e8f0ff")
    label("BUS", sx + 0.8, 430.2, 4.4, "#2a6ad8", "#e8f0ff", "small", 0)
    label("BUS STOP", (x0 + x1) / 2 + 13, 425.8, 5, "#e8f4ff", "#1a2a3a")


def taxi_stand():
    x = 6
    rect(x, 512, x + 1, 527, "#6a6a78")
    rect(x - 3, 510, x + 14, 517, "#f0c020")
    rect(x - 3, 510, x + 14, 511, "#fff080")
    frame(x - 4, 509, x + 15, 518)
    label("TAXI", x + 5.5, 513.6, 5.5, "#1a1220", "#f0c020", "small", 0)
    light(x + 5, 514, 16, "#ffd040", 0.6)


def scene():
    roof()
    walls()
    kitchen()
    back_bar()
    lane()
    floor()
    counter()
    rug(18, 312, 128, 360)
    dance()
    jukebox()
    pool()
    for t in ROUND:
        table(*t)
    for t in HIGH:
        high_table(*t)
    booth()
    plant(14, 400)
    arcade(198, 322)
    coat_rack(90, 402)
    sidewalk()
    road()
    front()
    bench(16, 434, 44)
    bus_stop()
    for x, by in LAMPS_TOP:
        lamp(x, by)
    for x, by in LAMPS_BOT:
        lamp(x, by)
    taxi_stand()
    light(112, 260, 120, "#ffb060", 0.25)


def apply_lighting():
    ys, xs = np.mgrid[0:H, 0:W]
    lm = np.zeros((H, W, 3))
    for (lx, ly, r, col, s) in LIGHTS:
        d = np.sqrt(((xs - lx) / r) ** 2 + ((ys - ly) / (r * 0.8)) ** 2)
        f = np.clip(1 - d, 0, 1) ** 1.4 * s
        lm += f[..., None] * np.array(col)[None, None, :]
    inside = (xs >= 4) & (xs < 220) & (ys >= 26) & (ys < 408)
    amb = np.where(inside[..., None], np.array([0.5, 0.42, 0.5]), np.array([0.36, 0.38, 0.62]))
    total = amb + lm * 0.85
    q = 0.07
    dith = (BAYER[ys % 4, xs % 4] - 0.5)[..., None] * q
    total = np.minimum(np.floor((total + dith) / q + 0.5) * q, 1.2)
    out = img.copy()
    w = kind == 0
    out[w] = img[w] * total[w]
    e = kind == EMIT
    out[e] = img[e] * np.minimum(1.05, 0.9 + lm[e] * 0.15)
    return np.clip(out, 0, 255)


FONTS = {"title": ("/System/Library/Fonts/Avenir Next.ttc", 2), "small": ("/System/Library/Fonts/Avenir Next Condensed.ttc", 2)}


def font(k, size):
    path, idx = FONTS[k]
    try:
        return ImageFont.truetype(path, size, index=idx)
    except Exception:
        return ImageFont.truetype("/System/Library/Fonts/SFNSMono.ttf", size)


def draw_labels(big):
    d = ImageDraw.Draw(big)
    for (text, cx, cy, size, color, stroke, fk, sw) in LABELS:
        f = font(fk, int(size * 1.5))
        bb = d.textbbox((0, 0), text, font=f)
        x = cx * SCALE - (bb[2] - bb[0]) / 2 - bb[0]
        y = cy * SCALE - (bb[3] - bb[1]) / 2 - bb[1]
        d.text((round(x), round(y)), text, font=f, fill=hx(color), stroke_width=sw, stroke_fill=hx(stroke))


SPRITE_TINT = np.array([0.94, 0.92, 1.0])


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


def to_rgba(a, c, tint=True):
    out = np.zeros(a.shape + (4,), np.uint8)
    out[..., :3] = np.clip(c * (SPRITE_TINT if tint else 1.0), 0, 255).astype(np.uint8)
    out[..., 3] = np.where(a, 255, 0)
    return out


def fit(rgba, w, h):
    sh, sw = rgba.shape[:2]
    out = np.zeros((h, w, 4), np.uint8)
    ox, oy = (w - sw) // 2, h - sh
    for y in range(sh):
        for x in range(sw):
            yy, xx = y + oy, x + ox
            if 0 <= yy < h and 0 <= xx < w and rgba[y, x, 3]:
                out[yy, xx] = rgba[y, x]
    return out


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

    def frame(self, x0, y0, x1, y1, col=OUT):
        self.rect(x0, y0, x1, y0 + 1, col)
        self.rect(x0, y1 - 1, x1, y1, col)
        self.rect(x0, y0, x0 + 1, y1, col)
        self.rect(x1 - 1, y0, x1, y1, col)


def wheel(p, cx, cy, r=4.5):
    p.ellipse(cx, cy, r, r, OUT)
    p.ellipse(cx, cy, r - 1, r - 1, "#26262e")
    p.ellipse(cx, cy, r - 2.6, r - 2.6, "#9aa0ac")
    p.put(cx - 1, cy - 1, "#d8dce4")


def bus_art():
    p = Pix(88, 36)
    body, dark, stripe = "#2a5a8a", "#1a3a5e", "#f0c020"
    p.rect(2, 6, 86, 12, "#b8c0cc")
    p.rect(2, 6, 86, 7, "#dce4ec")
    p.rect(54, 7, 70, 11, "#8a94a2")
    p.rect(2, 12, 86, 31, body)
    p.rect(2, 12, 86, 13, "#4a7aaa")
    for x in range(6, 66, 10):
        p.rect(x, 14, x + 8, 21, "#ffd890")
        p.rect(x, 14, x + 8, 15, "#fff4d0")
        p.rect(x + 1, 18, x + 3, 21, "#5a3a2a")
        p.rect(x + 5, 17, x + 7, 21, "#3a2a3a")
        p.frame(x - 1, 13, x + 9, 22, dark)
    p.rect(70, 14, 78, 30, "#a8d8f0")
    p.rect(73, 14, 75, 30, dark)
    p.frame(69, 13, 79, 31, dark)
    p.rect(80, 13, 86, 23, "#9ad0f0")
    p.rect(81, 14, 83, 16, "#e8f8ff")
    p.rect(2, 23, 68, 25, stripe)
    p.rect(80, 24, 86, 26, stripe)
    p.rect(83, 27, 86, 30, "#fff4c0")
    p.rect(2, 27, 5, 30, "#ff3030")
    p.rect(2, 30, 86, 31, dark)
    p.rect(0, 30, 88, 32, "#3a3a44")
    p.rect(1, 1, 51, 11, "#f6ead0")
    p.rect(1, 1, 51, 2, "#fff8e8")
    p.rect(1, 10, 51, 11, "#d8c8a0")
    p.frame(0, 0, 52, 12)
    p.rect(10, 11, 12, 13, "#5a5a64")
    p.rect(40, 11, 42, 13, "#5a5a64")
    wheel(p, 16, 31)
    wheel(p, 62, 31)
    return p


def taxi_art():
    p = Pix(48, 26)
    body, dark = "#f0c020", "#b08a10"
    p.rect(17, 0, 31, 4, "#fff4a0")
    p.rect(17, 0, 31, 1, "#ffffff")
    for x in range(19, 30, 3):
        p.put(x, 2, "#3a2a10")
    p.frame(16, -1, 32, 5)
    p.rect(9, 5, 39, 9, "#e8b818")
    p.rect(9, 5, 39, 6, "#ffe070")
    p.rect(2, 9, 46, 20, body)
    p.rect(2, 9, 46, 10, "#ffe070")
    p.rect(11, 10, 23, 15, "#5a7a9a")
    p.rect(25, 10, 37, 15, "#5a7a9a")
    p.rect(12, 11, 15, 12, "#b8d8f0")
    p.rect(26, 11, 29, 12, "#b8d8f0")
    p.rect(30, 12, 33, 15, "#3a2a2a")
    for x in range(4, 44, 2):
        p.put(x, 16 + (x // 2) % 2, "#1a1a1a")
        p.put(x + 1, 17 - (x // 2) % 2, "#f8f0d0")
    p.rect(42, 12, 46, 14, "#fff4c0")
    p.rect(2, 12, 4, 14, "#ff3030")
    p.rect(24, 10, 25, 20, dark)
    p.rect(2, 19, 46, 21, "#3a3a44")
    wheel(p, 11, 21, 4)
    wheel(p, 37, 21, 4)
    return p


def drink_art():
    p = Pix(6, 8)
    p.rect(0, 0, 5, 2, "#fff8e8")
    p.rect(0, 2, 5, 8, "#e8a028")
    p.rect(1, 3, 2, 7, "#ffd070")
    p.rect(0, 7, 5, 8, "#c88a20")
    p.rect(5, 3, 6, 6, "#d8e4ec")
    return p


def bell_art():
    p = Pix(12, 8)
    p.rect(5, 0, 7, 1, "#8a6a20")
    p.ellipse(6, 4.5, 4, 3.5, "#f0c84a")
    p.rect(2, 4, 10, 6, "#f0c84a")
    p.put(4, 3, "#fff6c0")
    p.rect(0, 6, 12, 8, "#4e2c1c")
    p.rect(0, 6, 12, 7, "#6a3e26")
    return p


def cigarette_art():
    p = Pix(6, 2)
    p.rect(0, 0, 2, 2, "#d89a5a")
    p.rect(2, 0, 6, 1, "#ffffff")
    p.rect(2, 1, 6, 2, "#d8d8dc")
    return p


def flyer_art():
    p = Pix(10, 10)
    p.rect(1, 1, 9, 9, "#ff6ad8")
    p.rect(0, 0, 8, 8, "#fff0fa")
    p.rect(1, 1, 7, 3, "#ff4fb8")
    p.rect(1, 4, 7, 5, "#3a2a4a")
    p.rect(1, 6, 5, 7, "#3a2a4a")
    return p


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


def sprites(dst):
    os.makedirs(dst, exist_ok=True)

    def person(name, sp, acc, size):
        a, c = render_grid(sp() if callable(sp) else sp, acc)
        svg_write(fit(to_rgba(a, c), *size), f"{dst}/{name}.svg")

    for i, sp in enumerate(C.PATRONS):
        person(f"rc_{i}", sp, C.RC, ITEM)
        person(f"cmt_{i}", sp, C.CMT, ITEM)
    for i, sp in enumerate(C.TASKS):
        person(f"task_{i}", sp, C.TASK, ITEM)
    for i, sp in enumerate(C.WALKERS):
        person(f"walker_{i}", sp, {}, ITEM)
    for name, sp in (("bartender", C.BARTENDER), ("chef", C.CHEF), ("promoter", C.PROMOTER), ("driver", C.DRIVER)):
        person(name, sp, {}, STAFF)
    for name, fn, ol in (("bus", bus_art, True), ("taxi", taxi_art, True), ("drink", drink_art, False), ("bell", bell_art, False), ("cigarette", cigarette_art, False), ("flyer", flyer_art, True)):
        p = fn()
        if ol:
            a, c = outline_inside(p)
        else:
            a, c = p.a, p.c
        svg_write(to_rgba(a, c), f"{dst}/{name}.svg")


def main(out_dir):
    scene()
    lit = apply_lighting()
    big = Image.fromarray(lit.astype(np.uint8)).resize((W * SCALE, H * SCALE), Image.NEAREST)
    draw_labels(big)
    big.save(os.path.join(out_dir, "world-v2.png"))
    sprites(os.path.join(out_dir, "sprites"))
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else HERE)
