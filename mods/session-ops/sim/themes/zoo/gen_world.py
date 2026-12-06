import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_lib"))
from pixel import Canvas, hexrgb, mix

OUT = sys.argv[1]
W, H = 112, 264
rng = random.Random(7)

GRASS = ["#16301c", "#1a3820", "#143018", "#1c3a22"]
DIRT, DIRT2 = "#4a3a26", "#3e3020"
WOOD, WOOD_D, WOOD_L = "#6a4424", "#4a2e16", "#8a5c30"
FENCE = "#8a6a3a"
OUT_L = "#120e0a"


def grass(c, x0, y0, x1, y1, lush=False):
    for y in range(y0, y1):
        for x in range(x0, x1):
            c.set(x, y, rng.choice(GRASS) if not lush else rng.choice(["#1c4426", "#205028", "#1a4022"]))
    for _ in range((x1 - x0) * (y1 - y0) // 40):
        c.set(rng.randrange(x0, x1), rng.randrange(y0, y1), "#2c5a30" if not lush else "#3a7038")


def dirt(c, x0, y0, x1, y1, a=DIRT, b=DIRT2):
    for y in range(y0, y1):
        for x in range(x0, x1):
            c.set(x, y, a if rng.random() < 0.7 else b)
    for _ in range((x1 - x0) * (y1 - y0) // 60):
        c.set(rng.randrange(x0, x1), rng.randrange(y0, y1), "#6a5636")


def hfence(c, x0, x1, y):
    for x in range(x0, x1 + 1):
        c.set(x, y, FENCE)
        c.set(x, y + 1, "#5a4424")
        if (x - x0) % 4 == 0:
            c.set(x, y - 1, "#b08a50")
            c.set(x, y, "#b08a50")


def vfence(c, x, y0, y1):
    for y in range(y0, y1 + 1):
        c.set(x, y, FENCE)
        c.set(x + 1, y, "#5a4424")
        if (y - y0) % 4 == 0:
            c.set(x, y, "#b08a50")


def fence_box(c, x0, y0, x1, y1, gaps=()):
    for x in range(x0, x1 + 1):
        if not any(a <= x <= b and side == "top" for side, a, b in gaps):
            c.set(x, y0, FENCE)
            c.set(x, y0 + 1, "#5a4424")
        if not any(a <= x <= b and side == "bottom" for side, a, b in gaps):
            c.set(x, y1 - 1, FENCE)
            c.set(x, y1, "#5a4424")
        if (x - x0) % 4 == 0:
            if not any(a <= x <= b and side == "top" for side, a, b in gaps):
                c.set(x, y0, "#c09a5a")
            if not any(a <= x <= b and side == "bottom" for side, a, b in gaps):
                c.set(x, y1 - 1, "#c09a5a")
    for y in range(y0, y1 + 1):
        if not any(a <= y <= b and side == "left" for side, a, b in gaps):
            c.set(x0, y, FENCE)
            c.set(x0 + 1, y, "#5a4424")
        if not any(a <= y <= b and side == "right" for side, a, b in gaps):
            c.set(x1 - 1, y, FENCE)
            c.set(x1, y, "#5a4424")
        if (y - y0) % 4 == 0:
            if not any(a <= y <= b and side == "left" for side, a, b in gaps):
                c.set(x0, y, "#c09a5a")
            if not any(a <= y <= b and side == "right" for side, a, b in gaps):
                c.set(x1 - 1, y, "#c09a5a")


def shadow(c, x, y, w, h, t=0.45):
    c.shade(x + 2, y + 2, w, h, "#000000", t)


def tree(c, cx, cy, r, col="#1e5a2a"):
    shadow(c, cx - r, cy - r, 2 * r, 2 * r, 0.35)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + rng.randrange(0, r + 1):
                c.set(cx + dx, cy + dy, mix(hexrgb(col), hexrgb("#0a1a0c"), max(0, (dx + dy) / (3 * r))) if (dx + dy) > 0 else col)
    for _ in range(r * 2):
        c.set(cx + rng.randrange(-r + 1, r), cy + rng.randrange(-r + 1, r), "#3a8a40")


def background():
    c = Canvas(W, H, "#0e1a10")
    grass(c, 0, 0, W, 214)

    for x in range(0, W):
        for y in range(0, 12):
            c.set(x, y, rng.choice(["#0e2a14", "#123418", "#0a2210"]))
        if rng.random() < 0.2:
            c.set(x, rng.randrange(0, 11), rng.choice(["#e06a8a", "#e0d06a", "#ffffff"]))
    c.rect(30, 1, 52, 10, "#3a2412")
    c.rect(31, 2, 50, 8, "#5a3a1c")
    c.rect(30, 1, 52, 1, "#8a5c30")
    c.text(35, 3, "THE ZOO", "#ffe08a", shadow="#2a1606")
    for px in (29, 82):
        c.rect(px, 0, 2, 12, "#2a1a0a")

    dirt(c, 0, 60, W, 69)
    dirt(c, 57, 46, 64, 214)
    dirt(c, 27, 46, 38, 60)
    dirt(c, 81, 58, 90, 60)
    dirt(c, 64, 76, 66, 86)
    for y in range(60, 69):
        c.set(rng.randrange(0, W), y, "#2c2418")

    shadow(c, 4, 12, 55, 35)
    c.rect(4, 12, 55, 35, "#c8d0d8")
    c.rect(8, 17, 47, 26, "#8aa0b0")
    for y in range(17, 43):
        for x in range(8, 55):
            if (x // 4 + y // 4) % 2 == 0:
                c.set(x, y, "#9ab0c0")
    c.rect(4, 12, 55, 2, "#e8eef4")
    c.rect(27, 43, 11, 4, "#9ab0c0")
    for tx, ty in ((10, 20), (26, 20), (42, 20)):
        shadow(c, tx, ty, 11, 7, 0.3)
        c.rect(tx, ty, 11, 7, "#d8dce0")
        c.rect(tx + 1, ty + 1, 9, 5, "#3a9a6a")
        c.rect(tx + 1, ty + 1, 9, 1, "#5aba8a")
        c.rect(tx + 2, ty + 7, 1, 1, "#6a7078")
        c.rect(tx + 8, ty + 7, 1, 1, "#6a7078")
    c.rect(46, 34, 7, 8, "#d0d8e0")
    c.rect(47, 35, 5, 2, "#e04040")
    c.rect(48, 34, 3, 4, "#e04040")
    for i in range(4):
        c.rect(10 + i * 4, 38, 2, 3, ["#e0e0e0", "#4ab0e0", "#e0c040", "#e06060"][i])
    c.rect(29, 11, 7, 5, "#ffffff")
    c.rect(31, 12, 3, 3, "#e02a2a")
    c.rect(30, 13, 5, 1, "#e02a2a")
    c.glow(32, 13, 8, "#ff6a6a", 0.35)
    c.glow(30, 30, 20, "#cfe8ff", 0.18)

    shadow(c, 66, 12, 41, 19)
    for y in range(12, 31):
        for x in range(66, 107):
            c.set(x, y, WOOD if (y - 12) % 3 else WOOD_D)
    c.rect(66, 12, 41, 1, WOOD_L)
    c.rect(86, 12, 1, 19, WOOD_D)
    c.rect(98, 14, 4, 4, "#5a5a5a")
    c.rect(99, 15, 2, 2, "#2a2a2a")
    c.glow(100, 14, 5, "#ffb060", 0.3)
    c.rect(68, 26, 5, 3, "#ffd27a")
    c.glow(70, 28, 8, "#ffcf7a", 0.35)
    c.text(70, 19, "KEEPER", "#ffe08a", shadow="#2a1606")
    dirt(c, 64, 33, 108, 57, "#5a4630", "#4a3a26")
    fence_box(c, 62, 31, 110, 58, gaps=[("bottom", 81, 89), ("top", 63, 109)])
    c.rect(101, 31, 2, 7, "#3a2a1a")
    c.rect(99, 30, 6, 3, "#c9a24a")
    c.rect(100, 33, 4, 1, "#8a6a20")
    c.glow(102, 31, 6, "#ffd36a", 0.35)

    dirt(c, 7, 73, 54, 148, "#5a4a2e", "#4e3e26")
    for _ in range(120):
        x, y = rng.randrange(7, 54), rng.randrange(73, 148)
        c.set(x, y, rng.choice(["#c8a84a", "#a88a3a"]))
    fence_box(c, 4, 70, 56, 150, gaps=[("top", 25, 35)])
    c.text(8, 152, "", "#ffffff")
    for x0, y0, x1, y1 in ((10, 80, 20, 86), (40, 120, 50, 126)):
        shadow(c, x0, y0, x1 - x0 + 1, y1 - y0 + 1, 0.35)
        c.rect(x0, y0, x1 - x0 + 1, y1 - y0 + 1, "#d8b84a")
        for x in range(x0, x1 + 1, 2):
            c.rect(x, y0, 1, y1 - y0 + 1, "#b8962e")
        c.rect(x0, y0 + 2, x1 - x0 + 1, 1, "#8a6a1e")
    shadow(c, 30, 100, 15, 5, 0.35)
    c.rect(30, 100, 15, 5, "#6a6a72")
    c.rect(31, 101, 13, 3, "#3a7ac0")
    c.rect(32, 101, 4, 1, "#7ab8f0")
    for dy in range(-4, 5):
        for dx in range(-4, 5):
            if dx * dx + dy * dy <= 16:
                c.set(16 + dx, 134 + dy, mix(hexrgb("#8a8a90"), hexrgb("#4a4a52"), (dx + dy + 8) / 16))
    c.set(14, 132, "#b0b0b8")
    c.text(8, 74, "PEN", "#e8d8a8", shadow="#2a1606")

    grass(c, 66, 73, 108, 122, lush=True)
    for _ in range(40):
        c.set(rng.randrange(67, 107), rng.randrange(74, 121), rng.choice(["#e8e070", "#e890c0", "#ffffff"]))
    for dy in range(0, 21):
        for dx in range(0, 21):
            ex, ey = (dx - 10) / 10.5, (dy - 10) / 10.5
            if ex * ex + ey * ey <= 1:
                c.set(84 + dx, 92 + dy, "#1e4a7a" if ex * ex + ey * ey > 0.6 else "#2a6aa0")
    for lx, ly in ((88, 98), (98, 104), (92, 108)):
        c.rect(lx, ly, 3, 2, "#3a9a4a")
        c.set(lx + 1, ly, "#e890c0")
    c.rect(90, 95, 4, 1, "#9ad0ff")
    c.glow(94, 102, 12, "#7ab8ff", 0.2)
    fence_box(c, 64, 70, 110, 124, gaps=[("left", 76, 86)])
    c.text(68, 116, "MEADOW", "#c8f0a8", shadow="#0a2010")

    shadow(c, 80, 132, 25, 19)
    for y in range(132, 151):
        for x in range(80, 105):
            c.set(x, y, "#8a2a1e" if (x - 80) % 3 else "#6a1e14")
    c.rect(80, 132, 25, 1, "#b04030")
    c.rect(92, 132, 1, 19, "#5a1a10")
    c.text(84, 138, "FEED", "#ffe8c8", shadow="#2a0a06")
    for sx in (70, 74):
        c.rect(sx, 140, 3, 4, "#c8b07a")
        c.rect(sx, 140, 3, 1, "#e8d09a")

    grass(c, 7, 159, 54, 200, lush=True)
    fence_box(c, 4, 156, 56, 202, gaps=[("top", 26, 34)])
    tree(c, 46, 194, 5)
    tree(c, 12, 196, 4, "#24602e")
    c.text(8, 152, "RESIDENTS", "#ffe08a", shadow="#2a1606")

    for y in range(170, 207):
        for x in range(66, 109):
            c.set(x, y, "#7a5634" if (y - 170) % 4 else "#5a3e22")
    for x in range(66, 109, 9):
        c.rect(x, 170, 1, 36, "#4a3018")
    for x0, y0, x1, y1 in ((70, 174, 84, 182), (92, 174, 104, 182)):
        shadow(c, x0, y0, x1 - x0 + 1, y1 - y0 + 1, 0.4)
        c.rect(x0, y0, x1 - x0 + 1, y1 - y0 + 1, "#b8864a")
        c.rect(x0, y0, x1 - x0 + 1, 1, "#d8a86a")
        c.rect(x0, y0, 1, y1 - y0 + 1, "#8a5e2a")
        c.rect(x1, y0, 1, y1 - y0 + 1, "#8a5e2a")
        for x in range(x0, x1 + 1, 3):
            c.set(x, (y0 + y1) // 2, "#6a4420")
    c.text(86, 165, "DOCK", "#ffe08a", shadow="#2a1606")
    c.rect(66, 205, 43, 2, "#e0b020")
    for x in range(66, 109, 4):
        c.rect(x, 205, 2, 2, "#1a1a1a")

    hfence(c, 0, 51, 206)
    hfence(c, 109, 112, 206)
    for px in (50, 64):
        shadow(c, px, 202, 4, 8)
        c.rect(px, 202, 3, 8, "#8a8a90")
        c.rect(px, 202, 3, 1, "#b0b0b8")
        c.glow(px + 1, 203, 6, "#ffd27a", 0.4)
        c.set(px + 1, 203, "#fff0b0")

    for y in range(214, 250):
        for x in range(W):
            c.set(x, y, "#1c1c22" if rng.random() < 0.85 else "#24242a")
    c.rect(0, 212, W, 2, "#4a4a52")
    for x in range(0, W, 8):
        c.rect(x, 231, 4, 1, "#c9a020")
    c.rect(0, 249, W, 1, "#3a3a40")
    c.rect(2, 244, 22, 1, "#e0e0e0")
    c.text(4, 252, "", "#ffffff")
    c.rect(96, 222, 14, 7, "#2a6a3a")
    c.text(97, 223, "SAFARI", "#e8ffe0")
    c.rect(104, 229, 1, 3, "#8a8a90")
    for lx in (8, 56, 104):
        c.glow(lx, 216, 16, "#ffe08a", 0.45, ry=10)

    for x in range(-2, W + 2):
        for y in range(250, H):
            c.set(x, y, rng.choice(["#0e2a12", "#12341a", "#0a2410", "#164020"]))
    for _ in range(26):
        tree(c, rng.randrange(0, W), rng.randrange(254, 266), rng.randrange(3, 6), rng.choice(["#1e5a2a", "#246a30", "#1a4e24"]))
    for _ in range(30):
        c.set(rng.randrange(0, W), rng.randrange(250, H), rng.choice(["#e0e070", "#a0ff90"]))
    shadow(c, 100, 240, 11, 13)
    c.rect(100, 240, 11, 13, "#5a3a1e")
    c.rect(101, 241, 9, 11, "#7a5230")
    c.rect(100, 240, 11, 1, "#9a6a3a")
    c.rect(103, 244, 5, 5, "#3a2410")
    c.glow(105, 246, 8, "#ffcf7a", 0.25)

    for _ in range(18):
        c.set(rng.randrange(0, W), rng.randrange(12, 206), "#d8ff70")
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
    svg([
        "OOOOOOOOOOOO",
        "OwOwOwOwOwOO",
        "Ow.......wOO",
        "OO.......OOO",
        "Ow.......wOO",
        "OO.......OOO",
        "Ow.......wOO",
        "OwOwOwOwOwOO",
        "OOOOOOOOOOOO",
    ], {"O": "#6a4420", "w": "#b8864a"}, f"{S}/crate.svg")
    svg([
        "..OOO",
        ".OnnnO",
        "OnnnnO",
        ".OnnO.",
        "..Ob..",
        "..Ob..",
    ], {"O": "#c8c8d0", "n": "#5a5a68", "b": "#8a5a2a"}, f"{S}/net.svg")
    svg([
        "OOOO",
        "OwwO",
        "ObbO",
        ".OO.",
    ], {"O": "#8a8a96", "w": "#9ad0ff", "b": "#4a7ab0"}, f"{S}/bucket.svg")
    svg([
        ".....OOOOOOOOOOOOOOOOOOOOOOOOOOOOOO..........",
        "....OggggggggggggggggggggggggggggggO..OOOOOOO.",
        "....OgbbbbbbbbbbbbbbbbbbbbbbbbbbbbgO.OyyyyyyyO",
        "....OgbGGGGGGGGGGGGGGGGGGGGGGGGGGbgOOOyywwwwyO",
        "...OOgbGGGGGGGGGGGGGGGGGGGGGGGGGGbyyyyyywwwwyO",
        "...rOgbGGGGGGGGGGGGGGGGGGGGGGGGGGbyyyyyywwwwyL",
        "...rOgbGGGGGGGGGGGGGGGGGGGGGGGGGGbyyyyyywwwwyL",
        "...OOgbGGGGGGGGGGGGGGGGGGGGGGGGGGbyyyyyywwwwyO",
        "....OgbGGGGGGGGGGGGGGGGGGGGGGGGGGbgOOOyywwwwyO",
        "....OgbbbbbbbbbbbbbbbbbbbbbbbbbbbbgO.OyyyyyyyO",
        "....OggggggggggggggggggggggggggggggO..OOOOOOO.",
        ".....OOOOOOOOOOOOOOOOOOOOOOOOOOOOOO..........",
    ], {"O": "#141018", "y": "#e8c030", "w": "#203040", "L": "#fff6c0", "g": "#2a6a3a", "b": "#1e4a2a", "G": "#e8e0c8", "r": "#c02030"}, f"{S}/bus.svg")


os.makedirs(f"{OUT}/sprites", exist_ok=True)
bg = background()
bg.save_ppm(f"{OUT}/world.ppm")
subprocess.run(["magick", f"{OUT}/world.ppm", "-filter", "point", "-resize", "400%", f"{OUT}/world.png"], check=True)
os.remove(f"{OUT}/world.ppm")
sprites()
print("ok")
