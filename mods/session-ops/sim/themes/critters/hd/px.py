import math
import random

import numpy as np
from PIL import ImageFont

W, H = 224, 528
SCALE = 2
OUT = "#1c1420"
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
CHAR, EMIT = 1, 2

img = np.zeros((H, W, 3), float)
kind = np.zeros((H, W), np.uint8)
LABELS = []
LIGHTS = []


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


def put(x, y, c, k=0):
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H:
        img[y, x] = hx(c)
        kind[y, x] = k


def get(x, y):
    x, y = min(W - 1, max(0, int(x))), min(H - 1, max(0, int(y)))
    return tuple(int(v) for v in img[y, x])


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
            put(x, y, shades[min(len(shades) - 1, max(0, int(v * len(shades))))])
            if speck and r.random() < speck_rate:
                put(x, y, r.choice(speck))


def tufts(x0, y0, x1, y1, n, light_, dark, seed=2):
    r = random.Random(seed)
    for _ in range(n):
        x, y = r.randrange(x0, x1), r.randrange(y0, y1)
        put(x, y, light_)
        put(x - 1, y - 1, light_)
        put(x + 1, y - 1, light_)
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


GRASS = ["#2f6a34", "#3a7a3a", "#468a40", "#519846"]
LUSH = ["#3a7e3c", "#468e42", "#529c48", "#5eaa50"]
DIRT = ["#8a6640", "#9a7448", "#a8804e", "#b48c58"]
SAND = ["#c8a868", "#d2b474", "#dcc080", "#e6cc8e"]
WOOD = {"post": "#7a4a28", "postl": "#a8703e", "rail": "#b98048", "raild": "#6a4024", "cap": "#d29a5a"}


def path(x0, y0, x1, y1, seed=4, edges=True):
    textured(x0, y0, x1, y1, DIRT, seed, speck=["#c8a878", "#6e5030", "#d4b688"], speck_rate=0.04)
    if not edges:
        return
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


def post(x, y, h=8):
    rect(x, y - h, x + 2, y, WOOD["post"])
    rect(x, y - h, x + 1, y, WOOD["postl"])
    put(x, y - h, WOOD["cap"])
    put(x + 1, y - h, WOOD["cap"])
    rect(x - 1, y - h + 1, x, y, OUT)
    rect(x + 2, y - h, x + 3, y, OUT)
    rect(x - 1, y - h - 1, x + 3, y - h, OUT)
    put(x + 2, y, shade(get(x + 2, y), 0.6))


def hfence(x0, x1, y, gaps=(), step=8, rail="#f2ece0", raild="#b8aa98"):
    def open_(x):
        return any(a <= x < b for a, b in gaps)
    for x in range(x0, x1):
        if open_(x):
            continue
        for ry in (y - 6, y - 3):
            put(x, ry - 1, OUT)
            put(x, ry, rail)
            put(x, ry + 1, raild)
        put(x, y + 1, shade(get(x, y + 1), 0.65))
    xs = list(range(x0, x1 - 1, step)) + [x1 - 2]
    for a, b in gaps:
        xs += [a - 2, b]
    for x in sorted(set(xs)):
        if not open_(x) and not open_(x + 1):
            wpost(x, y)


def wpost(x, y, h=8):
    rect(x, y - h, x + 2, y, "#d8cfc0")
    rect(x, y - h, x + 1, y, "#fffaf0")
    rect(x - 1, y - h + 1, x, y, OUT)
    rect(x + 2, y - h, x + 3, y, OUT)
    rect(x - 1, y - h - 1, x + 3, y - h, OUT)
    put(x + 2, y, shade(get(x + 2, y), 0.6))


def vfence(x, y0, y1, gaps=(), step=8, rail="#f2ece0", raild="#b8aa98"):
    def open_(y):
        return any(a <= y < b for a, b in gaps)
    for y in range(y0 - 6, y1 - 3):
        if open_(y + 6):
            continue
        put(x - 1, y, OUT)
        put(x, y, rail)
        put(x + 1, y, raild)
        put(x + 2, y, OUT)
        put(x + 3, y + 2, shade(get(x + 3, y + 2), 0.7))
    ys = list(range(y0, y1, step)) + [y1]
    for a, b in gaps:
        ys += [a - 1, b + 6]
    for y in sorted(set(ys)):
        if not open_(y) and y <= y1:
            wpost(x, y)


