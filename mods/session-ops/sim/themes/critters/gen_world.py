import math
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_lib"))
from pixel import Canvas, hexrgb, mix

OUT = sys.argv[1]
W, H = 112, 264
rng = random.Random(11)

GRASS = ["#1d3d22", "#21452a", "#1a3820", "#234a2a"]
LUSH = ["#245a2e", "#2a6434", "#20522a"]
TALL = ["#2e6a2a", "#3a7e30", "#285e26"]
DIRT, DIRT2 = "#6a5236", "#5a4430"
WALL, WALL_D, WALL_L = "#d8d0c0", "#9a9284", "#f4eee2"
ROOF = "#3a8a7a"
INK = "#141018"


def grass(c, x0, y0, x1, y1, pal=GRASS, speck="#3a6a3a"):
    for y in range(y0, y1):
        for x in range(x0, x1):
            c.set(x, y, rng.choice(pal))
    for _ in range(max(1, (x1 - x0) * (y1 - y0) // 40)):
        c.set(rng.randrange(x0, x1), rng.randrange(y0, y1), speck)


def tall_grass(c, x0, y0, x1, y1):
    for y in range(y0, y1):
        for x in range(x0, x1):
            c.set(x, y, rng.choice(TALL))
    for y in range(y0, y1, 3):
        for x in range(x0 + (y // 3) % 2, x1, 2):
            c.set(x, y, "#5aa040")
            c.set(x, y + 1, "#3e862e")
            c.set(x, y + 2, "#1e4a1c")


def dirt(c, x0, y0, x1, y1, a=DIRT, b=DIRT2):
    for y in range(y0, y1):
        for x in range(x0, x1):
            c.set(x, y, a if rng.random() < 0.7 else b)
    for _ in range(max(1, (x1 - x0) * (y1 - y0) // 60)):
        c.set(rng.randrange(x0, x1), rng.randrange(y0, y1), "#8a7050")


def shadow(c, x, y, w, h, t=0.45):
    c.shade(x + 2, y + 2, w, h, "#000000", t)


def disc(c, cx, cy, r, col, edge=None):
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            d = dx * dx + dy * dy
            if d <= r * r:
                c.set(cx + dx, cy + dy, edge if edge and d > (r - 1) * (r - 1) else col)


def tree(c, cx, cy, r, col="#2a6a32"):
    shadow(c, cx - r, cy - r, 2 * r, 2 * r, 0.35)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + rng.randrange(0, r + 1):
                c.set(cx + dx, cy + dy, mix(hexrgb(col), hexrgb("#0c1e10"), 0.45) if dx + dy > r // 2 else col)
    for _ in range(r * 2):
        c.set(cx + rng.randrange(-r + 1, r), cy + rng.randrange(-r + 1, 0), "#4a9a4a")


def fence_box(c, x0, y0, x1, y1, gate, post="#f0e8d8", rail="#b8ae9a"):
    g0, g1 = gate
    for x in range(x0, x1 + 1):
        if not g0 <= x <= g1:
            c.set(x, y0 + 1, rail)
            if (x - x0) % 3 == 0:
                c.rect(x, y0, 1, 3, post)
        c.set(x, y1 - 1, rail)
        if (x - x0) % 3 == 0:
            c.rect(x, y1 - 2, 1, 3, post)
    for y in range(y0, y1 + 1):
        for x in (x0 + 1, x1 - 1):
            c.set(x, y, rail)
            if (y - y0) % 3 == 0:
                c.rect(x - 1, y, 3, 1, post)
    for gx in (g0 - 1, g1 + 1):
        c.rect(gx - 1, y0 - 1, 2, 4, "#e0a030")


def hedge_box(c, x0, y0, x1, y1, gate):
    g0, g1 = gate
    for x in range(x0, x1 + 1):
        for y in (y0, y0 + 1, y0 + 2):
            if not g0 <= x <= g1:
                c.set(x, y, rng.choice(["#2e7a3a", "#3a8a44", "#246a30"]))
        for y in (y1 - 2, y1 - 1, y1):
            c.set(x, y, rng.choice(["#2e7a3a", "#3a8a44", "#246a30"]))
    for y in range(y0, y1 + 1):
        for x in (x0, x0 + 1, x0 + 2, x1 - 2, x1 - 1, x1):
            c.set(x, y, rng.choice(["#2e7a3a", "#3a8a44", "#246a30"]))
    for _ in range(30):
        x = rng.randrange(x0, x1)
        c.set(x, rng.choice([y0, y1 - 1]), rng.choice(["#ff9ac0", "#ffe070", "#ffffff"]))
    for gx in (g0 - 1, g1 + 1):
        c.rect(gx - 1, y0 - 2, 2, 5, "#8a6a3a")
        c.set(gx - 1, y0 - 2, "#e0a030")


def tile(c, x0, y0, x1, y1, a, b, n=4):
    for y in range(y0, y1):
        for x in range(x0, x1):
            c.set(x, y, a if (x // n + y // n) % 2 == 0 else b)


def label(c, x, y, s, col="#fff2c8", sh="#14101a"):
    c.text(x, y, s, col, shadow=sh)


def route(c):
    grass(c, 0, 0, W, 23)
    dirt(c, 0, 9, W, 18, "#8a7048", "#7a6240")
    for x in range(0, W):
        c.set(x, 8, "#5a4a30")
        c.set(x, 18, "#5a4a30")
    tall_grass(c, 0, 0, 46, 8)
    tall_grass(c, 70, 0, W, 9)
    tall_grass(c, 86, 15, W, 23)
    tall_grass(c, 0, 18, 18, 23)
    for x, y in ((50, 3), (62, 2)):
        c.rect(x, y, 2, 2, "#ffe070")
        c.set(x + 1, y + 1, "#e08a30")
    c.rect(66, 2, 1, 6, "#6a4a2a")
    c.rect(64, 1, 5, 3, "#c8a060")
    c.set(65, 2, "#6a4a2a")
    c.set(67, 2, "#6a4a2a")


def building(c):
    shadow(c, 0, 22, W, 59, 0.4)
    tile(c, 7, 27, 46, 77, "#cfeee2", "#bfe2d4")
    tile(c, 50, 27, 106, 77, "#efe4cc", "#e4d6ba")
    c.rect(0, 22, W, 5, WALL)
    c.rect(0, 22, W, 1, WALL_L)
    c.rect(0, 26, W, 1, WALL_D)
    c.rect(0, 22, 7, 59, WALL)
    c.rect(106, 22, 6, 59, WALL)
    c.rect(0, 77, W, 4, WALL)
    c.rect(0, 80, W, 1, WALL_D)
    c.rect(46, 22, 4, 59, WALL)
    c.rect(47, 23, 2, 57, WALL_D)
    for x in range(0, W, 6):
        c.set(x, 24, ROOF)
    c.rect(52, 22, 11, 5, "#8a7a62")
    c.rect(53, 27, 9, 3, "#5aa08a")
    c.rect(53, 28, 9, 1, "#7ac0a8")
    c.rect(66, 19, 39, 7, "#2a6a5a")
    c.rect(66, 19, 39, 1, "#5ab09a")
    label(c, 68, 20, "HEALING", "#f4ffe8")
    c.rect(97, 20, 1, 1, "#8be05a")
    leaf(c, 99, 20)
    c.rect(46, 53, 4, 11, "#e4d6ba")
    c.rect(20, 77, 11, 4, "#bfe2d4")
    c.rect(70, 77, 13, 4, "#e4d6ba")
    c.rect(71, 80, 11, 2, "#8a7a62")
    c.rect(21, 80, 9, 2, "#8a7a62")

    for i, (px, py) in enumerate(((8, 28), (20, 28), (32, 28))):
        shadow(c, px, py, 12, 10, 0.3)
        c.rect(px, py, 12, 10, "#7a8a94")
        c.rect(px + 1, py + 1, 10, 8, "#e8f4f8")
        c.rect(px + 1, py + 1, 10, 1, "#ffffff")
        c.rect(px + 2, py + 2, 8, 6, "#9ae8f0")
        c.rect(px + 2, py + 2, 3, 1, "#e0ffff")
        c.glow(px + 6, py + 5, 7, "#7affe8", 0.35)
        c.rect(px + 3, py + 11, 6, 3, "#4a5a64")
        c.rect(px + 4, py + 12, 2, 1, "#30d158" if i != 1 else "#ffcc33")
        c.rect(px + 7, py + 12, 1, 1, "#7affe8")
    for k in range(3):
        c.rect(8 + k * 6, 70, 5, 4, "#4a5a64")
        c.rect(9 + k * 6, 71, 3, 2, "#7affe8")
    c.rect(39, 58, 6, 16, "#d0dce0")
    for y in range(59, 73, 3):
        c.rect(40, y, 4, 2, rng.choice(["#e86a6a", "#6ab0e8", "#e8d06a", "#8be05a"]))
    label(c, 8, 64, "RECOVERY", "#2a6a5a", sh="#ffffff")

    c.rect(64, 35, 40, 5, "#a86a3a")
    c.rect(64, 35, 40, 1, "#d89a5a")
    c.rect(64, 39, 40, 1, "#6a4020")
    c.rect(66, 36, 8, 2, "#f4f0e8")
    c.rect(98, 36, 4, 2, "#5aa08a")
    for x, y, col in ((56, 29, "#6a4a2a"), (100, 66, "#6a4a2a"), (52, 70, "#6a4a2a")):
        c.rect(x, y + 3, 4, 3, "#b86a3a")
        disc(c, x + 2, y + 2, 2, "#3a9a44")
        c.set(x + 2, y + 1, "#ff9ac0")
    c.rect(64, 27, 4, 7, "#8a8a96")
    for y in range(28, 34, 2):
        c.rect(65, y, 2, 1, "#c8c8d0")
    c.rect(100, 27, 5, 6, "#6a4a2a")
    for y in range(28, 33, 2):
        c.rect(101, y, 3, 1, rng.choice(["#e86a6a", "#6ab0e8", "#e8d06a"]))
    for sx in (66, 78, 90):
        for sy, col in ((41, "#6ab0e8"), (52, "#e8a06a")):
            c.rect(sx - 1, sy + 1, 12, 7, mix(hexrgb(col), hexrgb("#000000"), 0.15))
            c.rect(sx, sy + 2, 10, 5, col)
            c.rect(sx + 1, sy + 3, 8, 3, mix(hexrgb(col), hexrgb("#ffffff"), 0.35))
    c.glow(84, 32, 18, "#fff0c0", 0.18)


def leaf(c, x, y):
    c.bitmap(x, y, [".gg", "ggg", "g.."], {"g": "#8be05a"})


def plaza(c):
    dirt(c, 0, 81, W, 92, "#9a8a6a", "#8a7a5a")
    for x in range(0, W, 5):
        c.set(x, 86, "#7a6a4a")
    dirt(c, 0, 148, W, 160, "#9a8a6a", "#8a7a5a")
    dirt(c, 51, 92, 62, 148, "#9a8a6a", "#8a7a5a")
    dirt(c, 56, 160, W, 198, "#7a8a6a", "#6a7a5a")
    c.rect(1, 83, 1, 7, "#6a4a2a")
    c.rect(0, 82, 9, 3, "#c8a060")


def play_yard(c):
    x0, y0, x1, y1 = 4, 92, 50, 148
    grass(c, x0, y0, x1, y1, LUSH, "#4a8a3a")
    for _ in range(80):
        c.set(rng.randrange(x0 + 3, x1 - 3), rng.randrange(y0 + 3, y1 - 3), "#c8b878")
    fence_box(c, x0, y0, x1, y1, (24, 34))
    shadow(c, 10, 100, 16, 14, 0.35)
    c.rect(10, 100, 16, 14, "#3a7ac0")
    c.rect(11, 101, 14, 12, "#2a5a9a")
    for y in range(102, 112):
        for x in range(12, 24):
            if rng.random() < 0.8:
                c.set(x, y, rng.choice(["#ff5a5a", "#ffd23a", "#5ad0ff", "#8be05a", "#ff9ac0", "#ffffff"]))
    for x0l, y0l, x1l, y1l in ((34, 104, 44, 108), (12, 128, 22, 132)):
        shadow(c, x0l, y0l, x1l - x0l + 1, y1l - y0l + 1, 0.35)
        c.rect(x0l, y0l, x1l - x0l + 1, y1l - y0l + 1, "#8a5a2a")
        c.rect(x0l, y0l, x1l - x0l + 1, 1, "#b07a3a")
        for x in range(x0l + 2, x1l, 4):
            c.set(x, y0l + 2, "#5a3a18")
        c.rect(x1l, y0l, 1, y1l - y0l + 1, "#d8b070")
        c.set(x1l, (y0l + y1l) // 2, "#8a5a2a")
    for bx, by, col in ((32, 116, "#ff5a5a"), (42, 128, "#ffd23a"), (26, 132, "#5ad0ff"), (40, 112, "#8be05a")):
        c.rect(bx, by, 2, 2, col)
        c.set(bx, by, "#ffffff")
    for k, col in enumerate(("#e86a6a", "#6ab0e8", "#e8d06a")):
        c.rect(30 + k * 3, 138, 3, 3, col)
        c.set(30 + k * 3, 138, "#ffffff")
    c.rect(40, 96, 6, 2, "#e0a030")
    c.rect(41, 98, 3, 3, "#c06a20")
    label(c, 8, 141, "PLAY YARD")


def training_field(c):
    x0, y0, x1, y1 = 62, 92, 108, 148
    for y in range(y0, y1):
        for x in range(x0, x1):
            c.set(x, y, "#2a6a34" if (y // 4) % 2 else "#317a3c")
    for y in range(y0 + 4, y1 - 3):
        c.set(x0 + 4, y, "#c8e0c8")
        c.set(x1 - 4, y, "#c8e0c8")
    for x in range(x0 + 4, x1 - 3):
        c.set(x, y0 + 4, "#c8e0c8")
        c.set(x, y1 - 4, "#c8e0c8")
    for a in range(0, 360, 6):
        c.set(round(85 + 12 * math.cos(math.radians(a))), round(115 + 9 * math.sin(math.radians(a))), "#f0f8f0")
    for y in range(108, 123):
        c.set(85, y, "#e0f0e0")
    for x0d, y0d, x1d, y1d in ((96, 100, 100, 104), (67, 136, 71, 140)):
        shadow(c, x0d, y0d, 5, 5, 0.4)
        c.rect(x0d, y0d, 5, 5, "#c8a050")
        c.rect(x0d + 1, y0d + 1, 3, 3, "#e8c870")
        c.set(x0d + 2, y0d + 2, "#e04040")
    fence_box(c, x0, y0, x1, y1, (76, 86), post="#ffe6a0", rail="#c89a4a")
    label(c, 76, 141, "TRAINING", "#f4ffe8")


def sanctuary(c):
    x0, y0, x1, y1 = 4, 160, 54, 198
    grass(c, x0, y0, x1, y1, LUSH, "#5aaa4a")
    for _ in range(70):
        c.set(rng.randrange(x0 + 3, x1 - 3), rng.randrange(y0 + 3, y1 - 3), rng.choice(["#ff9ac0", "#ffe070", "#ffffff", "#c0a0ff"]))
    hedge_box(c, x0, y0, x1, y1, (24, 34))
    for dy in range(0, 13):
        for dx in range(0, 12):
            ex, ey = (dx - 5.5) / 6, (dy - 6) / 6.5
            if ex * ex + ey * ey <= 1:
                c.set(38 + dx, 180 + dy, "#2a6aa0" if ex * ex + ey * ey > 0.55 else "#3a8ac8")
    c.rect(41, 184, 3, 1, "#a0dcff")
    c.rect(44, 188, 3, 2, "#3a9a4a")
    tree(c, 12, 190, 4, "#2e7a3a")
    for nx, ny in ((30, 166), (16, 172)):
        c.rect(nx, ny, 5, 3, "#a87a40")
        c.rect(nx + 1, ny + 1, 3, 1, "#d8b070")
    c.rect(6, 154, 37, 7, "#2a6a3a")
    label(c, 8, 155, "SANCTUARY", "#f4ffe8", sh="#0a2010")


def pad(c):
    cx, cy, r = 82, 176, 12
    shadow(c, cx - r, cy - r, 2 * r, 2 * r, 0.3)
    disc(c, cx, cy, r, "#8a8a92", "#5a5a64")
    disc(c, cx, cy, r - 3, "#a8a8b0", "#e0a030")
    for a in range(0, 360, 45):
        c.set(round(cx + (r - 1.5) * math.cos(math.radians(a))), round(cy + (r - 1.5) * math.sin(math.radians(a))), "#ffe070")
    disc(c, cx, cy, 2, "#e0a030")
    x0, y0, x1, y1 = 98, 160, 108, 170
    shadow(c, x0, y0, 11, 11, 0.4)
    c.rect(x0, y0, 11, 11, "#a85a3a")
    for y in range(y0, y1 + 1, 2):
        c.rect(x0, y, 11, 1, "#c8704a")
    c.rect(x0 + 3, y1 - 2, 5, 3, "#3a2410")
    c.rect(104, 172, 1, 8, "#8a8a96")
    c.rect(105, 172, 4, 2, "#ff6a3a")
    c.rect(109, 173, 2, 1, "#ffffff")
    for k in range(3):
        c.rect(60 + k * 4, 192, 3, 3, "#c8a060")
        c.set(60 + k * 4, 192, "#e8c890")
    label(c, 58, 163, "SKY", "#fff2c8")
    label(c, 58, 169, "POST", "#fff2c8")


def water(c):
    for y in range(198, 212):
        for x in range(W):
            c.set(x, y, "#c8b078" if rng.random() < 0.8 else "#b8a068")
    for x in range(W):
        c.set(x, 211, "#e8e0c8")
    for y in range(212, H):
        for x in range(W):
            t = (y - 212) / (H - 212)
            c.set(x, y, mix(hexrgb("#2a7ab0"), hexrgb("#16406a"), t))
    for _ in range(70):
        x, y = rng.randrange(0, W - 3), rng.randrange(214, H)
        c.rect(x, y, 3, 1, "#6ab8e0")
    for rx in range(2, 60, 7):
        c.rect(rx, 205, 1, 4, "#4a8a3a")
        c.set(rx, 204, "#a07a40")
    island = [(96, 250, 16, 14)]
    for ix, iy, iw, ih in island:
        for dy in range(ih):
            for dx in range(iw):
                ex, ey = (dx - iw / 2) / (iw / 2), (dy - ih / 2) / (ih / 2)
                if ex * ex + ey * ey <= 1:
                    c.set(ix + dx, iy + dy, "#d8c890" if ex * ex + ey * ey > 0.6 else "#3a8a44")
        c.rect(ix + 7, iy + 2, 2, 7, "#f0f0f0")
        c.rect(ix + 7, iy + 4, 2, 1, "#e04040")
        c.rect(ix + 9, iy + 2, 3, 2, "#ffd23a")
        c.glow(ix + 8, iy + 3, 6, "#fff0a0", 0.35)
    label(c, 70, 243, "LEAGUE", "#fff2c8", sh="#0a2040")
    c.rect(84, 249, 8, 1, "#fff2c8")
    c.rect(90, 248, 1, 3, "#fff2c8")


def pier(c):
    x0, y0, x1, y1 = 70, 196, 102, 222
    shadow(c, x0, y0, x1 - x0 + 1, y1 - y0 + 1, 0.35)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c.set(x, y, "#9a6a3a" if (y - y0) % 3 else "#6a4420")
    for x in (x0, x1):
        for y in range(y0 + 2, y1 + 1, 6):
            c.rect(x - 1, y, 2, 2, "#3a2410")
    c.rect(x0, y1, x1 - x0 + 1, 1, "#e0b020")
    for bx in (x0 + 2, x1 - 3):
        c.rect(bx, y1 - 2, 2, 2, "#2a2a30")
    c.rect(103, 196, 1, 10, "#6a4420")
    c.rect(104, 196, 6, 3, "#3a8ac8")
    c.rect(105, 197, 4, 1, "#ffffff")


def fireflies(c):
    for _ in range(14):
        c.set(rng.randrange(0, W), rng.randrange(84, 198), "#e8ff9a")


def background():
    c = Canvas(W, H, "#0e1a10")
    route(c)
    building(c)
    plaza(c)
    play_yard(c)
    training_field(c)
    sanctuary(c)
    pad(c)
    water(c)
    pier(c)
    fireflies(c)
    return c


def svg(rows, palette, path):
    h, w = len(rows), max(len(r) for r in rows)
    rects = []
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in palette:
                rects.append(f'<rect x="{x}" y="{y}" width="1" height="1" fill="{palette[ch]}"/>')
    with open(path, "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" shape-rendering="crispEdges">{"".join(rects)}</svg>')


def sprites():
    S = f"{OUT}/sprites"
    for old in ("cigarette", "car_blue", "car_white", "lookout"):
        if os.path.exists(f"{S}/{old}.svg"):
            os.remove(f"{S}/{old}.svg")
    svg([
        "..OOOOOO..",
        ".OhhllhhO.",
        "OhhhsshhhO",
        "OcchhhhccO",
        "OcgggggccO",
        "OsgglgggsO",
        ".OOOOOOOO.",
    ], {"O": INK, "h": "#a0522d", "l": "#8be05a", "s": "#f0c8a0", "c": "#f4f0e2", "g": "#3fae6a"}, f"{S}/bartender.svg")
    svg([
        "..OOOOOO..",
        ".OccccccO.",
        "OcccwccvvO",
        "OosbbbbsoO",
        "OoobbbbooO",
        "OyoobbooyO",
        ".OOOOOOOO.",
    ], {"O": INK, "c": "#2a8a9a", "w": "#ffffff", "v": "#1a5a6a", "s": "#f0c8a0", "o": "#e07a20", "b": "#8a5a2a", "y": "#ffe14a"}, f"{S}/promoter.svg")
    svg([
        "..OOOOOO..",
        ".OwwwwwwO.",
        "OgwgwwgwgO",
        "OmmmmmmmmO",
        "OrrrmmrrrO",
        "OrrsrrsrrO",
        ".OOOOOOOO.",
    ], {"O": INK, "w": "#8a5a2a", "g": "#7affe8", "m": "#3a8ac8", "r": "#c8403a", "s": "#f0c8a0"}, f"{S}/driver.svg")
    svg([
        "....OOOOOO....",
        "..OOmmyymmOO..",
        ".OmmmyyyymmmO.",
        ".OmmmyyyymmmO.",
        "OmmmmyyyymmmmO",
        "OmmmmyyyymmmmO",
        "OMmmmyyyymmmMO",
        "OMMmmyyyymmMMO",
        ".OMMmyyyymMMO.",
        ".OMMMyyyyMMMO.",
        "..OMMyyyyMMO..",
        "...OOyyyyOO...",
        "....OOOOOO....",
        "....r....r....",
        ".....r..r.....",
        ".....r..r.....",
        "....OOOOOO....",
        "....OwbwbO....",
        "....ObwbwO....",
        "....OOOOOO....",
    ], {"O": INK, "m": "#5ad0b0", "M": "#3aa088", "y": "#ffd23a", "r": "#c8b890", "w": "#c89a5a", "b": "#8a5a2a"}, f"{S}/taxi.svg")
    svg([
        "..OOOOOOOOOOOOOOOOOOOOOOOOOOOOO.....",
        ".ORRRRRRRRRRRRRRRRRRRRRRRRRRRRROO...",
        "ORwwwwwwwwwwwwwwwwwwwwwwwOOOOOwwRO..",
        "ORwcccccccccccccccccccccOkgkgkOwwRO.",
        "ORwcccccccccccccccccccccOkkkkkOwwwRO",
        "ORwcccccccccccccccccccccOkgkgkOwwwwO",
        "ORwcccccccccccccccccccccOkkkkkOwwwwO",
        "ORwcccccccccccccccccccccOkgkgkOwwwRO",
        "ORwcccccccccccccccccccccOkkkkkOwwRO.",
        "ORwwwwwwwwwwwwwwwwwwwwwwwOOOOOwwRO..",
        ".ONNNNNNNNNNNNNNNNNNNNNNNNNNNNNNO...",
        "..OOOOOOOOOOOOOOOOOOOOOOOOOOOOO.....",
    ], {"O": INK, "w": "#f4f4f0", "c": "#e8d8a8", "k": "#2a6a5a", "g": "#9ae8f0", "N": "#1a3a6a", "R": "#c8403a"}, f"{S}/bus.svg")
    svg([
        ".OOOOOOOOOO.",
        "Owbwbwbwbwbw",
        "Ob........wO",
        "Ow........bO",
        "Ob........wO",
        "Ow........bO",
        "ObwbwbwbwbwO",
        "OwbwbwbwbwbO",
        ".OOOOOOOOOO.",
    ], {"O": "#5a3a18", "w": "#d8a860", "b": "#a87a40"}, f"{S}/crate.svg")
    svg([
        ".OlO.",
        "OtytO",
        "OtytO",
        "OtytO",
        ".OOO.",
    ], {"O": INK, "l": "#8be05a", "t": "#3ab0a0", "y": "#ffd23a"}, f"{S}/capsule.svg")
    svg([
        "O.O..",
        "OOO..",
        ".OgO.",
        "..OgO",
        "...OO",
    ], {"O": "#8a8a96", "g": "#c8c8d0"}, f"{S}/wrench.svg")


os.makedirs(f"{OUT}/sprites", exist_ok=True)
bg = background()
bg.save_ppm(f"{OUT}/world.ppm")
subprocess.run(["magick", f"{OUT}/world.ppm", "-filter", "point", "-resize", "400%", f"{OUT}/world.png"], check=True)
os.remove(f"{OUT}/world.ppm")
sprites()
print("ok")
