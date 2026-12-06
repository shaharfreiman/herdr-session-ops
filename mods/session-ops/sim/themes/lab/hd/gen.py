import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import art as A

W, H = 224, 528
SCALE = 2
OUT = A.OUT
EMIT = 2
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
hx, shade = A.hx, A.shade

img = np.zeros((H, W, 3), float)
kind = np.zeros((H, W), np.uint8)
LIGHTS, LABELS = [], []


def mixc(a, b, t):
    a, b = hx(a), hx(b)
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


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


def shadow(cx, cy, rx, ry, f=0.6):
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if 0 <= x < W and 0 <= y < H and ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                img[y, x] *= f


def light(x, y, r, color, s=1.0):
    LIGHTS.append((x, y, r, tuple(v / 255 for v in hx(color)), s))


def label(text, cx, cy, size=10, color="#eaf6ff", stroke=None):
    LABELS.append((text, cx, cy, size, color, stroke))


def value_noise(seed, scale):
    r = np.random.RandomState(seed)
    g = r.rand(H // scale + 2, W // scale + 2)
    ys, xs = np.mgrid[0:H, 0:W] / scale
    x0, y0 = xs.astype(int), ys.astype(int)
    fx, fy = xs - x0, ys - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = g[y0, x0] * (1 - fx) + g[y0, x0 + 1] * fx
    b = g[y0 + 1, x0] * (1 - fx) + g[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


N1, N2 = value_noise(3, 9), value_noise(5, 4)


def textured(x0, y0, x1, y1, shades, seed=1, speck=None, rate=0.0):
    r = random.Random(seed)
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            v = N1[y, x] * 0.7 + N2[y, x] * 0.3 + (BAYER[y % 4, x % 4] - 0.5) * 0.18
            put(x, y, shades[min(len(shades) - 1, max(0, int(v * len(shades))))])
            if speck and r.random() < rate:
                put(x, y, r.choice(speck))


def tiles(x0, y0, x1, y1, base, tw=8, th=6, seed=0):
    r = random.Random(seed)
    for ty in range(y0, y1, th):
        for tx in range(x0, x1, tw):
            f = 1 + r.uniform(-0.05, 0.05)
            col = shade(base, f)
            rect(tx, ty, min(x1, tx + tw), min(y1, ty + th), col)
            rect(tx, ty, min(x1, tx + tw), ty + 1, shade(col, 1.18))
            rect(tx, ty, tx + 1, min(y1, ty + th), shade(col, 1.08))
            rect(tx, min(y1, ty + th) - 1, min(x1, tx + tw), min(y1, ty + th), shade(col, 0.72))
            rect(min(x1, tx + tw) - 1, ty, min(x1, tx + tw), min(y1, ty + th), shade(col, 0.8))


def grating(x0, y0, x1, y1, base):
    for y in range(y0, y1):
        for x in range(x0, x1):
            put(x, y, shade(base, 0.7) if (x % 3 == 0 or y % 3 == 0) else base)


def hazard(x0, y0, x1, y1):
    for y in range(y0, y1):
        for x in range(x0, x1):
            put(x, y, "#e0b020" if ((x + y) // 3) % 2 == 0 else "#22202a")


def box3d(x, y, w, d, h, top, front):
    rect(x, y, x + w, y + d, top)
    rect(x, y, x + w, y + 1, shade(top, 1.25))
    rect(x, y + d, x + w, y + d + h, front)
    rect(x, y + d, x + w, y + d + 1, shade(front, 1.25))
    rect(x, y + d + h - 1, x + w, y + d + h, shade(front, 0.7))
    frame(x - 1, y - 1, x + w + 1, y + d + h + 1)


def plaque(x0, y0, x1, y1, text, bg="#1c2232", fg="#bfefff", edge="#6a7690", size=10):
    rect(x0, y0, x1, y1, bg)
    rect(x0, y0, x1, y0 + 1, edge)
    frame(x0 - 1, y0 - 1, x1 + 1, y1 + 1)
    put(x0 + 1, y0 + 1, edge)
    put(x1 - 2, y0 + 1, edge)
    label(text, (x0 + x1) / 2, (y0 + y1) / 2, size, fg)


WALL_CAP, WALL_CAP_HI = "#2a2f3e", "#56607a"


def cap(x0, y0, x1, y1):
    rect(x0, y0, x1, y1, WALL_CAP)
    rect(x0, y0, x1, y0 + 1, WALL_CAP_HI)
    rect(x0, y0, x0 + 1, y1, shade(WALL_CAP_HI, 0.85))
    frame(x0 - 1, y0 - 1, x1 + 1, y1 + 1)


def face(x0, y0, x1, y1, col, seams=True):
    rect(x0, y0, x1, y1, col)
    rect(x0, y0, x1, y0 + 1, shade(col, 0.6))
    rect(x0, y0 + 1, x1, y0 + 2, shade(col, 1.2))
    if seams:
        for x in range(x0 + 10, x1 - 2, 12):
            rect(x, y0 + 2, x + 1, y1 - 3, shade(col, 0.78))
            rect(x + 1, y0 + 2, x + 2, y1 - 3, shade(col, 1.12))
        rect(x0, (y0 + y1) // 2, x1, (y0 + y1) // 2 + 1, shade(col, 0.85))
    rect(x0, y1 - 3, x1, y1 - 1, shade(col, 0.55))
    rect(x0, y1 - 1, x1, y1, shade(col, 0.4))
    mul(x0, y1, x1, y1 + 3, 0.7)


def vwall(x0, x1, y0, y1, end_face=True, col="#3c4458"):
    cap(x0, y0, x1, y1)
    if end_face:
        rect(x0, y1, x1, y1 + 8, col)
        rect(x0, y1, x1, y1 + 1, shade(col, 1.3))
        rect(x0, y1 + 6, x1, y1 + 8, shade(col, 0.55))
        frame(x0 - 1, y1 - 1, x1 + 1, y1 + 9)
        mul(x0 - 1, y1 + 9, x1 + 2, y1 + 11, 0.7)


L = {
    "wall_x": [(4, 10), (96, 102), (122, 128), (214, 220)],
    "rows": [(64, 146), (162, 246), (262, 342), (358, 450)],
    "doors": [(124, 144), (204, 226), (298, 320)],
}


def exterior():
    textured(0, 0, W, H, ["#221d2c", "#2a2436", "#322b40", "#3b334a"], 7, speck=["#4a4060", "#1a1622", "#5a4e72"], rate=0.04)
    r = random.Random(4)
    for _ in range(26):
        cx, cy = r.randrange(0, W), r.choice([r.randrange(0, 40), r.randrange(468, H)])
        rr = r.randrange(2, 6)
        ellipse(cx, cy, rr + 1, rr * 0.55 + 1, "#1a1624")
        ellipse(cx, cy + 0.5, rr, rr * 0.5, "#2e2838")
        ellipse(cx + 0.5, cy + 1, rr * 0.7, rr * 0.3, "#463d58")
    for _ in range(40):
        x, y = r.randrange(0, W), r.choice([r.randrange(0, 40), r.randrange(468, H)])
        put(x, y, "#5a4e72")
        put(x + 1, y, "#3a3248")


def rock(cx, by, rr=5, col="#4a4058"):
    shadow(cx + 2, by, rr + 1, 2.5, 0.55)
    ellipse(cx, by - rr * 0.6, rr + 1, rr * 0.75 + 1, OUT)
    ellipse(cx, by - rr * 0.6, rr, rr * 0.75, col)
    ellipse(cx - 1, by - rr * 0.8, rr * 0.7, rr * 0.45, shade(col, 1.3))
    put(cx - 2, by - rr, shade(col, 1.6))


def title():
    for lx in (14, 88):
        rect(lx, 24, lx + 3, 32, "#3a3446")
        frame(lx - 1, 24, lx + 4, 33)
    shadow(52, 33, 42, 3, 0.55)
    rect(8, 5, 98, 25, "#1a1e2c")
    rect(9, 6, 97, 7, "#4a5470")
    rect(9, 23, 97, 24, "#10121a")
    frame(7, 4, 99, 26)
    for x in range(11, 96, 6):
        put(x, 21, "#ffb347", EMIT)
        put(x + 3, 21, "#ff6ad8", EMIT)
    label("THE LAB", 53, 14, 15, "#ffc45a", "#5a2a06")
    light(53, 14, 40, "#ffb347", 0.55)


def pad():
    cx, cy = 162, 28
    shadow(cx + 2, cy + 2, 31, 12, 0.6)
    ellipse(cx, cy, 31, 12.5, OUT)
    ellipse(cx, cy, 30, 11.5, "#4a5064")
    ellipse(cx, cy - 0.5, 29, 10.5, "#5a6276")
    for a in range(0, 360, 4):
        x = cx + 25 * math.cos(math.radians(a))
        y = cy + 8.6 * math.sin(math.radians(a))
        put(x, y, "#e0b020" if (a // 12) % 2 == 0 else "#22202a")
    ellipse(cx, cy, 14, 4.6, "#3e4456")
    for a in range(0, 360, 45):
        x = cx + 29 * math.cos(math.radians(a))
        y = cy + 11 * math.sin(math.radians(a))
        put(x, y, "#9affff", EMIT)
        put(x + 1, y, "#9affff", EMIT)
        light(x, y, 7, "#5ad8ff", 0.45)


def floors():
    tiles(10, 48, 96, 146, "#28324a", seed=1)
    tiles(128, 48, 214, 146, "#382a3e", seed=2)
    tiles(10, 146, 96, 246, "#21383c", seed=3)
    for y in range(146, 246):
        for x in range(128, 214):
            put(x, y, "#4a2a4c" if (x // 2 + y // 2) % 7 else "#56325a")
    tiles(10, 246, 96, 342, "#1e2840", seed=5)
    for y in range(246, 342):
        for x in range(128, 214):
            put(x, y, "#3a3634" if ((x // 10) + (y // 8)) % 2 else "#34302f")
            if x % 10 == 0 or y % 8 == 0:
                put(x, y, "#2a2624")
            if x % 10 == 2 and y % 8 == 2:
                put(x, y, "#5a5450")
    for y in range(342, 450):
        for x in range(10, 66):
            put(x, y, "#3a2a2a" if (x // 4 + y // 4) % 2 else "#33262a")
    tiles(66, 342, 214, 450, "#2a3242", tw=10, th=8, seed=7)
    for y in range(358, 450):
        for x in range(128, 214):
            img[y, x] = np.array(img[y, x]) * 0.85 + np.array(hx("#3a2a5a")) * 0.15
    grating(102, 40, 122, 358, "#323a4c")
    for y in range(52, 352, 10):
        put(111, y, "#5ae0ff", EMIT)
        put(112, y, "#5ae0ff", EMIT)


def faces():
    face(10, 48, 96, 64, "#34405a")
    face(128, 48, 214, 64, "#4a3048")
    face(10, 150, 96, 162, "#2e4a4c")
    face(128, 150, 214, 162, "#4a2c4c")
    face(10, 250, 96, 262, "#26365a")
    face(128, 250, 214, 262, "#4a4038")
    face(10, 346, 66, 358, "#503434")
    face(72, 346, 102, 358, "#3a4252")
    face(122, 346, 214, 358, "#3c3256")
    for (x0, x1) in ((102, 104), (120, 122)):
        face(x0, 48, x1, 64, "#3a4252", seams=False)


def walls():
    cap(4, 42, 104, 48)
    cap(120, 42, 220, 48)
    hazard(100, 42, 104, 48)
    hazard(120, 42, 124, 48)
    for x0, x1 in ((10, 96), (128, 214)):
        cap(x0, 146, x1, 150)
        cap(x0, 246, x1, 250)
    cap(10, 342, 102, 346)
    cap(122, 342, 214, 346)
    cap(4, 450, 24, 454)
    cap(48, 450, 120, 454)
    cap(144, 450, 220, 454)
    for (x0, x1) in ((96, 102), (122, 128)):
        segs = [(48, 116), (144, 196), (226, 290), (320, 346)]
        for i, (y0, y1) in enumerate(segs):
            vwall(x0, x1, y0, y1, end_face=i < 3)
    vwall(4, 10, 42, 454, end_face=False)
    vwall(214, 220, 42, 454, end_face=False)
    vwall(66, 72, 342, 404)
    vwall(66, 72, 436, 452, end_face=False)
    for y0, y1 in L["doors"]:
        for x in (100, 124):
            put(x, y1 - 1, "#5ae0ff", EMIT)
            put(x, y1 - 2, "#5ae0ff", EMIT)
            light(x, y1, 8, "#5ae0ff", 0.4)


def south_face():
    col = "#3c4458"
    for x0, x1 in ((4, 24), (48, 120), (144, 220)):
        rect(x0, 454, x1, 466, col)
        rect(x0, 454, x1, 455, shade(col, 1.3))
        for x in range(x0 + 6, x1 - 2, 12):
            rect(x, 456, x + 1, 464, shade(col, 0.75))
        rect(x0, 464, x1, 466, shade(col, 0.55))
        frame(x0 - 1, 453, x1 + 1, 467)
        mul(x0 - 1, 467, x1 + 1, 470, 0.6)
    for x0, x1, c in ((24, 48, "#ff4a3a"), (120, 144, "#5ae0ff")):
        rect(x0, 450, x1, 466, "#1a1a24")
        grating(x0 + 1, 450, x1 - 1, 466, "#2a2a36")
        hazard(x0 - 2, 452, x0, 466)
        hazard(x1, 452, x1 + 2, 466)
        put(x0 - 4, 457, c, EMIT)
        put(x1 + 3, 457, c, EMIT)
        light(x0 - 4, 460, 14, c, 0.6)
        light(x1 + 3, 460, 14, c, 0.6)
    for x in (70, 96, 168, 194):
        rect(x, 457, x + 10, 462, "#ffd27a", EMIT)
        rect(x, 457, x + 10, 458, "#fff0c0", EMIT)
        frame(x - 1, 456, x + 11, 463)
        light(x + 5, 468, 16, "#ffc070", 0.5)


def console():
    for i, (x0, col) in enumerate(((14, "#5ae0ff"), (40, "#8aff6a"), (66, "#ffb347"))):
        rect(x0, 50, x0 + 22, 61, "#0a1420", EMIT)
        frame(x0 - 1, 49, x0 + 23, 62, "#5a6478")
        for k in range(20):
            yy = 58 - int(3 + 3 * math.sin(k * 0.7 + i * 2))
            put(x0 + 1 + k, yy, col, EMIT)
        rect(x0 + 1, 51, x0 + 8, 52, shade(col, 0.6), EMIT)
        light(x0 + 11, 60, 26, col, 0.55)
    rect(89, 50, 94, 56, "#3a1010")
    ellipse(91.5, 53, 2.4, 2.4, "#ff3a3a", EMIT)
    put(91, 52, "#ffd0d0", EMIT)
    frame(88, 49, 95, 57)
    light(91, 56, 22, "#ff3a3a", 0.6)
    shadow(52, 81, 38, 3, 0.6)
    box3d(14, 64, 76, 6, 9, "#44506a", "#2e3648")
    r = random.Random(9)
    for x in range(17, 88, 3):
        put(x, 66, r.choice(["#ff4a3a", "#ffd040", "#8aff6a", "#5ae0ff"]), EMIT)
        put(x + 1, 68, "#5a6888")
    for x in range(18, 88, 8):
        rect(x, 73, x + 4, 75, "#1a2030")
        put(x + 1, 74, "#5ae0ff", EMIT)
    plaque(36, 140, 68, 145, "CONSOLE", size=9)
    for fx in (24, 50, 76):
        for fy in (108, 134):
            ellipse(fx, fy, 11, 4.6, OUT)
            ellipse(fx, fy, 10, 3.8, "#3ab8e0", EMIT)
            ellipse(fx, fy - 0.3, 8, 2.6, "#1a3448")
            ellipse(fx, fy - 0.3, 4, 1.2, "#2a5a7a")
            light(fx, fy, 12, "#3ab8e0", 0.45)
    light(30, 70, 26, "#ffe6a0", 0.5)
    light(52, 100, 50, "#9ab8ff", 0.35)


def quarantine():
    plaque(150, 51, 192, 59, "QUARANTINE", "#2a0a20", "#ffb0e8", "#a04a80", 9)
    for x in (130, 208):
        rect(x, 51, x + 4, 59, "#ff4ad8", EMIT)
        light(x + 2, 58, 12, "#ff4ad8", 0.5)
    for x0, x1 in ((128, 155), (159, 183), (187, 214)):
        for y in range(64, 94):
            for x in range(x0, x1):
                img[y, x] *= 0.8
        for x in range(x0 + 1, x1 - 1):
            put(x, 94, "#ff6ae0" if x % 2 else "#ff9af0", EMIT)
            put(x, 95, "#ff4ad8" if x % 3 else "#c03aa8", EMIT)
            if x % 3 == 0:
                put(x, 93, "#c03aa8", EMIT)
        rect(x0, 90, x0 + 2, 97, "#6a6478")
        rect(x1 - 2, 90, x1, 97, "#6a6478")
        put(x0 + 1, 91, "#ff4ad8", EMIT)
        light((x0 + x1) / 2, 86, 24, "#ff4ad8", 0.6)
    for x0 in (155, 183):
        vwall(x0, x0 + 4, 48, 84, col="#4a3048")
    cx0, cy0, cx1, cy1 = 168, 108, 212, 146
    for y in range(cy0 + 4, cy1 - 2):
        for x in range(cx0, cx1 - 2):
            put(x, y, "#2e2834" if (x + y) % 2 else "#2a2430")
    shadow(190, cy1, 22, 3, 0.6)
    bar_c, bar_hi = "#8a94a6", "#c8d0dc"
    for x in range(cx0, cx1, 3):
        rect(x, cy0, x + 1, cy0 + 7, bar_c)
        put(x, cy0, bar_hi)
        rect(x, cy1 - 7, x + 1, cy1, bar_c)
        put(x, cy1 - 7, bar_hi)
    for y in range(cy0, cy1, 3):
        rect(cx1 - 4, y, cx1 - 2, y + 1, bar_c)
    rect(cx0, cy0, cx1, cy0 + 1, bar_hi)
    rect(cx0, cy0 + 6, cx1, cy0 + 7, "#5a6478")
    rect(cx0, cy1 - 7, cx1, cy1 - 6, bar_hi)
    rect(cx0, cy1 - 1, cx1, cy1, "#5a6478")
    rect(cx1 - 4, cy0, cx1 - 2, cy1, bar_c)
    for x, y in ((cx0, cy0), (cx0, cy1 - 7), (cx1 - 4, cy0), (cx1 - 4, cy1 - 7)):
        rect(x - 1, y - 1, x + 2, y + 8, "#5a6478")
        frame(x - 2, y - 2, x + 3, y + 9)
    rect(cx1 - 18, cy0 - 4, cx1 - 8, cy0, "#e0b020")
    frame(cx1 - 19, cy0 - 5, cx1 - 7, cy0 + 1)
    hazard(128, 142, 160, 145)
    light(144, 112, 24, "#ff9af0", 0.5)


def cloning():
    plaque(18, 152, 62, 159, "CLONING BAY", "#0a2024", "#a8f8ff", "#4a9aa0", 9)
    for i in range(6):
        put(70 + i * 4, 155, "#5ae0ff" if i % 2 else "#2a6a7a", EMIT)
    for cx in (24, 52, 80):
        rect(cx - 9, 151, cx + 10, 158, "#3a4458")
        rect(cx - 9, 151, cx + 10, 152, "#6a7690")
        rect(cx - 2, 156, cx + 3, 158, "#5ae0ff", EMIT)
        frame(cx - 10, 150, cx + 11, 159)
        for y in range(159, 184):
            for x in range(cx - 8, cx + 9):
                edge = x in (cx - 8, cx + 8)
                put(x, y, "#9af0ff" if edge else ("#1e5a66" if (x + y) % 3 else "#2a7480"), EMIT if not edge else 0)
        r = random.Random(cx)
        for _ in range(10):
            put(cx + r.randint(-6, 6), r.randint(160, 182), "#cfffff", EMIT)
        rect(cx - 6, 160, cx - 5, 182, "#c8ffff", EMIT)
        light(cx, 176, 22, "#3ae0ff", 0.65)
        ellipse(cx, 185, 11, 4.4, OUT)
        ellipse(cx, 185, 10, 3.6, "#5a6478")
        ellipse(cx, 184.6, 8, 2.4, "#7af0ff", EMIT)
    for x0 in (35, 63):
        box3d(x0, 160, 6, 4, 24, "#4a5468", "#343c50")
        put(x0 + 2, 172, "#8aff6a", EMIT)
        put(x0 + 3, 176, "#ffb347", EMIT)
    cx, by = 23, 244
    shadow(cx + 2, by, 14, 3, 0.6)
    rect(cx - 12, by - 28, cx + 13, by - 3, OUT)
    rect(cx - 11, by - 27, cx + 12, by - 4, "#2a6a3a", EMIT)
    for y in range(by - 25, by - 4):
        for x in range(cx - 10, cx + 11):
            put(x, y, "#3a9a4a" if (x * 3 + y) % 5 else "#5ac85a", EMIT)
    ellipse(cx, by - 14, 3, 3.4, "#1e4a26", EMIT)
    rect(cx - 3, by - 11, cx + 4, by - 6, "#1e4a26", EMIT)
    rect(cx - 12, by - 30, cx + 13, by - 26, "#5a6478")
    rect(cx - 12, by - 30, cx + 13, by - 29, "#8a94a6")
    rect(cx - 12, by - 5, cx + 13, by - 1, "#4a5468")
    frame(cx - 13, by - 31, cx + 14, by)
    light(cx, by - 14, 30, "#5aff7a", 0.6)
    label("VAT", cx, by - 3, 7, "#d8ffd8")
    light(86, 172, 26, "#a8f8ff", 0.5)


def lounge():
    rect(136, 151, 156, 160, "#1a1020")
    frame(135, 150, 157, 161, "#a08a5a")
    for k, c in enumerate(("#ff6ad8", "#ffb347", "#5ae0ff")):
        rect(138 + k * 6, 152, 142 + k * 6, 159, c)
    label("LOUNGE", 186, 155, 10, "#ffb0f0")
    rect(166, 151, 206, 159, "#200a1c")
    frame(165, 150, 207, 160, "#ff6ad8")
    light(186, 158, 26, "#ff6ad8", 0.55)
    shadow(171, 180, 38, 3, 0.6)
    rect(136, 158, 206, 168, "#7a3a8a")
    rect(136, 158, 206, 160, "#9a5aaa")
    for x in (159, 183):
        rect(x, 160, x + 1, 168, "#5a2468")
    rect(136, 168, 206, 177, "#8a4a9a")
    rect(136, 168, 206, 169, "#b07ac0")
    rect(136, 176, 206, 179, "#4a2058")
    frame(135, 157, 207, 180)
    for x0 in (131, 202):
        rect(x0, 162, x0 + 6, 180, "#6a2e7a")
        rect(x0, 162, x0 + 6, 164, "#9a5aaa")
        frame(x0 - 1, 161, x0 + 7, 181)
    shadow(208, 207, 5, 2, 0.6)
    rect(205, 187, 211, 191, "#2a2a30")
    rect(204, 191, 212, 202, "#ff6a3a", EMIT)
    ellipse(207, 195, 1.6, 2, "#ffd040", EMIT)
    ellipse(209, 199, 1.2, 1.4, "#ffd040", EMIT)
    rect(204, 202, 212, 206, "#2a2a30")
    frame(203, 186, 213, 207)
    light(208, 196, 34, "#ff8a3a", 0.7)
    ellipse(168, 206, 24, 9, "#6a3a6a")
    ellipse(168, 206, 21, 7.5, "#7a4a7a")
    ellipse(168, 206, 12, 4, "#8a5a8a")
    shadow(158, 247, 27, 2, 0.6)
    box3d(132, 230, 50, 6, 9, "#5a4e6a", "#3a2e4a")
    for k, x in enumerate(range(135, 180, 4)):
        c = ("#8aff6a", "#ff6ad8", "#5ae0ff", "#ffb347", "#c08aff")[k % 5]
        rect(x, 227, x + 2, 233, c, EMIT)
        put(x, 226, "#e8e8f0")
    light(157, 234, 30, "#c08aff", 0.45)


def gallery():
    plaque(14, 252, 70, 259, "SPECIMEN GALLERY", "#0a1430", "#a8d8ff", "#4a6aa0", 8)
    x0, y0, x1, y1 = 11, 262, 72, 342
    for y in range(y0, y1):
        for x in range(x0, x1):
            t = (y - y0) / (y1 - y0)
            v = N2[y, x] * 0.5 + (BAYER[y % 4, x % 4] - 0.5) * 0.2
            c = mixc("#1c5aa0", "#0e2e66", t)
            c = shade(c, 0.85 + v * 0.4)
            put(x, y, c, EMIT)
    r = random.Random(12)
    for _ in range(40):
        x, y = r.randrange(x0 + 2, x1 - 2), r.randrange(y0 + 2, y1 - 2)
        put(x, y, "#5ab0ff", EMIT)
        put(x + 1, y, "#3a8ae0", EMIT)
    for _ in range(14):
        x, y = r.randrange(x0 + 2, x1 - 2), r.randrange(y0 + 4, y1 - 2)
        put(x, y, "#c8f0ff", EMIT)
        put(x, y - 2, "#8ad0ff", EMIT)
    for x in range(x0 + 3, x1 - 2, 9):
        for k in range(r.randint(4, 8)):
            put(x + (k % 2), y1 - 2 - k, "#3aa04a", EMIT)
            put(x + 1 - (k % 2), y1 - 3 - k, "#2a7a3a", EMIT)
    rect(x0, y1 - 2, x1, y1, "#8a7a5a")
    light(40, 300, 50, "#3a8aff", 0.6)
    for (ya, yb) in ((262, 292), (314, 342)):
        rect(72, ya, 76, yb, "#9ad8f0")
        rect(73, ya, 74, yb, "#e0ffff")
        frame(71, ya - 1, 77, yb + 1)
    rect(72, 292, 76, 294, "#5a6478")
    rect(72, 312, 76, 314, "#5a6478")
    light(84, 272, 22, "#a8d8ff", 0.5)


def workshop():
    plaque(140, 252, 176, 259, "WORKSHOP", "#201810", "#ffe0b0", "#8a6a40", 9)
    for k, (x, c) in enumerate(((182, "#c8ccd8"), (188, "#ff4a3a"), (194, "#ffd040"), (200, "#c8ccd8"), (206, "#5ae0ff"))):
        rect(x, 252, x + 2, 259, c)
        put(x, 252, "#ffffff")
    shadow(162, 282, 30, 3, 0.6)
    box3d(134, 262, 54, 8, 9, "#8a7050", "#5a4630")
    for x, c in ((138, "#c0c0c8"), (146, "#ff4a3a"), (156, "#5ae0ff"), (168, "#ffb347"), (178, "#c0c0c8")):
        rect(x, 264, x + 4, 268, c)
        frame(x - 1, 263, x + 5, 269)
    put(158, 263, "#fff4c0", EMIT)
    light(158, 266, 16, "#ffd27a", 0.5)
    shadow(206, 334, 9, 2, 0.6)
    rect(198, 262, 213, 332, "#5a4630")
    rect(198, 262, 213, 263, "#8a7050")
    r = random.Random(31)
    for y in range(266, 330, 11):
        rect(199, y + 8, 212, y + 10, "#3a2c1e")
        x = 200
        while x < 210:
            w = r.randint(2, 4)
            rect(x, y + 3, x + w, y + 8, r.choice(["#8a94a6", "#c06a3a", "#5ae0ff", "#8aff6a", "#c8a86a"]))
            x += w + 1
    frame(197, 261, 214, 333)
    cx, cy = 180, 318
    shadow(cx + 2, cy + 8, 13, 3, 0.55)
    ellipse(cx, cy + 4, 12, 6, OUT)
    ellipse(cx, cy + 4, 11, 5, "#4a5064")
    rect(cx - 7, cy - 10, cx + 8, cy + 4, OUT)
    rect(cx - 6, cy - 9, cx + 7, cy + 4, "#ffb347", EMIT)
    rect(cx - 3, cy - 9, cx + 1, cy + 4, "#fff0b0", EMIT)
    for y in (cy - 6, cy - 1):
        rect(cx - 7, y, cx + 8, y + 1, "#5a6478")
    ellipse(cx, cy - 10, 7.5, 2.6, "#6a7088")
    light(cx, cy - 2, 40, "#ffb347", 0.8)
    label("REACTOR", cx, cy + 14, 7, "#ffe0b0")
    light(186, 300, 26, "#ffd27a", 0.5)


def airlock():
    plaque(14, 348, 44, 355, "AIRLOCK", "#2a0a0a", "#ffb0a0", "#a04a40", 9)
    for x in (50, 58):
        rect(x, 349, x + 4, 354, "#ff3a3a", EMIT)
        light(x + 2, 354, 12, "#ff3a3a", 0.5)
    shadow(38, 382, 26, 3, 0.6)
    box3d(14, 360, 48, 6, 14, "#5a4a44", "#3e302c")
    rect(26, 367, 50, 378, "#14101a")
    for x in range(27, 50, 3):
        rect(x, 368, x + 1, 377, "#2a2430")
    hazard(26, 366, 50, 367)
    rect(18, 370, 22, 374, "#ffd040", EMIT)
    label("TRASH", 38, 363, 7, "#ffd0a0")
    hazard(12, 440, 64, 444)
    for y in range(392, 436, 12):
        put(14, y, "#ff3a3a", EMIT)
        light(14, y, 10, "#ff3a3a", 0.35)
    light(38, 420, 34, "#ff7a5a", 0.35)


def staging():
    plaque(76, 348, 100, 355, "STAGING", "#0a1424", "#a8e8ff", "#4a7aa0", 8)
    for fx in (88, 112):
        for fy in (384, 410, 436):
            ellipse(fx, fy, 11, 4.6, OUT)
            ellipse(fx, fy, 10, 3.8, "#5ad8ff", EMIT)
            ellipse(fx, fy - 0.3, 8, 2.6, "#183048")
            for a in range(0, 360, 60):
                put(fx + 6 * math.cos(math.radians(a)), fy - 0.3 + 1.8 * math.sin(math.radians(a)), "#3a90c0", EMIT)
            light(fx, fy, 14, "#5ad8ff", 0.5)
    rect(74, 446, 128, 448, "#5ae0ff", EMIT)


def gate_room():
    plaque(126, 349, 152, 356, "GATE", "#1a0a30", "#e0c8ff", "#7a5ab0", 9)
    shadow(180, 403, 28, 3, 0.55)
    g = A.gate(False)
    for y in range(g.shape[0]):
        for x in range(g.shape[1]):
            if g[y, x, 3]:
                put(154 + x, 352 + y, tuple(int(v) for v in g[y, x, :3]))
    for x in (208,):
        rect(x, 362, x + 4, 398, "#3a3446")
        for y in range(366, 396, 6):
            rect(x + 1, y, x + 3, y + 3, "#b48aff", EMIT)
        frame(x - 1, 361, x + 5, 399)
        light(x + 2, 380, 20, "#b48aff", 0.6)
    light(180, 382, 44, "#8a5aff", 0.55)


def void():
    edge = []
    for y in range(466, H):
        e = 44 + int(8 * math.sin((y - 466) / 9.0) + 4 * math.sin((y - 466) / 3.3))
        edge.append(e)
    r = random.Random(77)
    for i, y in enumerate(range(466, H)):
        e = edge[i] - max(0, 8 - i) * 3
        for x in range(0, max(0, e)):
            put(x, y, "#06040c")
        if e > 0:
            put(e, y, "#5a4e72")
            put(e + 1, y, "#3a3248")
            put(e - 1, y, "#14101e")
    for _ in range(60):
        y = r.randrange(470, H)
        e = edge[y - 466] - 3
        if e > 2:
            x = r.randrange(0, e)
            put(x, y, r.choice(["#ffffff", "#a8c8ff", "#ffe8b0", "#6a6a8a", "#c8a8ff"]), EMIT)
    for x, y in ((12, 488), (30, 512)):
        put(x, y, "#ffffff", EMIT)
        for d in (1, 2):
            put(x + d, y, "#8aa8ff", EMIT)
            put(x - d, y, "#8aa8ff", EMIT)
            put(x, y + d, "#8aa8ff", EMIT)
            put(x, y - d, "#8aa8ff", EMIT)
    light(18, 500, 40, "#5a3aa8", 0.5)
    label("THE VOID", 22, 520, 8, "#a898d0")


def rift():
    cx = 182
    pts = [(cx, 474), (cx - 3, 481), (cx + 2, 487), (cx - 4, 494), (cx + 1, 500), (cx - 2, 507), (cx + 3, 513), (cx, 520)]
    for y in range(470, 524):
        for x in range(cx - 16, cx + 16):
            d = ((x - cx) / 14) ** 2 + ((y - 497) / 26) ** 2
            if d < 1:
                img[y, x] = np.array(img[y, x]) * 0.6 + np.array(hx("#6a2ab0")) * 0.4 * (1 - d)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for k in range(n + 1):
            x, y = round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n)
            put(x - 2, y, "#7a3ad8", EMIT)
            put(x - 1, y, "#c08aff", EMIT)
            put(x, y, "#fff4ff", EMIT)
            put(x + 1, y, "#ffb347", EMIT)
            put(x + 2, y, "#ff7a2a", EMIT)
    r = random.Random(5)
    for _ in range(26):
        a, d = r.random() * 6.28, r.uniform(5, 13)
        put(cx + d * math.cos(a), 497 + d * 2 * math.sin(a), r.choice(["#ffd0ff", "#ffb347", "#c08aff"]), EMIT)
    light(cx, 497, 46, "#a05aff", 0.9)
    light(cx, 497, 18, "#ff9a4a", 0.5)
    label("RIFT", cx + 18, 474, 9, "#f0d8ff", "#2a0a40")


def shelter():
    x, y = 198, 472
    shadow(211, 498, 15, 3, 0.6)
    rect(x, y, x + 26, y + 6, "#6a5a44")
    rect(x, y, x + 26, y + 1, "#9a8a6a")
    rect(x, y + 6, x + 26, y + 24, "#5a4a38")
    rect(x, y + 6, x + 26, y + 7, "#8a7a5a")
    rect(x + 6, y + 12, x + 14, y + 24, "#1a1610")
    rect(x + 17, y + 10, x + 23, y + 15, "#ffd27a", EMIT)
    frame(x - 1, y - 1, x + 27, y + 25)
    light(x + 20, y + 16, 16, "#ffc070", 0.6)


def sensor(x, by):
    shadow(x + 2, by, 4, 1.5, 0.55)
    rect(x, by - 12, x + 2, by, "#5a6478")
    rect(x, by - 12, x + 1, by, "#8a94a6")
    rect(x - 2, by - 16, x + 4, by - 12, "#3a4050")
    put(x, by - 15, "#5ae0ff", EMIT)
    put(x + 1, by - 15, "#5ae0ff", EMIT)
    frame(x - 3, by - 17, x + 5, by - 11)
    light(x + 1, by - 14, 12, "#5ae0ff", 0.6)


def top_props():
    rock(12, 40, 5)
    rock(116, 18, 4)
    rock(214, 12, 5)
    rock(196, 40, 3)
    box3d(206, 22, 12, 5, 7, "#8a7a5a", "#5a4a38")
    for x, y in ((30, 36), (70, 38)):
        sensor(x, y)


def bottom_props():
    rock(70, 522, 5)
    rock(140, 524, 4)
    rock(214, 520, 4)
    sensor(96, 480)
    sensor(150, 478)


def scene():
    exterior()
    title()
    pad()
    top_props()
    floors()
    faces()
    console()
    quarantine()
    cloning()
    lounge()
    gallery()
    workshop()
    airlock()
    staging()
    gate_room()
    walls()
    south_face()
    void()
    rift()
    shelter()
    bottom_props()


def apply_lighting():
    ys, xs = np.mgrid[0:H, 0:W]
    lm = np.zeros((H, W, 3))
    for (lx, ly, r, col, s) in LIGHTS:
        d = np.sqrt(((xs - lx) / r) ** 2 + ((ys - ly) / (r * 0.8)) ** 2)
        f = np.clip(1 - d, 0, 1) ** 1.4 * s
        lm += f[..., None] * np.array(col)[None, None, :]
    inside = (xs >= 4) & (xs < 220) & (ys >= 42) & (ys < 466)
    amb = np.where(inside[..., None], np.array([0.68, 0.70, 0.88]), np.array([0.52, 0.50, 0.78]))
    total = amb + lm * 0.8
    q = 0.07
    dith = (BAYER[ys % 4, xs % 4] - 0.5)[..., None] * q
    total = np.minimum(np.floor((total + dith) / q + 0.5) * q, 1.15)
    out = img.copy()
    w = kind == 0
    out[w] = img[w] * total[w]
    e = kind == EMIT
    out[e] = img[e] * np.minimum(1.0, 0.85 + lm[e] * 0.2)
    return np.clip(out, 0, 255)


FONT = "/System/Library/Fonts/Avenir Next Condensed.ttc"


def font(size):
    try:
        return ImageFont.truetype(FONT, size, index=2)
    except Exception:
        return ImageFont.truetype("/System/Library/Fonts/SFNSMono.ttf", size)


def draw_labels(big):
    d = ImageDraw.Draw(big)
    for (text, cx, cy, size, color, stroke) in LABELS:
        f = font(int(size * 1.5))
        bb = d.textbbox((0, 0), text, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        x = cx * SCALE - tw / 2 - bb[0]
        y = cy * SCALE - th / 2 - bb[1]
        if stroke:
            d.text((round(x), round(y)), text, font=f, fill=hx(color), stroke_width=2, stroke_fill=hx(stroke))
        else:
            d.text((round(x) + 1, round(y) + 1), text, font=f, fill=(10, 8, 16))
            d.text((round(x), round(y)), text, font=f, fill=hx(color))


def write_sprites(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sprites = {}
    for i, sp in enumerate(A.ALIENS):
        sprites[f"rc_{i}"] = A.item_sprite(sp, A.RED)
        sprites[f"cmt_{i}"] = A.item_sprite(sp, A.BLUE)
    for i, sp in enumerate(A.TASKS):
        sprites[f"task_{i}"] = A.item_sprite(sp, A.AMBER)
    for i, sp in enumerate(A.WALKERS):
        sprites[f"walker_{i}"] = A.item_sprite(sp, None)
    sprites["bartender"] = A.staff_sprite(A.SCIENTIST)
    sprites["chef"] = A.staff_sprite(A.CLONE)
    sprites["promoter"] = A.staff_sprite(A.SCOUT)
    sprites["driver"] = A.staff_sprite(A.PILOT)
    sprites["taxi"] = A.saucer()
    sprites["bus"] = A.gate(True)
    sprites["crate"] = A.crate()
    sprites["capture"] = A.prop_capture()
    sprites["scanner"] = A.prop_scanner()
    sprites["calibrator"] = A.prop_calibrator()
    sprites["polish"] = A.prop_polish()
    sprites["bell"] = A.bell()
    sprites["drink"] = A.vial()
    for name, rgba in sprites.items():
        with open(os.path.join(out_dir, f"{name}.svg"), "w") as f:
            f.write(A.svg_text(rgba))


def main(out_dir):
    scene()
    lit = apply_lighting()
    big = Image.fromarray(lit.astype(np.uint8)).resize((W * SCALE, H * SCALE), Image.NEAREST)
    draw_labels(big)
    big.save(os.path.join(out_dir, "world-v2.png"))
    write_sprites(os.path.join(out_dir, "sprites"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else HERE)