def gatepost(x, y, lamp=False, col="#6a3e22", hi="#9a6436", cap="#d29a5a"):
    rect(x - 1, y - 12, x + 3, y, col)
    rect(x - 1, y - 12, x, y, hi)
    outline_rect(x - 2, y - 13, x + 4, y + 1)
    outline_rect(x - 3, y - 15, x + 5, y - 11)
    rect(x - 2, y - 14, x + 4, y - 12, cap)
    if lamp:
        outline_rect(x - 2, y - 20, x + 4, y - 14)
        rect(x - 1, y - 19, x + 3, y - 15, "#ffe6a0", EMIT)
        light(x + 1, y - 17, 22, s=0.8)


def box3d(x, y, w, d, h, top, front, line=OUT):
    rect(x, y, x + w, y + d, top)
    rect(x, y + d, x + w, y + d + h, front)
    rect(x, y + d, x + w, y + d + 1, shade(front, 1.15))
    outline_rect(x - 1, y - 1, x + w + 1, y + d + h + 1, line)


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


def lamppost(x, by, h=18, s=1.0):
    shadow(x + 2, by, 3, 1.5, 0.6)
    rect(x, by - h, x + 2, by, "#3a3446")
    rect(x, by - h, x + 1, by, "#5a5468")
    rect(x - 1, by - 2, x + 3, by, "#3a3446")
    outline_rect(x - 3, by - h - 6, x + 5, by - h + 1)
    rect(x - 2, by - h - 5, x + 4, by - h, "#ffe9a8", EMIT)
    rect(x - 1, by - h - 4, x + 3, by - h - 1, "#fff8dc", EMIT)
    rect(x - 3, by - h - 8, x + 5, by - h - 6, "#3a3446")
    rect(x - 2, by - h - 9, x + 4, by - h - 8, "#3a3446")
    light(x + 1, by - h + 4, 40, s=s)


def signboard(x0, y0, x1, y1, legs=True, color="#8a5a32"):
    if legs:
        for lx in (x0 + 3, x1 - 5):
            rect(lx, y1, lx + 2, y1 + 5, "#5a3a20")
            outline_rect(lx - 1, y1, lx + 3, y1 + 6)
    rect(x0, y0, x1, y1, color)
    rect(x0 + 1, y0 + 1, x1 - 1, y0 + 2, shade(color, 1.3))
    rect(x0 + 1, y1 - 2, x1 - 1, y1 - 1, shade(color, 0.75))
    outline_rect(x0 - 1, y0 - 1, x1 + 1, y1 + 1)


def light(x, y, r, color=(1.0, 0.78, 0.45), s=1.0):
    LIGHTS.append((x, y, r, color, s))


def label(text, cx, cy, size=9, color="#fff1c8", font_="title", stroke=None):
    LABELS.append((text, cx, cy, size, color, font_, stroke))


def apply_lighting(amb=(0.48, 0.54, 0.80)):
    ys, xs = np.mgrid[0:H, 0:W]
    lightmap = np.zeros((H, W, 3))
    for (lx, ly, r, col, s) in LIGHTS:
        d = np.sqrt(((xs - lx) / r) ** 2 + ((ys - ly) / (r * 0.8)) ** 2)
        f = np.clip(1 - d, 0, 1) ** 1.4 * s
        lightmap += f[..., None] * np.array(col)[None, None, :]
    total = np.array(amb) + lightmap * 0.85
    q = 0.08
    dith = (BAYER[ys % 4, xs % 4] - 0.5)[..., None] * q
    total = np.floor((total + dith) / q + 0.5) * q
    total = np.minimum(total, 1.12)
    out = img.copy()
    world = kind == 0
    out[world] = img[world] * total[world]
    return np.clip(out, 0, 255)


FONTS = {
    "title": ("/System/Library/Fonts/Avenir Next.ttc", 2),
    "small": ("/System/Library/Fonts/Avenir Next Condensed.ttc", 2),
}


def font(kind_, size):
    p, idx = FONTS[kind_]
    try:
        return ImageFont.truetype(p, size, index=idx)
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


def draw_labels(d):
    for (text, cx, cy, size, color, fk, stroke) in LABELS:
        text_center(d, cx * SCALE + 0.5, cy * SCALE, text, font(fk, int(size * 1.5)), hx(color), hx(stroke) if stroke else None)
