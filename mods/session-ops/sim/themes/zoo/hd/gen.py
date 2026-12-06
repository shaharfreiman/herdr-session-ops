import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import creatures as S

W, H = 224, 528
SCALE = 2
rng = random.Random(11)

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
OUT = "#1c1420"


def hx(h):
    if not isinstance(h, str):
        return tuple(int(v) for v in h)
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(c, f):
    c = hx(c)
    return tuple(max(0, min(255, int(v * f))) for v in c)


def mixc(a, b, t):
    a, b = hx(a), hx(b)
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


img = np.zeros((H, W, 3), float)
kind = np.zeros((H, W), np.uint8)
CHAR, EMIT = 1, 2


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


def outline_rect(x0, y0, x1, y1, c=OUT):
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


def noise_fill(x0, y0, x1, y1, cols, weights, seed=0):
    r = random.Random(seed)
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            put(x, y, r.choices(cols, weights)[0])


def value_noise(seed, scale):
    r = np.random.RandomState(seed)
    gw, gh = W // scale + 2, H // scale + 2
    g = r.rand(gh, gw)
    ys, xs = np.mgrid[0:H, 0:W] / scale
    x0, y0 = xs.astype(int), ys.astype(int)
    fx, fy = xs - x0, ys - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = g[y0, x0] * (1 - fx) + g[y0, x0 + 1] * fx
    b = g[y0 + 1, x0] * (1 - fx) + g[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


N1 = value_noise(3, 9)
N2 = value_noise(5, 4)


def textured(x0, y0, x1, y1, shades, seed=1, speck=None, speck_rate=0.0):
    r = random.Random(seed)
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            v = N1[y, x] * 0.7 + N2[y, x] * 0.3 + (BAYER[y % 4, x % 4] - 0.5) * 0.18
            i = min(len(shades) - 1, max(0, int(v * len(shades))))
            put(x, y, shades[i])
            if speck and r.random() < speck_rate:
                put(x, y, r.choice(speck))


GRASS = ["#2f6a34", "#3a7a3a", "#468a40", "#519846"]
LUSH = ["#3a7e3c", "#468e42", "#529c48", "#5eaa50"]
DIRT = ["#8a6640", "#9a7448", "#a8804e", "#b48c58"]
PENDIRT = ["#94703f", "#a27c48", "#ae8852", "#ba945c"]
CORRAL = ["#9c7a4a", "#a88654", "#b4925e", "#c09e68"]


def tufts(x0, y0, x1, y1, n, light, dark, seed=2):
    r = random.Random(seed)
    for _ in range(n):
        x, y = r.randrange(x0, x1), r.randrange(y0, y1)
        put(x, y, light)
        put(x - 1, y - 1, light)
        put(x + 1, y - 1, light)
        put(x, y + 1, dark)


def flowers(x0, y0, x1, y1, n, cols, seed=3):
    r = random.Random(seed)
    for _ in range(n):
        x, y = r.randrange(x0, x1), r.randrange(y0, y1)
        c = r.choice(cols)
        put(x, y, c)
        put(x - 1, y, shade(c, 0.8))
        put(x + 1, y, shade(c, 0.8))
        put(x, y - 1, shade(c, 0.9))
        put(x, y + 1, "#2a5a2a")


def path(x0, y0, x1, y1, seed=4):
    textured(x0, y0, x1, y1, DIRT, seed, speck=["#c8a878", "#6e5030", "#d4b688"], speck_rate=0.04)
    r = random.Random(seed)
    for x in range(x0, x1):
        if r.random() < 0.5:
            put(x, y0, GRASS[2])
        if r.random() < 0.3:
            put(x, y0 + 1, GRASS[1])
        put(x, y1 - 1, shade(DIRT[0], 0.8))
        if r.random() < 0.5:
            put(x, y1 - 1, GRASS[1])
    for y in range(y0, y1):
        if r.random() < 0.5:
            put(x0, y, GRASS[2])
        if r.random() < 0.5:
            put(x1 - 1, y, GRASS[1])


WOOD = {"post": "#7a4a28", "postl": "#a8703e", "rail": "#b98048", "raild": "#6a4024", "cap": "#d29a5a"}


def post(x, y, h=8):
    rect(x, y - h, x + 2, y, WOOD["post"])
    rect(x, y - h, x + 1, y, WOOD["postl"])
    put(x, y - h, WOOD["cap"])
    put(x + 1, y - h, WOOD["cap"])
    put(x - 1, y - h, OUT)
    rect(x - 1, y - h + 1, x, y, OUT)
    rect(x + 2, y - h, x + 3, y, OUT)
    rect(x - 1, y - h - 1, x + 3, y - h, OUT)
    put(x + 2, y, shade(img[min(H - 1, y), min(W - 1, x + 2)], 0.6) if 0 <= y < H and x + 2 < W else OUT)


def hfence(x0, x1, y, gaps=(), step=8):
    def open_(x):
        return any(a <= x < b for a, b in gaps)
    for x in range(x0, x1):
        if open_(x):
            continue
        for ry in (y - 6, y - 3):
            put(x, ry - 1, OUT)
            put(x, ry, WOOD["rail"])
            put(x, ry + 1, WOOD["raild"])
        put(x, y + 1, shade(img[min(H - 1, y + 1), x], 0.65) if y + 1 < H else OUT)
    xs = list(range(x0, x1 - 1, step)) + [x1 - 2]
    for a, b in gaps:
        xs += [a - 2, b]
    for x in sorted(set(xs)):
        if not open_(x) and not open_(x + 1):
            post(x, y)


def vfence(x, y0, y1, gaps=(), step=8):
    def open_(y):
        return any(a <= y < b for a, b in gaps)
    for y in range(y0 - 6, y1 - 3):
        if open_(y + 6):
            continue
        put(x - 1, y, OUT)
        put(x, y, WOOD["rail"])
        put(x + 1, y, WOOD["raild"])
        put(x + 2, y, OUT)
        put(x + 3, y + 2, shade(img[min(H - 1, y + 2), min(W - 1, x + 3)], 0.7))
    ys = list(range(y0, y1, step)) + [y1]
    for a, b in gaps:
        ys += [a - 1, b + 6]
    for y in sorted(set(ys)):
        if not open_(y) and y <= y1:
            post(x, y)


def gatepost(x, y, lamp=False):
    rect(x - 1, y - 12, x + 3, y, "#6a3e22")
    rect(x - 1, y - 12, x, y, "#9a6436")
    outline_rect(x - 2, y - 13, x + 4, y + 1)
    rect(x - 2, y - 14, x + 4, y - 12, "#d29a5a")
    outline_rect(x - 3, y - 15, x + 5, y - 11)
    rect(x - 2, y - 14, x + 4, y - 12, "#d29a5a")
    if lamp:
        rect(x - 1, y - 19, x + 3, y - 15, "#ffd27a", EMIT)
        outline_rect(x - 2, y - 20, x + 4, y - 14)
        rect(x - 1, y - 19, x + 3, y - 15, "#ffe6a0", EMIT)


def box3d(x, y, w, d, h, top, front, side=None, line=OUT):
    rect(x, y, x + w, y + d, top)
    rect(x, y + d, x + w, y + d + h, front)
    rect(x, y + d, x + w, y + d + 1, shade(front, 1.15))
    outline_rect(x - 1, y - 1, x + w + 1, y + d + h + 1, line)


def bale(x, y, w=18, d=6, h=6):
    shadow(x + w / 2 + 2, y + d + h, w / 2 + 2, 3, 0.6)
    box3d(x, y, w, d, h, "#f4d470", "#d4a640")
    for i in range(x + 1, x + w - 1, 2):
        put(i, y + 1 + (i % 3), "#f6dc84")
        put(i + 1, y + d + 2 + (i % 2), "#a87e2c")
    for bx in (x + w // 3, x + 2 * w // 3):
        rect(bx, y, bx + 1, y + d + h, "#8a5a2a")


def tree(cx, by, r=9, seed=0, palette=None):
    pal = palette or ["#1f4a2a", "#2a6032", "#37763a", "#4c9046", "#69ac58"]
    rr = random.Random(seed)
    shadow(cx + 3, by, r + 2, 4, 0.55)
    rect(cx - 2, by - 8, cx + 2, by, "#6a4226")
    rect(cx - 2, by - 8, cx - 1, by, "#8a5a32")
    outline_rect(cx - 3, by - 9, cx + 3, by + 1)
    cy = by - 8 - r * 0.7
    blobs = [(0, 0, r)] + [(rr.uniform(-r * 0.6, r * 0.6), rr.uniform(-r * 0.5, r * 0.3), r * rr.uniform(0.5, 0.7)) for _ in range(4)]
    for dx, dy, br in blobs:
        ellipse(cx + dx, cy + dy, br + 1, br * 0.9 + 1, OUT)
    for dx, dy, br in blobs:
        ellipse(cx + dx, cy + dy, br, br * 0.9, pal[1])
    for dx, dy, br in blobs:
        ellipse(cx + dx - br * 0.15, cy + dy - br * 0.2, br * 0.75, br * 0.65, pal[2])
    for dx, dy, br in blobs:
        ellipse(cx + dx - br * 0.3, cy + dy - br * 0.4, br * 0.4, br * 0.32, pal[3])
    for _ in range(r):
        a = rr.uniform(0, math.tau)
        d = rr.uniform(0, r * 0.7)
        put(cx + math.cos(a) * d - 2, cy + math.sin(a) * d - 2, pal[4])
    for _ in range(r):
        a = rr.uniform(0, math.tau)
        put(cx + math.cos(a) * r * 0.7, cy + math.sin(a) * r * 0.6 + 2, pal[0])


def bush(cx, by, r=4, seed=0, berries=None):
    shadow(cx + 2, by, r + 1, 2, 0.6)
    ellipse(cx, by - r, r + 1, r + 0.5, OUT)
    ellipse(cx, by - r, r, r - 0.5, "#2c6a34")
    ellipse(cx - 1, by - r - 1, r - 1.2, r - 1.8, "#3e8240")
    put(cx - 2, by - r - 2, "#64a856")
    if berries:
        rr = random.Random(seed)
        for _ in range(3):
            put(cx + rr.randint(-r + 1, r - 1), by - r + rr.randint(-2, 2), berries)


def rock(cx, by, r=5):
    shadow(cx + 2, by, r + 1, 2.5, 0.6)
    ellipse(cx, by - r * 0.6, r + 1, r * 0.75 + 1, OUT)
    ellipse(cx, by - r * 0.6, r, r * 0.75, "#8a7e6e")
    ellipse(cx - 1, by - r * 0.8, r * 0.7, r * 0.45, "#a89a86")
    ellipse(cx - 2, by - r, r * 0.3, r * 0.2, "#cfc2aa")
    put(cx + r * 0.4, by - r * 0.3, "#6a6052")
    put(cx + r * 0.5, by - r * 0.4, "#6a6052")


def lamppost(x, by, h=18):
    shadow(x + 2, by, 3, 1.5, 0.6)
    rect(x, by - h, x + 2, by, "#3a3446")
    rect(x, by - h, x + 1, by, "#5a5468")
    rect(x - 1, by - 2, x + 3, by, "#3a3446")
    rect(x - 2, by - h - 5, x + 4, by - h, "#ffe6a0", EMIT)
    outline_rect(x - 3, by - h - 6, x + 5, by - h + 1)
    rect(x - 2, by - h - 5, x + 4, by - h, "#ffe9a8", EMIT)
    rect(x - 1, by - h - 4, x + 3, by - h - 1, "#fff8dc", EMIT)
    rect(x - 3, by - h - 8, x + 5, by - h - 6, "#3a3446")
    rect(x - 2, by - h - 9, x + 4, by - h - 8, "#3a3446")


def signboard(x0, y0, x1, y1, legs=True, color="#8a5a32"):
    if legs:
        for lx in (x0 + 3, x1 - 5):
            rect(lx, y1, lx + 2, y1 + 5, "#5a3a20")
            outline_rect(lx - 1, y1, lx + 3, y1 + 6)
    rect(x0, y0, x1, y1, color)
    rect(x0 + 1, y0 + 1, x1 - 1, y0 + 2, shade(color, 1.3))
    rect(x0 + 1, y1 - 2, x1 - 1, y1 - 1, shade(color, 0.75))
    outline_rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1)


LABELS = []
TAGS = []
BUBBLES = []
LIGHTS = []


def light(x, y, r, color=(1.0, 0.78, 0.45), s=1.0):
    LIGHTS.append((x, y, r, color, s))


def label(text, cx, cy, size=9, color="#fff1c8", font="title"):
    LABELS.append((text, cx, cy, size, color, font))



def render_sprite(sp, collar=None):
    g = sp["grid"]
    h, w = len(g), len(g[0])
    pal = dict(sp["pal"])
    if collar:
        pal["C"] = collar
    pal.setdefault("C", "#d83a3a")
    a = np.zeros((h + 2, w + 2), bool)
    c = np.zeros((h + 2, w + 2, 3))
    for y in range(h):
        for x in range(w):
            ch = g[y][x]
            if ch != ".":
                a[y + 1, x + 1] = True
                c[y + 1, x + 1] = hx(pal[ch])
    out_a = a.copy()
    ol = hx(sp["outline"])
    for y in range(h + 2):
        for x in range(w + 2):
            if a[y, x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w + 2 and 0 <= yy < h + 2 and a[yy, xx]:
                    out_a[y, x] = True
                    c[y, x] = ol
                    break
    return out_a, c


def blit(sp, fx, fy, collar=None, flip=False, clip_bottom=None, k=CHAR, shadow_r=None):
    a, c = render_sprite(sp, collar)
    if flip:
        a, c = a[:, ::-1], c[:, ::-1]
    h, w = a.shape
    x0, y0 = int(fx - w // 2), int(fy - h + 1)
    if shadow_r is not False:
        rx = shadow_r or w * 0.42
        shadow(fx + 1, fy, rx, 2.2, 0.55)
    for y in range(h):
        if clip_bottom is not None and y0 + y >= clip_bottom:
            break
        for x in range(w):
            if a[y, x]:
                put(x0 + x, y0 + y, tuple(int(v) for v in c[y, x]), k)
    return x0, y0, w, h


RED, BLUE, AMBER = "#d8343c", "#2f6fe0", "#f0a020"
TAGCOL = {"red": RED, "blue": BLUE, "amber": AMBER}


def animal(name, fx, fy, tag, col, flip=False, wait=False, clip_bottom=None, shadow_r=None, tag_dy=0):
    sp = S.ANIMALS[name] if isinstance(name, str) else name
    x0, y0, w, h = blit(sp, fx, fy, TAGCOL[col], flip, clip_bottom, shadow_r=shadow_r)
    TAGS.append((tag, col, fx + (0.5 if w % 2 == 0 else 0), y0 - 2 + tag_dy, wait))
    return x0, y0, w, h


def bubble(text, ax, ay, side="up", dx=0, small=False, bold=False):
    BUBBLES.append((text, ax, ay, side, dx, small, bold))



def ground():
    textured(0, 0, W, H, GRASS, 1, speck=["#2a5a2e", "#5aa24c"], speck_rate=0.03)
    tufts(0, 0, W, 416, 520, "#62aa50", "#2a5a2e", 2)


def main_paths():
    path(0, 118, W, 136, 5)
    path(113, 118, 128, 430, 6)
    path(52, 90, 76, 120, 7)
    path(50, 134, 70, 142, 8)
    path(70, 302, 114, 312, 9)
    path(52, 302, 70, 314, 10)
    path(150, 300, 176, 306, 12)
    for i in range(8):
        y = 160 + i * 34
        put(119, y, "#c8a878")
        put(120, y + 1, "#6e5030")


def title_sign():
    tree(10, 22, 9, 1)
    tree(30, 18, 7, 2)
    tree(214, 22, 9, 3)
    tree(196, 16, 6, 4)
    for x in (60, 162):
        rect(x, 4, x + 3, 22, "#6a3e22")
        rect(x, 4, x + 1, 22, "#9a6436")
        outline_rect(x - 1, 3, x + 4, 23)
    signboard(56, 3, 168, 17, legs=False, color="#7a4a28")
    for x in range(58, 166, 6):
        put(x, 5, "#a8703e")
    rect(57, 4, 167, 5, "#b8804a")
    label("THE ZOO", 112, 10.5, 12, "#ffe7a6", "title")
    light(112, 12, 40, s=0.5)
    for x in (52, 172):
        rect(x - 1, 9, x + 3, 13, "#ffe6a0", EMIT)
        outline_rect(x - 2, 8, x + 4, 14)
        rect(x - 1, 9, x + 3, 13, "#ffe9a8", EMIT)
        light(x + 1, 11, 22, s=0.8)


def clinic():
    x0, y0, x1, y1 = 8, 24, 116, 92
    shadow((x0 + x1) / 2 + 4, y1 + 1, (x1 - x0) / 2 + 2, 3, 0.55)
    rect(x0, y0, x1, y1, "#5e6a78")
    for y in range(46, 86):
        for x in range(x0 + 4, x1 - 4):
            t = ((x - x0) // 6 + (y - 46) // 6) % 2
            put(x, y, "#e4eef2" if t else "#c4d6de")
            if (x - x0) % 6 == 0 or (y - 46) % 6 == 0:
                put(x, y, "#aac0ca")
    rect(x0 + 4, 46, x1 - 4, 48, "#8aa0ac")
    rect(x0 + 4, 28, x1 - 4, 46, "#cfe8e2")
    for x in range(x0 + 4, x1 - 4, 4):
        rect(x, 28, x + 1, 44, "#c0ddd6")
    rect(x0 + 4, 42, x1 - 4, 44, "#9ac4bc")
    rect(x0 + 4, 44, x1 - 4, 46, "#6e9a92")
    rect(x0, y0, x1, y0 + 4, "#3e4a58")
    rect(x0 + 1, y0 + 1, x1 - 1, y0 + 2, "#5e6e80")
    rect(x0, y0, x0 + 4, y1, "#3e4a58")
    rect(x1 - 4, y0, x1, y1, "#3e4a58")
    rect(x0 + 1, y0 + 1, x0 + 2, y1 - 1, "#5e6e80")
    rect(x1 - 3, y0 + 1, x1 - 2, y1 - 1, "#5e6e80")
    for wx in (26, 70):
        rect(wx, 30, wx + 14, 40, "#2a3a6a", EMIT)
        rect(wx + 1, 31, wx + 13, 39, "#33508c", EMIT)
        put(wx + 3, 32, "#ffffff", EMIT)
        put(wx + 10, 34, "#ffffff", EMIT)
        rect(wx + 9, 31, wx + 12, 34, "#f4f0c8", EMIT)
        rect(wx + 10, 31, wx + 12, 33, "#33508c", EMIT)
        rect(wx + 7, 30, wx + 8, 40, "#e8f0f0")
        rect(wx, 35, wx + 14, 36, "#e8f0f0")
        outline_rect(wx - 1, 29, wx + 15, 41)
        rect(wx - 1, 40, wx + 15, 42, "#e8f0f0")
    rect(50, 31, 58, 39, "#f4f6f6")
    rect(53, 32, 55, 38, "#e03a3a")
    rect(51, 34, 57, 36, "#e03a3a")
    outline_rect(49, 30, 59, 40)
    cab_x = 14
    box3d(cab_x, 38, 10, 3, 10, "#dfe8ec", "#b8c8d2")
    rect(cab_x + 1, 45, cab_x + 9, 46, "#8aa0ac")
    for i, c in enumerate(["#e04a4a", "#4aa0e0", "#f0c040", "#5ac080"]):
        put(cab_x + 1 + i * 2, 43, c)
        put(cab_x + 2 + i * 2, 48, c)
    box3d(88, 40, 18, 3, 7, "#dfe8ec", "#b8c8d2")
    rect(91, 38, 95, 40, "#e8f4ff")
    outline_rect(90, 37, 96, 41)
    put(100, 39, "#e04a4a")
    put(101, 39, "#4aa0e0")
    put(102, 38, "#5ac080")
    rect(108, 52, 110, 74, "#9aa8b4")
    rect(105, 74, 113, 75, "#5e6a78")
    rect(106, 48, 112, 54, "#bfe6f4")
    outline_rect(105, 47, 113, 55)
    ellipse(14, 80, 4, 2, "#3e7a3e")
    rect(12, 80, 17, 85, "#c8603a")
    outline_rect(11, 79, 18, 86)
    put(13, 76, "#5aa04a")
    put(15, 75, "#5aa04a")
    put(14, 77, "#3e7a3e")
    rect(x0, y1 - 8, x1, y1 - 5, "#3e4a58")
    rect(x0 + 1, y1 - 8, x1 - 1, y1 - 7, "#5e6e80")
    rect(x0, y1 - 5, x1, y1, "#a8c8c4")
    for x in range(x0, x1, 5):
        rect(x, y1 - 5, x + 1, y1, "#8ab0ac")
    rect(x0, y1 - 1, x1, y1, "#5a7a78")
    rect(52, y1 - 8, 76, y1, "#cfdde2")
    for y in range(y1 - 8, y1):
        for x in range(52, 76):
            if (x // 6 + y // 6) % 2:
                put(x, y, "#e4eef2")
    rect(56, y1 - 3, 72, y1, "#a04040")
    rect(57, y1 - 2, 71, y1 - 1, "#c05a5a")
    outline_rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1)
    signboard(14, 84, 49, 92, legs=False, color="#f4f6f6")
    rect(16, 85, 21, 91, "#f4f6f6")
    rect(18, 85, 19, 91, "#e03a3a")
    rect(16, 87, 21, 89, "#e03a3a")
    label("VET CLINIC", 34.5, 88, 7, "#1f6e66", "small")
    rect(51, y1 - 9, 52, y1 + 1, OUT)
    rect(76, y1 - 9, 77, y1 + 1, OUT)
    rect(52, y1, 76, y1 + 1, shade(DIRT[1], 0.9))
    light(62, 64, 64, (1.0, 0.97, 0.88), 0.8)
    for lx in (30, 62, 94):
        rect(lx - 3, 24, lx + 3, 26, "#f8fbff", EMIT)


def exam_table(cx, ty, hw=11):
    shadow(cx + 2, ty + 14, hw + 2, 2.5, 0.6)
    for lx in (cx - hw + 2, cx + hw - 4):
        rect(lx, ty + 8, lx + 2, ty + 14, "#7a8a96")
        outline_rect(lx - 1, ty + 8, lx + 3, ty + 15)
    box3d(cx - hw, ty, hw * 2, 5, 3, "#dce8ee", "#8a9cac")
    rect(cx - hw + 1, ty + 1, cx + hw - 1, ty + 2, "#f4fafc")
    rect(cx - hw + 4, ty + 1, cx + hw - 4, ty + 4, "#bfe6dc")


def hut():
    x0, x1 = 132, 212
    shadow((x0 + x1) / 2 + 4, 61, 42, 3, 0.55)
    rect(x0 + 2, 40, x1 - 2, 60, "#9a6a3e")
    for y in range(40, 60, 3):
        rect(x0 + 2, y, x1 - 2, y + 1, "#6e4626")
        rect(x0 + 2, y + 1, x1 - 2, y + 2, "#b07c48")
    for x in (x0 + 2, x1 - 4):
        rect(x, 40, x + 2, 60, "#5e3a20")
    rect(x0 + 2, 58, x1 - 2, 60, "#5e3a20")
    outline_rect(x0 + 1, 39, x1 - 1, 61)
    for wx in (140, 188):
        rect(wx, 45, wx + 14, 54, "#ffcf6a", EMIT)
        rect(wx + 1, 46, wx + 13, 53, "#ffe08e", EMIT)
        rect(wx + 6, 45, wx + 8, 54, "#7a4a28")
        rect(wx, 49, wx + 14, 50, "#7a4a28")
        rect(wx + 2, 46, wx + 4, 48, "#fff4c8", EMIT)
        outline_rect(wx - 1, 44, wx + 15, 55)
        rect(wx - 2, 55, wx + 16, 57, "#6e4626")
        outline_rect(wx - 3, 54, wx + 17, 58)
        for fx in range(wx - 1, wx + 15, 3):
            put(fx, 53, "#e05a6a")
            put(fx + 1, 53, "#5aa04a")
        light(wx + 7, 52, 26, s=0.9)
    rect(164, 44, 178, 60, "#5a3420")
    rect(165, 45, 177, 60, "#7a4a2a")
    rect(170, 45, 172, 60, "#5a3420")
    put(175, 53, "#ffd23a", EMIT)
    outline_rect(163, 43, 179, 61)
    rect(160, 60, 182, 63, "#8a6a4a")
    outline_rect(159, 59, 183, 64)
    rect(181, 46, 185, 51, "#ffe6a0", EMIT)
    outline_rect(180, 45, 186, 52)
    rect(182, 47, 184, 50, "#fff8dc", EMIT)
    light(183, 50, 34, s=1.0)
    for y in range(20, 41):
        t = (y - 20) / 20
        inset = int((1 - t) * 4)
        for x in range(x0 + inset - 2, x1 - inset + 2):
            row = (y - 20) // 3
            off = 3 if row % 2 else 0
            c = "#8a3c2c" if (x + off) % 6 else "#5e2a20"
            if (y - 20) % 3 == 2:
                c = "#5e2a20"
            if (y - 20) % 3 == 0 and (x + off) % 6:
                c = "#a8503a"
            put(x, y, c)
    rect(x0 - 2, 40, x1 + 2, 42, "#4a2018")
    rect(x0 + 6, 19, x1 - 6, 21, "#c86a4a")
    for y in range(19, 43):
        t = (y - 20) / 20
        inset = int((1 - t) * 4)
        put(x0 + inset - 3, y, OUT)
        put(x1 - inset + 2, y, OUT)
    rect(x0 + 4, 18, x1 - 4, 19, OUT)
    rect(x0 - 3, 42, x1 + 3, 43, OUT)
    rect(196, 10, 202, 22, "#7a6a68")
    rect(196, 10, 198, 22, "#9a8a88")
    outline_rect(195, 9, 203, 22)
    rect(194, 8, 204, 10, "#5a4a48")
    for i, (sx, sy) in enumerate([(200, 5), (202, 2), (199, 0)]):
        put(sx, sy, "#8a8a9a")
        put(sx + 1, sy, "#6a6a7a")
    signboard(152, 25, 192, 35, legs=False, color="#5a3420")
    label("KEEPER", 172, 30, 9, "#ffe7a6", "title")


def corral():
    x0, y0, x1, y1 = 124, 64, 220, 116
    textured(x0, y0, x1, y1, CORRAL, 21, speck=["#d8b46a", "#7a5a3a"], speck_rate=0.05)
    for _ in range(40):
        x, y = rng.randrange(x0 + 2, x1 - 2), rng.randrange(y0 + 2, y1 - 2)
        put(x, y, "#e0c070")
        put(x + 1, y, "#e0c070")
    bale(130, 70, 12, 5, 5)
    bale(132, 84, 12, 5, 5)
    hfence(x0, x1, y0 + 2, gaps=[(164, 180)])
    vfence(x0, y0 + 2, y1)
    vfence(x1 - 2, y0 + 2, y1)
    hfence(x0, x1, y1, gaps=[(162, 178)])
    gatepost(160, y1)
    gatepost(178, y1)


def pen():
    x0, y0, x1, y1 = 8, 140, 112, 300
    textured(x0, y0, x1, y1, PENDIRT, 31, speck=["#e0c070", "#d8b458", "#7a5a34"], speck_rate=0.07)
    rr = random.Random(9)
    for _ in range(70):
        x, y = rr.randrange(x0 + 2, x1 - 3), rr.randrange(y0 + 2, y1 - 2)
        put(x, y, "#e8cc78")
        put(x + 1, y + (1 if rr.random() < 0.5 else -1), "#e8cc78")
    for _ in range(10):
        x, y = rr.randrange(x0 + 4, x1 - 4), rr.randrange(y0 + 6, y1 - 4)
        put(x, y, "#5a9a46")
        put(x - 1, y - 1, "#5a9a46")
        put(x + 1, y - 1, "#5a9a46")
    ellipse(88, 278, 9, 4, "#7a5a36")
    ellipse(88, 278, 7, 3, "#4a7aa8")
    put(85, 277, "#9ac8f0")
    put(86, 277, "#9ac8f0")


def pen_props():
    tree(96, 176, 8, 33)
    shadow(62, 290, 12, 2, 0.6)
    rect(50, 282, 74, 289, "#7a4a28")
    rect(50, 282, 74, 284, "#9a6436")
    for x in range(52, 74, 5):
        put(x, 286, "#5a3820")
    ellipse(74, 285.5, 2.5, 3.5, "#c89a5a")
    ellipse(74, 285.5, 1.2, 2, "#a87a44")
    outline_rect(49, 281, 74, 290)
    for (sx, sy) in [(24, 222), (90, 206), (16, 250)]:
        for k in range(6):
            put(sx + k, sy + (k % 2), "#e8cc78")
            put(sx + k + 1, sy - 1 + (k % 3 == 0), "#d8b458")
    shadow(98, 236, 4, 1.5, 0.6)
    rect(95, 229, 101, 236, "#8a8a96")
    rect(95, 229, 97, 236, "#aaaab6")
    ellipse(98, 229, 3, 1, "#5a8ac8")
    outline_rect(94, 228, 102, 237)
    bale(20, 160, 20, 6, 6)
    bale(80, 240, 20, 6, 6)
    light(30, 176, 40, s=0.6)
    light(80, 262, 40, s=0.6)
    shadow(76, 210, 16, 2.5, 0.6)
    box3d(60, 199, 28, 4, 6, "#4a86c8", "#7a4e2c")
    rect(61, 200, 87, 202, "#6aa6e0")
    put(64, 200, "#c8e8ff")
    put(65, 200, "#c8e8ff")
    put(78, 201, "#c8e8ff")
    for x in (61, 86):
        rect(x, 209, x + 1, 211, "#5a3a20")
    rock(32, 272, 9)


def meadow():
    x0, y0, x1, y1 = 128, 140, 220, 248
    textured(x0, y0, x1, y1, LUSH, 41, speck=["#78bc5e"], speck_rate=0.03)
    tufts(x0, y0, x1, y1, 120, "#7cc062", "#2e6a32", 42)
    flowers(x0 + 4, y0 + 4, x1 - 4, y1 - 4, 46, ["#ffffff", "#ffe066", "#ff9ab8", "#c8a0ff"], 43)


def pond():
    x0, y0, x1, y1 = 166, 182, 212, 226
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    ellipse(cx, cy + 1, rx + 2, ry + 2, "#6a5a3a")
    ellipse(cx, cy, rx + 1, ry + 1, "#8a7a50")
    ellipse(cx, cy + 1, rx, ry, "#2a5a96")
    ellipse(cx, cy + 2, rx - 1, ry - 2, "#3a72b4")
    ellipse(cx + 1, cy + 4, rx - 5, ry - 6, "#3e7cc0")
    rect(int(cx - rx + 3), int(cy - ry + 1), int(cx + rx - 3), int(cy - ry + 3), "#1e4a80")
    for i in range(8):
        a = i / 8 * math.tau + 0.3
        put(cx + math.cos(a) * (rx + 1.5), cy + math.sin(a) * (ry + 1.5), "#9a9aa6")
    for (px, py) in [(176, 204), (200, 196), (194, 216)]:
        ellipse(px, py, 3, 2, "#3c8a3a")
        put(px + 1, py - 1, "#2a5a96")
        put(px - 1, py - 1, "#6ab858")
    put(200, 194, "#ffb0d0")
    put(201, 194, "#ffd0e4")
    ellipse(196, 190, 4, 1.5, "#d8ecff", EMIT)
    ellipse(196, 190, 2, 1, "#ffffff", EMIT)
    for (wx, wy) in [(178, 212), (186, 198), (204, 208)]:
        rect(wx, wy, wx + 4, wy + 1, "#8ac0f0")
    for x in range(int(x0 - 1), int(x1 + 2), 3):
        if rng.random() < 0.6:
            put(x, cy - ry - 2, "#7cc062")
            put(x, cy - ry - 3, "#5aa04a")
    for (rx_, ry_) in [(168, 196), (210, 202), (172, 222)]:
        for k in range(4):
            put(rx_, ry_ - k, "#4a8a3a")
            put(rx_ + 1, ry_ - k - 1, "#5a9a46")
        rect(rx_, ry_ - 6, rx_ + 2, ry_ - 3, "#7a4a2a")


def meadow_fence():
    x0, y0, x1, y1 = 128, 140, 220, 248
    hfence(x0, x1, y0 + 2)
    vfence(x0, y0 + 2, y1, gaps=[(152, 178)])
    vfence(x1 - 2, y0 + 2, y1)
    hfence(x0, x1, y1)
    gatepost(128, 152)
    gatepost(128, 190)


def shed():
    x0, x1, yt, yb = 160, 208, 264, 300
    shadow((x0 + x1) / 2 + 4, yb + 1, 28, 3, 0.55)
    rect(x0, yt + 10, x1, yb, "#b0382c")
    for x in range(x0, x1, 4):
        rect(x, yt + 10, x + 1, yb, "#8c2a22")
    rect(x0, yb - 2, x1, yb, "#6a2018")
    rect(x0, yt + 10, x0 + 2, yb, "#f0e6d6")
    rect(x1 - 2, yt + 10, x1, yb, "#f0e6d6")
    cx = (x0 + x1) // 2
    for y in range(yt - 6, yt + 11):
        half = int((y - (yt - 6)) * 1.55)
        for x in range(cx - half, cx + half):
            c = "#6a3a3a" if (y - yt) % 3 else "#4a2828"
            if abs(x - (cx - half)) < 2 or abs(x - (cx + half - 1)) < 2:
                c = "#f0e6d6"
            put(x, y, c)
        put(cx - half - 1, y, OUT)
        put(cx + half, y, OUT)
    rect(x0 - 3, yt + 10, x1 + 3, yt + 12, "#4a2828")
    rect(x0 - 4, yt + 12, x1 + 4, yt + 13, OUT)
    rect(cx - 10, yt + 15, cx + 10, yb, "#f0e6d6")
    rect(cx - 9, yt + 16, cx + 9, yb, "#9a2c24")
    for i in range(18):
        put(cx - 9 + i, yt + 16 + int(i * 19 / 18), "#f0e6d6")
        put(cx + 8 - i, yt + 16 + int(i * 19 / 18), "#f0e6d6")
    rect(cx, yt + 15, cx + 1, yb, "#f0e6d6")
    outline_rect(x0 - 1, yt + 9, x1 + 1, yb + 1)
    signboard(cx - 12, yt - 1, cx + 12, yt + 8, legs=False, color="#f0e6d6")
    label("FEED", cx, yt + 3.5, 9, "#9a2c24", "title")
    rect(cx - 2, yt - 8, cx + 2, yt - 5, "#ffe6a0", EMIT)
    light(cx, yt - 2, 34, s=1.0)
    for (sx, sy) in [(140, 296), (148, 298)]:
        shadow(sx + 2, sy, 5, 2, 0.6)
        ellipse(sx, sy - 4, 4, 4.5, OUT)
        ellipse(sx, sy - 4, 3, 3.5, "#d8c49a")
        rect(sx - 1, sy - 9, sx + 2, sy - 7, "#a88a5a")
        put(sx - 1, sy - 5, "#b8a070")
    bale(136, 276, 14, 5, 5)


def residents():
    x0, y0, x1, y1 = 8, 312, 112, 404
    textured(x0, y0, x1, y1, LUSH, 51, speck=["#78bc5e"], speck_rate=0.03)
    tufts(x0, y0, x1, y1, 90, "#7cc062", "#2e6a32", 52)
    flowers(x0 + 4, y0 + 4, x1 - 4, y1 - 4, 18, ["#ffffff", "#ffe066"], 53)
    ellipse(30, 342, 20, 9, "#6a5a3a")
    ellipse(30, 341, 19, 8, "#8a7a50")
    ellipse(30, 342, 17, 7, "#2a5a96")
    ellipse(30, 343, 15, 5, "#3a72b4")
    rect(16, 336, 44, 338, "#1e4a80")
    rect(22, 344, 26, 345, "#8ac0f0")
    rect(36, 340, 39, 341, "#8ac0f0")


def residents_props():
    tree(100, 336, 9, 61)
    bush(14, 396, 4, 62, "#e04a5a")
    bush(104, 398, 4, 63)
    shadow(60, 372, 7, 2, 0.6)
    rect(54, 362, 66, 372, "#7a4a28")
    rect(54, 362, 56, 372, "#9a6436")
    ellipse(60, 362, 6, 2.5, "#c89a5a")
    ellipse(60, 362, 3, 1.2, "#a87a44")
    outline_rect(53, 360, 67, 373)


def residents_fence():
    x0, y0, x1, y1 = 8, 312, 112, 404
    hfence(x0, x1, y0 + 2, gaps=[(52, 68)])
    vfence(x0, y0 + 2, y1)
    vfence(x1 - 2, y0 + 2, y1)
    hfence(x0, x1, y1)
    gatepost(50, y0 + 2)
    gatepost(68, y0 + 2)


def pen_fence():
    x0, y0, x1, y1 = 8, 140, 112, 300
    hfence(x0, x1, y0 + 2, gaps=[(50, 70)])
    vfence(x0, y0 + 2, y1)
    vfence(x1 - 2, y0 + 2, y1)
    hfence(x0, x1, y1)
    gatepost(48, y0 + 2)
    gatepost(70, y0 + 2)


def dock():
    x0, y0, x1, y1 = 132, 336, 218, 404
    shadow((x0 + x1) / 2 + 3, y1 + 8, 46, 3, 0.5)
    for y in range(y0, y1):
        row = (y - y0) // 4
        base = ["#a8703e", "#9a6638", "#b07844"][row % 3]
        for x in range(x0, x1):
            c = base
            if (y - y0) % 4 == 3:
                c = "#5e3a1e"
            elif (x + row * 13) % 29 == 0:
                c = "#6e4424"
            elif (y - y0) % 4 == 0:
                c = shade(base, 1.12)
            put(x, y, c)
        if (y - y0) % 4 == 1:
            for x in range(x0 + 3 + (row * 7) % 11, x1, 22):
                put(x, y, "#4a3018")
    rect(x0, y1, x1, y1 + 8, "#6e4424")
    for y in range(y1, y1 + 8, 2):
        rect(x0, y, x1, y + 1, "#5a361c")
    for x in range(x0, x1, 12):
        rect(x, y1, x + 3, y1 + 9, "#4a2c16")
        rect(x, y1, x + 1, y1 + 9, "#6e4424")
    for x in range(x0, x1, 8):
        rect(x, y1 - 2, x + 4, y1, "#f0c020")
        rect(x + 4, y1 - 2, x + 8, y1, "#2a2a30")
    outline_rect(x0 - 1, y0 - 1, x1 + 1, y1 + 9)
    shadow(168, 360, 10, 2, 0.6)
    rect(158, 354, 178, 358, "#c8a070")
    for x in range(158, 178, 4):
        rect(x, 354, x + 3, 358, "#d8b080")
    for (sx, sy) in [(162, 354), (168, 353), (174, 354), (165, 350), (171, 350)]:
        ellipse(sx, sy - 2, 3, 2.5, OUT)
        ellipse(sx, sy - 2, 2.2, 1.8, "#e8d8b0")
        put(sx - 1, sy - 3, "#fff4d8")
    outline_rect(157, 353, 179, 359)
    for (rx_, ry_) in [(140, 398), (210, 398)]:
        ellipse(rx_, ry_ - 2, 4, 2.5, OUT)
        ellipse(rx_, ry_ - 2, 3, 1.8, "#c8a060")
        ellipse(rx_, ry_ - 2, 1.4, 0.8, "#7a5a30")
    signboard(150, 338, 200, 347, legs=False, color="#3a4a5a")
    label("LOADING DOCK", 175, 342.5, 7, "#ffe7a6", "small")
    for (bx, by) in [(206, 366), (212, 372)]:
        shadow(bx + 2, by, 4, 1.5, 0.6)
        rect(bx - 3, by - 8, bx + 3, by, "#4a7ac8")
        rect(bx - 3, by - 8, bx - 1, by, "#6a9ae0")
        rect(bx - 3, by - 6, bx + 3, by - 5, "#2a4a80")
        rect(bx - 3, by - 3, bx + 3, by - 2, "#2a4a80")
        outline_rect(bx - 4, by - 9, bx + 4, by + 1)
        ellipse(bx, by - 8, 3, 1, "#8ab0f0")


def crate(cx, by, inner):
    w, d, h = 22, 5, 11
    x, y = cx - w // 2, by - d - h
    shadow(cx + 3, by, w / 2 + 2, 2.5, 0.55)
    rect(x, y, x + w, y + d, "#4a2c16")
    outline_rect(x - 1, y - 1, x + w + 1, y + d + 1)
    rect(x, y, x + w, y + 1, "#c8945a")
    inner()
    rect(x, y + d, x + w, y + d + h, "#b88450")
    for yy in range(y + d, y + d + h, 3):
        rect(x, yy, x + w, yy + 1, "#8a5a32")
    rect(x, y + d, x + 2, y + d + h, "#d8a468")
    rect(x + w - 2, y + d, x + w, y + d + h, "#8a5a32")
    for i in range(w - 4):
        put(x + 2 + i, y + d + 1 + int(i * (h - 2) / (w - 4)), "#d8a468")
    outline_rect(x - 1, y + d - 1, x + w + 1, y + d + h + 1)
    rect(x + 6, y + d + 4, x + w - 6, y + d + 7, "#efe6d0")
    outline_rect(x + 5, y + d + 3, x + w - 5, y + d + 8)
    return x, y


def stonewall(x0, x1, y):
    for x in range(x0, x1):
        for yy in range(y - 7, y):
            row = (yy - (y - 7)) // 3
            c = "#8a8494" if (x + row * 3) % 7 else "#5a5664"
            if (yy - (y - 7)) % 3 == 2:
                c = "#5a5664"
            put(x, yy, c)
        put(x, y - 8, "#b8b2c0")
        put(x, y - 9, OUT)
        put(x, y, OUT)
        put(x, y + 1, shade(img[min(H - 1, y + 1), x], 0.6))
    rect(x0 - 1, y - 9, x0, y + 1, OUT)
    rect(x1, y - 9, x1 + 1, y + 1, OUT)


def boundary():
    stonewall(0, 102, 414)
    stonewall(130, 132, 414)
    gatepost(104, 414, lamp=True)
    gatepost(128, 414, lamp=True)
    light(106, 396, 30, s=0.9)
    light(130, 396, 30, s=0.9)


def road():
    rect(0, 416, W, 428, "#9a968e")
    for x in range(0, W, 8):
        rect(x, 416, x + 1, 428, "#7e7a74")
    rect(0, 416, W, 417, "#b8b4ac")
    rect(0, 426, W, 428, "#6a665e")
    textured(0, 428, W, 496, ["#2e303c", "#34363f", "#383a46", "#3c3e4a"], 71, speck=["#4a4c58", "#24262e"], speck_rate=0.05)
    rect(0, 428, W, 430, "#22242c")
    for x in range(4, W, 16):
        rect(x, 461, x + 8, 463, "#e8b838")
    rect(0, 494, W, 496, "#8a867e")
    rect(0, 496, W, 498, "#5e5a54")
    ellipse(40, 448, 10, 3, "#2a2c36")
    ellipse(170, 486, 8, 2, "#2a2c36")


def jungle():
    rect(0, 498, W, H, "#0e3220")
    rr = random.Random(81)
    for i in range(60):
        cx = rr.randrange(-6, W + 6)
        cy = rr.randrange(504, H + 8)
        r = rr.randrange(5, 10)
        ellipse(cx, cy, r + 1, r * 0.8 + 1, "#08241a")
        ellipse(cx, cy, r, r * 0.8, rr.choice(["#1c5a30", "#246638", "#1a502c"]))
        ellipse(cx - 1, cy - 2, r * 0.65, r * 0.45, rr.choice(["#2f8442", "#38904a"]))
        ellipse(cx - 2, cy - 3, r * 0.3, r * 0.2, "#5cb060")
    for i in range(9):
        lx, ly = rr.randrange(4, W - 4), rr.randrange(506, H - 2)
        for d in range(7):
            put(lx - d, ly - d // 2, "#4aa858")
            put(lx + d, ly - d // 2, "#4aa858")
            put(lx - d, ly - d // 2 + 1, "#2a7a3a")
            put(lx + d, ly - d // 2 + 1, "#2a7a3a")
    for i in range(22):
        x = rr.randrange(0, W)
        for k in range(6):
            put(x - k, 500 + k // 2, "#3a8a48")
            put(x + k, 500 + k // 2, "#3a8a48")
        put(x, 499, "#5aa85a")
    for i in range(14):
        x, y = rr.randrange(0, W), rr.randrange(504, H)
        c = rr.choice(["#ff6a5a", "#ffb03a", "#ff8ac8"])
        put(x, y, c)
        put(x + 1, y, shade(c, 0.8))
        put(x, y + 1, shade(c, 0.8))
    for (ex, ey) in [(30, 514), (138, 520)]:
        put(ex, ey, "#ffe24a", EMIT)
        put(ex + 3, ey, "#ffe24a", EMIT)


def tower():
    x0, x1, gy = 198, 222, 520
    cx = (x0 + x1) / 2
    top = gy - 44
    shadow(cx + 3, gy, 14, 3, 0.55)
    for lx in (x0 + 1, x1 - 3):
        rect(lx, top + 10, lx + 2, gy, "#6a4226")
        rect(lx, top + 10, lx + 1, gy, "#8a5a32")
        outline_rect(lx - 1, top + 10, lx + 3, gy + 1)
    for i in range(gy - top - 14):
        put(x0 + 3 + int(i * 16 / (gy - top - 14)), top + 14 + i, "#5a3820")
        put(x1 - 4 - int(i * 16 / (gy - top - 14)), top + 14 + i, "#5a3820")
    for y in range(top + 16, gy, 5):
        rect(cx - 3, y, cx + 3, y + 1, "#a8703e")
    rect(cx - 3, top + 12, cx - 2, gy, "#5a3820")
    rect(cx + 2, top + 12, cx + 3, gy, "#5a3820")
    box3d(x0 - 2, top + 8, x1 - x0 + 4, 3, 4, "#a8703e", "#7a4a28")
    rect(x0, top, x1, top + 8, "#8a5a32")
    for y in range(top, top + 8, 2):
        rect(x0, y, x1, y + 1, "#7a4a28")
    rect(x0 + 5, top + 1, x1 - 5, top + 7, "#ffcf6a", EMIT)
    rect(x0 + 6, top + 2, x1 - 6, top + 6, "#ffe08e", EMIT)
    outline_rect(x0 + 4, top, x1 - 4, top + 8)
    outline_rect(x0 - 1, top - 1, x1 + 1, top + 9)
    for y in range(top - 12, top):
        half = 3 + (y - (top - 12)) * 1.3
        for x in range(int(cx - half), int(cx + half)):
            c = "#8a3c2c" if (x + y) % 4 else "#6a2c22"
            if y % 3 == 0:
                c = "#a8503a"
            put(x, y, c)
        put(int(cx - half) - 1, y, OUT)
        put(int(cx + half), y, OUT)
    rect(cx - 4, top - 13, cx + 4, top - 12, OUT)
    rect(x0 - 3, top - 1, x1 + 3, top, OUT)
    rect(cx - 1, top - 18, cx + 1, top - 12, "#5a3820")
    rect(cx + 1, top - 18, cx + 6, top - 15, "#e04a4a")
    light(cx, top + 6, 34, s=1.0)


def transfer_truck():
    x0, y0 = 112, 422
    shadow(x0 + 42, 455, 42, 2.5, 0.6)
    rect(x0, y0, x0 + 56, y0 + 4, "#dfe4ea")
    rect(x0, y0 + 4, x0 + 56, y0 + 30, "#c8d0d8")
    rect(x0, y0 + 4, x0 + 56, y0 + 6, "#e8eef4")
    for x in range(x0 + 4, x0 + 56, 8):
        rect(x, y0 + 6, x + 1, y0 + 30, "#aab4c0")
    rect(x0 + 6, y0 + 10, x0 + 50, y0 + 22, "#2a7a4a")
    rect(x0 + 7, y0 + 11, x0 + 49, y0 + 12, "#3a9a5e")
    outline_rect(x0 + 5, y0 + 9, x0 + 51, y0 + 23)
    rect(x0, y0 + 28, x0 + 56, y0 + 30, "#8a96a4")
    outline_rect(x0 - 1, y0 - 1, x0 + 57, y0 + 31)
    rect(x0 - 3, y0 + 4, x0, y0 + 30, "#9aa6b4")
    rect(x0 - 3, y0 + 4, x0 - 2, y0 + 30, "#b8c4d0")
    outline_rect(x0 - 4, y0 + 3, x0, y0 + 31)
    cx = x0 + 57
    rect(cx, y0 + 8, cx + 20, y0 + 30, "#2f6fb0")
    rect(cx, y0 + 8, cx + 20, y0 + 10, "#4a8ad0")
    rect(cx + 2, y0 + 11, cx + 12, y0 + 19, "#9ad0f0", EMIT)
    rect(cx + 3, y0 + 12, cx + 6, y0 + 14, "#dff4ff", EMIT)
    rect(cx + 13, y0 + 11, cx + 18, y0 + 19, "#7ab4e0")
    outline_rect(cx + 1, y0 + 10, cx + 13, y0 + 20)
    rect(cx + 14, y0 + 21, cx + 18, y0 + 22, "#1c3a68")
    rect(cx + 16, y0 + 24, cx + 20, y0 + 28, "#fff4c0", EMIT)
    rect(cx, y0 + 28, cx + 20, y0 + 30, "#1c3a68")
    outline_rect(cx - 1, y0 + 7, cx + 21, y0 + 31)
    rect(cx + 20, y0 + 22, cx + 22, y0 + 30, "#5a6a7a")
    for wx in (x0 + 10, x0 + 22, cx + 10):
        ellipse(wx, y0 + 31, 4.5, 4.5, OUT)
        ellipse(wx, y0 + 31, 3.5, 3.5, "#2a2a34")
        ellipse(wx, y0 + 31, 1.6, 1.6, "#9aa0ac")
    label("BATCH 8", x0 + 28, y0 + 16, 9, "#ffffff", "title")
    light(cx + 34, y0 + 28, 28, (1.0, 0.95, 0.75), 0.9)


def delivery_truck():
    x0, y0 = 6, 470
    shadow(x0 + 22, 500, 24, 2.5, 0.5)
    rect(x0, y0, x0 + 28, y0 + 3, "#f4ecd8")
    rect(x0, y0 + 3, x0 + 28, y0 + 22, "#e8d8b4")
    for x in range(x0 + 3, x0 + 28, 6):
        rect(x, y0 + 4, x + 1, y0 + 22, "#cdbb94")
    rect(x0 + 4, y0 + 8, x0 + 24, y0 + 16, "#c86a2a")
    outline_rect(x0 + 3, y0 + 7, x0 + 25, y0 + 17)
    outline_rect(x0 - 1, y0 - 1, x0 + 29, y0 + 23)
    cx = x0 + 29
    rect(cx, y0 + 6, cx + 13, y0 + 22, "#c83c3c")
    rect(cx, y0 + 6, cx + 13, y0 + 8, "#e05a5a")
    rect(cx + 2, y0 + 9, cx + 9, y0 + 14, "#9ad0f0", EMIT)
    rect(cx + 3, y0 + 10, cx + 5, y0 + 11, "#dff4ff", EMIT)
    outline_rect(cx + 1, y0 + 8, cx + 10, y0 + 15)
    rect(cx + 10, y0 + 17, cx + 13, y0 + 20, "#fff4c0", EMIT)
    outline_rect(cx - 1, y0 + 5, cx + 14, y0 + 23)
    for wx in (x0 + 8, cx + 7):
        ellipse(wx, y0 + 23, 4, 4, OUT)
        ellipse(wx, y0 + 23, 3, 3, "#2a2a34")
        ellipse(wx, y0 + 23, 1.2, 1.2, "#9aa0ac")
    label("POST", x0 + 14, y0 + 12, 7, "#ffffff", "small")
    light(cx + 20, y0 + 18, 18, (1.0, 0.95, 0.75), 0.6)


def streetlamp(x, by):
    lamppost(x, by, 20)
    light(x + 1, by - 6, 38, s=1.0)



def scene():
    ground()
    main_paths()
    title_sign()
    clinic()
    hut()
    corral()
    pen()
    meadow()
    pond()
    residents()
    dock()
    road()
    jungle()

    tree(208, 154, 8, 91)
    bush(222, 132, 4, 11)
    tree(4, 112, 7, 12)
    bush(124, 54, 4, 13, "#e04a5a")
    tree(214, 316, 9, 14)
    tree(4, 316, 6, 15)
    bush(222, 408, 4, 16)
    bush(4, 408, 4, 17, "#ffd23a")
    tree(140, 330, 6, 18)

    for cx in (22, 56, 90):
        exam_table(cx, 62, 9)

    pen_props()
    pen_fence()
    signboard(14, 128, 46, 137, legs=False)
    label("HOLDING PEN", 30, 132.5, 7, "#ffe7a6", "small")

    meadow_fence()
    signboard(150, 128, 180, 137, legs=False)
    label("MEADOW", 165, 132.5, 7, "#ffe7a6", "small")

    shed()

    residents_props()
    residents_fence()
    signboard(16, 300, 48, 309, legs=False)
    label("RESIDENTS", 32, 304.5, 7, "#ffe7a6", "small")

    lamppost(126, 120, 16)
    light(127, 100, 40, s=1.0)
    lamppost(110, 250, 16)
    light(111, 232, 38, s=1.0)
    lamppost(130, 330, 16)
    light(131, 312, 40, s=1.0)
    lamppost(46, 118, 14)
    light(47, 102, 34, s=0.9)
    lamppost(84, 152, 14)
    light(85, 140, 36, s=0.9)
    lamppost(10, 296, 14)
    light(11, 282, 34, s=0.8)
    lamppost(214, 342, 18)
    light(215, 322, 44, s=1.0)
    lamppost(134, 254, 14)
    light(135, 240, 30, s=0.8)
    light(186, 210, 30, (0.85, 0.95, 1.1), 0.5)
    light(60, 366, 40, (0.9, 0.9, 1.0), 0.35)
    light(160, 440, 40, s=0.6)
    light(30, 480, 36, s=0.6)

    boundary()
    streetlamp(20, 426)
    streetlamp(92, 426)
    streetlamp(214, 426)
    tower()
    light(182, 508, 30, s=0.8)
    fireflies()


def draw_partial(a, c, cx, top, rows):
    h, w = a.shape
    x0 = cx - w // 2
    for y in range(min(h, rows)):
        for x in range(w):
            if a[y, x]:
                put(x0 + x, top + y, tuple(int(v) for v in c[y, x]), CHAR)


def road_items():
    streetlamp(20, 426)
    streetlamp(92, 426)
    streetlamp(214, 426)
    transfer_truck()
    delivery_truck()


def fireflies():
    rr = random.Random(99)
    pts = [(rr.randrange(0, W), rr.randrange(0, 416)) for _ in range(26)] + [(rr.randrange(0, W), rr.randrange(500, H)) for _ in range(10)]
    for (x, y) in pts:
        if kind[y, x] == CHAR:
            continue
        put(x, y, "#e8ff8a", EMIT)
        light(x, y, 5, (0.9, 1.0, 0.5), 0.5)



def apply_lighting():
    ys, xs = np.mgrid[0:H, 0:W]
    lightmap = np.zeros((H, W, 3))
    for (lx, ly, r, col, s) in LIGHTS:
        d = np.sqrt(((xs - lx) / r) ** 2 + ((ys - ly) / (r * 0.8)) ** 2)
        f = np.clip(1 - d, 0, 1) ** 1.4 * s
        lightmap += f[..., None] * np.array(col)[None, None, :]
    amb_world = np.array([0.48, 0.54, 0.80])
    amb_char = np.array([0.80, 0.82, 0.96])
    total = amb_world + lightmap * 0.85
    q = 0.08
    dith = (BAYER[ys % 4, xs % 4] - 0.5)[..., None] * q
    total = np.floor((total + dith) / q + 0.5) * q
    total = np.minimum(total, 1.12)
    tchar = np.minimum(amb_char + lightmap * 0.35, 1.1)
    out = img.copy()
    world = kind == 0
    out[world] = img[world] * total[world]
    ch = kind == CHAR
    out[ch] = img[ch] * tchar[ch]
    return np.clip(out, 0, 255)



FONTS = {
    "title": "/System/Library/Fonts/Avenir Next.ttc",
    "small": "/System/Library/Fonts/Avenir Next Condensed.ttc",
    "tag": "/System/Library/Fonts/Avenir Next Condensed.ttc",
}


def font(kind_, size, bold=True):
    path = FONTS[kind_]
    idx = {"title": 2, "small": 2, "tag": 2}[kind_]
    try:
        return ImageFont.truetype(path, size, index=idx)
    except Exception:
        return ImageFont.truetype("/System/Library/Fonts/SFNSMono.ttf", size)


def text_center(d, cx, cy, text, f, fill, stroke=None):
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = cx - tw / 2 - bb[0]
    y = cy - th / 2 - bb[1]
    if stroke:
        d.text((round(x), round(y)), text, font=f, fill=fill, stroke_width=1, stroke_fill=stroke)
    else:
        d.text((round(x), round(y)), text, font=f, fill=fill)


def draw_tag(d, text, col, cx, by, wait):
    f = font("tag", 13)
    bb = d.textbbox((0, 0), text, font=f)
    tw = bb[2] - bb[0]
    extra = 12 if wait else 0
    w = tw + 10 + extra
    h = 15
    cx = cx * SCALE
    by = by * SCALE
    x0 = int(cx - w / 2)
    y0 = int(by - h - 4)
    fill = hx(TAGCOL[col])
    dark = shade(fill, 0.55)
    if wait:
        d.rounded_rectangle((x0 - 3, y0 - 3, x0 + w + 3, y0 + h + 3), radius=9, fill=(255, 226, 60))
        d.rounded_rectangle((x0 - 1, y0 - 1, x0 + w + 1, y0 + h + 1), radius=7, fill=(40, 20, 20))
    else:
        d.rounded_rectangle((x0 - 1, y0 - 1, x0 + w + 1, y0 + h + 1), radius=8, fill=(28, 20, 32))
    d.polygon([(cx - 4, y0 + h), (cx + 4, y0 + h), (cx, y0 + h + 5)], fill=(255, 226, 60) if wait else (28, 20, 32))
    d.polygon([(cx - 2, y0 + h), (cx + 2, y0 + h), (cx, y0 + h + 3)], fill=fill)
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=7, fill=fill)
    d.rounded_rectangle((x0 + 2, y0 + 1, x0 + w - 2, y0 + 5), radius=3, fill=mixc(fill, "#ffffff", 0.22))
    d.rectangle((x0 + 3, y0 + 4, x0 + w - 3, y0 + 6), fill=mixc(fill, "#ffffff", 0.08))
    d.line((x0 + 4, y0 + h - 1, x0 + w - 4, y0 + h - 1), fill=dark)
    if wait:
        d.ellipse((x0 + 2, y0 + 2, x0 + 13, y0 + 13), fill=(255, 226, 60))
        text_center(d, x0 + 7.5, y0 + 7.5, "!", font("title", 11), (60, 20, 20))
    text_center(d, x0 + extra / 2 + w / 2 + (1 if wait else 0), y0 + h / 2, text, f, (255, 255, 255), stroke=dark)


def draw_bubble(d, text, ax, ay, side, dx, small, bold):
    f = font("title", 11 if small else 13)
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    w, h = tw + 12, (17 if small else 20)
    ax, ay = ax * SCALE, ay * SCALE
    if side == "right":
        x0, y0 = int(ax + 9), int(ay - h / 2)
        d.rounded_rectangle((x0 - 2, y0 - 2, x0 + w + 2, y0 + h + 2), radius=8, fill=(28, 20, 32))
        d.polygon([(x0, ay - 5), (x0, ay + 3), (ax, ay)], fill=(28, 20, 32))
        d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=6, fill=(255, 251, 238))
        d.polygon([(x0 + 1, ay - 3), (x0 + 1, ay + 1), (ax + 3, ay - 0.5)], fill=(255, 251, 238))
        d.line((x0 + 4, y0 + h - 1, x0 + w - 4, y0 + h - 1), fill=(214, 204, 190))
        text_center(d, x0 + w / 2, y0 + h / 2 - 0.5, text, f, (200, 30, 40) if bold else (50, 36, 48))
        return
    cx = ax + dx * SCALE
    x0, y0 = int(cx - w / 2), int(ay - h - 7)
    d.rounded_rectangle((x0 - 2, y0 - 2, x0 + w + 2, y0 + h + 2), radius=8, fill=(28, 20, 32))
    tx = min(max(ax, x0 + 9), x0 + w - 7)
    d.polygon([(tx - 6, y0 + h), (tx + 4, y0 + h), (ax - 3, y0 + h + 9)], fill=(28, 20, 32))
    d.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=6, fill=(255, 251, 238))
    d.polygon([(tx - 4, y0 + h - 1), (tx + 2, y0 + h - 1), (ax - 2.5, y0 + h + 5)], fill=(255, 251, 238))
    d.line((x0 + 4, y0 + h - 1, x0 + w - 4, y0 + h - 1), fill=(214, 204, 190))
    col = (200, 30, 40) if bold else (50, 36, 48)
    text_center(d, x0 + w / 2, y0 + h / 2 - 0.5, text, f, col)


def ui(big):
    d = ImageDraw.Draw(big)
    for (text, cx, cy, size, color, fk) in LABELS:
        text_center(d, cx * SCALE + 0.5, cy * SCALE, text, font(fk, int(size * 1.5)), hx(color))


TINT = np.array([0.9, 0.92, 1.0])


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
    col = c * (TINT if tint else 1.0)
    out[..., :3] = np.clip(col, 0, 255).astype(np.uint8)
    out[..., 3] = np.where(a, 255, 0)
    return out


def fit(rgba, w, h, flip=False):
    if flip:
        rgba = rgba[:, ::-1]
    sh, sw = rgba.shape[:2]
    if sw > w or sh > h:
        raise SystemExit(f"sprite {sw}x{sh} does not fit {w}x{h}")
    out = np.zeros((h, w, 4), np.uint8)
    x0 = (w - sw) // 2
    out[h - sh:, x0:x0 + sw] = rgba
    return out


def capture(fn, box):
    global img, kind
    saved = (img, kind, len(LIGHTS), len(LABELS))
    img = np.full((H, W, 3), -1.0)
    kind = np.zeros((H, W), np.uint8)
    fn()
    x0, y0, x1, y1 = box
    part = img[y0:y1, x0:x1]
    out = np.zeros(part.shape[:2] + (4,), np.uint8)
    mask = part[..., 0] >= 0
    out[..., :3] = np.clip(np.where(mask[..., None], part * TINT, 0), 0, 255).astype(np.uint8)
    out[..., 3] = np.where(mask, 255, 0)
    img, kind = saved[0], saved[1]
    del LIGHTS[saved[2]:]
    del LABELS[saved[3]:]
    return out


def grid_rgba(rows, pal):
    h, w = len(rows), max(len(r) for r in rows)
    out = np.zeros((h, w, 4), np.uint8)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in pal:
                out[y, x, :3] = hx(pal[ch])
                out[y, x, 3] = 255
    return out


def bus_art():
    rect(3, 0, 61, 4, "#e8eef4")
    rect(3, 4, 61, 30, "#c8d0d8")
    for x in range(7, 61, 8):
        rect(x, 12, x + 1, 28, "#aab4c0")
    rect(3, 12, 61, 13, "#9aa6b4")
    rect(6, 15, 58, 26, "#2a7a4a")
    rect(7, 16, 57, 17, "#3a9a5e")
    for px, py in ((14, 21), (30, 20), (46, 21)):
        ellipse(px, py, 2.2, 2, "#f4e6c0")
        put(px - 2, py - 3, "#f4e6c0")
        put(px, py - 4, "#f4e6c0")
        put(px + 2, py - 3, "#f4e6c0")
    outline_rect(5, 14, 59, 27)
    rect(3, 28, 61, 30, "#8a96a4")
    rect(2, 2, 50, 11, "#f6ead0")
    rect(2, 2, 50, 3, "#fff8e8")
    rect(2, 10, 50, 11, "#d8c8a0")
    outline_rect(1, 1, 51, 12)
    outline_rect(2, -1, 62, 31)
    rect(0, 4, 3, 30, "#9aa6b4")
    rect(0, 4, 1, 30, "#b8c4d0")
    outline_rect(-1, 3, 3, 31)
    cx = 62
    rect(cx, 8, cx + 20, 30, "#2f6fb0")
    rect(cx, 8, cx + 20, 10, "#4a8ad0")
    rect(cx + 2, 11, cx + 12, 19, "#9ad0f0")
    rect(cx + 3, 12, cx + 6, 14, "#dff4ff")
    rect(cx + 13, 11, cx + 18, 19, "#7ab4e0")
    outline_rect(cx + 1, 10, cx + 13, 20)
    rect(cx + 14, 21, cx + 18, 22, "#1c3a68")
    rect(cx + 16, 24, cx + 20, 28, "#fff4c0")
    rect(cx, 28, cx + 20, 30, "#1c3a68")
    outline_rect(cx - 1, 7, cx + 21, 31)
    rect(cx + 20, 22, cx + 22, 30, "#5a6a7a")
    outline_rect(cx + 19, 21, cx + 23, 31)
    for wx in (13, 27, cx + 10):
        ellipse(wx, 31, 4.5, 4.5, OUT)
        ellipse(wx, 31, 3.5, 3.5, "#2a2a34")
        ellipse(wx, 31, 1.6, 1.6, "#9aa0ac")


def taxi_art():
    x0, y0 = 1, 1
    rect(x0, y0, x0 + 28, y0 + 3, "#f4ecd8")
    rect(x0, y0 + 3, x0 + 28, y0 + 22, "#e8d8b4")
    for x in range(x0 + 3, x0 + 28, 6):
        rect(x, y0 + 4, x + 1, y0 + 22, "#cdbb94")
    rect(x0 + 4, y0 + 8, x0 + 24, y0 + 17, "#c86a2a")
    outline_rect(x0 + 3, y0 + 7, x0 + 25, y0 + 18)
    box3d(x0 + 10, y0 + 9, 8, 2, 4, "#e8c890", "#b88450")
    rect(x0 + 13, y0 + 9, x0 + 15, y0 + 15, "#8a5a32")
    outline_rect(x0 - 1, y0 - 1, x0 + 29, y0 + 23)
    cx = x0 + 29
    rect(cx, y0 + 6, cx + 13, y0 + 22, "#c83c3c")
    rect(cx, y0 + 6, cx + 13, y0 + 8, "#e05a5a")
    rect(cx + 2, y0 + 9, cx + 9, y0 + 14, "#9ad0f0")
    rect(cx + 3, y0 + 10, cx + 5, y0 + 11, "#dff4ff")
    outline_rect(cx + 1, y0 + 8, cx + 10, y0 + 15)
    rect(cx + 10, y0 + 17, cx + 13, y0 + 20, "#fff4c0")
    outline_rect(cx - 1, y0 + 5, cx + 14, y0 + 23)
    for wx in (x0 + 8, cx + 7):
        ellipse(wx, y0 + 23, 4, 4, OUT)
        ellipse(wx, y0 + 23, 3, 3, "#2a2a34")
        ellipse(wx, y0 + 23, 1.2, 1.2, "#9aa0ac")


def crate_overlay(w, h):
    out = np.zeros((h, w, 4), np.uint8)
    def px(x, y, c):
        if 0 <= x < w and 0 <= y < h:
            out[y, x, :3] = hx(c)
            out[y, x, 3] = 255
    top = h - 10
    for y in range(top, h):
        for x in range(w):
            c = "#b88450" if (y - top) % 3 else "#8a5a32"
            px(x, y, c)
    for i in range(w - 4):
        px(2 + i, top + 2 + int(i * 6 / (w - 4)), "#d8a468")
    for y in range(top - 3, h):
        for x in (0, 1):
            px(x, y, "#d8a468" if x else OUT)
        for x in (w - 2, w - 1):
            px(x, y, "#8a5a32" if x == w - 2 else OUT)
    for x in range(w):
        px(x, top - 1, OUT)
        px(x, top, "#c8945a")
        px(x, h - 1, OUT)
    for y in range(top - 4, top):
        px(0, y, OUT)
        px(w - 1, y, OUT)
    px(1, top - 4, OUT)
    px(w - 2, top - 4, OUT)
    for x in range(w // 2 - 4, w // 2 + 4):
        px(x, top + 4, "#efe6d0")
        px(x, top + 5, "#efe6d0")
    out[..., :3] = np.clip(out[..., :3] * TINT, 0, 255).astype(np.uint8)
    return out


RED_C, BLUE_C, AMBER_C = "#d8343c", "#2f6fe0", "#f0a020"
ITEM = (20, 16)
STAFF = (12, 21)


def sprites(dst):
    os.makedirs(dst, exist_ok=True)
    def animal(name, sp, collar, flip=False):
        a, c = render_sprite(sp, collar)
        svg_write(fit(to_rgba(a, c), *ITEM, flip), f"{dst}/{name}.svg")
    for i, sp in enumerate([S.LION, S.TIGER, S.WOLF, S.CROC, S.BEAR, S.FOX]):
        animal(f"rc_{i}", sp, RED_C)
    for i, sp in enumerate([S.MONKEY, S.PENGUIN, S.PANDA, S.KOALA, S.OWL, S.ELEPHANT]):
        animal(f"cmt_{i}", sp, BLUE_C)
    for i, sp in enumerate([S.GOAT, S.ZEBRA, S.FLAMINGO]):
        animal(f"task_{i}", sp, AMBER_C)
    for i, sp in enumerate(S.VISITORS):
        a, c = render_sprite(sp)
        svg_write(fit(to_rgba(a, c), *ITEM), f"{dst}/walker_{i}.svg")
    for name, sp in (("bartender", S.KEEPER), ("chef", S.VET1), ("promoter", S.RANGER), ("driver", S.DRIVER)):
        a, c = render_sprite(sp)
        svg_write(fit(to_rgba(a, c), *STAFF), f"{dst}/{name}.svg")
    svg_write(capture(bus_art, (0, 0, 86, 38)), f"{dst}/bus.svg")
    svg_write(capture(taxi_art, (0, 0, 46, 30)), f"{dst}/taxi.svg")
    svg_write(crate_overlay(ITEM[0] + 4, ITEM[1] + 4), f"{dst}/crate.svg")
    for name, (rows, pal) in S.PROPS.items():
        svg_write(grid_rgba(rows, pal), f"{dst}/{name}.svg")


def main(outdir):
    scene()
    lit = apply_lighting()
    im = Image.fromarray(lit.astype(np.uint8))
    big = im.resize((W * SCALE, H * SCALE), Image.NEAREST)
    ui(big)
    big.save(f"{outdir}/world-v2.png")
    sprites(f"{outdir}/sprites")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
