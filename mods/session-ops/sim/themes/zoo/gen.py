import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_lib"))
from pixel import Canvas, hexrgb, mix
from topdown import shadow

OUT = sys.argv[1]
os.makedirs(f"{OUT}/sprites", exist_ok=True)

W, H = 112, 264
NIGHT, ROAD, PAVING, CURB = "#0e1610", "#16171c", "#3c3830", "#55504a"
GRASS, GRASS_LO, GRASS_HI = "#1d3520", "#16291a", "#28452a"
DIRT, DIRT_LO, DIRT_HI = "#3e3222", "#32281a", "#4c3e2a"
HEDGE, HEDGE_LO, HEDGE_HI = "#173019", "#0d1f10", "#24472a"
ROUND = [(30, 100), (80, 82), (26, 132), (54, 134), (90, 136), (22, 164), (56, 166), (92, 170), (26, 196), (64, 196)]
HIGH = [(98, 96), (84, 108), (100, 118), (98, 186), (100, 204)]
OUTLINE = "#141018"


def disc(c, cx, cy, r, color):
    for yy in range(-r, r + 1):
        for xx in range(-r, r + 1):
            if xx * xx + yy * yy <= r * r:
                c.set(cx + xx, cy + yy, color)


def speckle(c, rng, x, y, w, h, base, n, dark, light):
    c.rect(x, y, w, h, base)
    for _ in range(n):
        c.set(x + rng.randrange(w), y + rng.randrange(h), dark if rng.random() < 0.5 else light)


def path_blob(c, rng, x0, y0, x1, y1, jitter=1):
    for y in range(y0, y1):
        a = x0 + rng.randint(-jitter, jitter)
        b = x1 + rng.randint(-jitter, jitter)
        for x in range(a, b):
            c.set(x, y, DIRT_LO if rng.random() < 0.18 else DIRT_HI if rng.random() < 0.08 else DIRT)


def outside(c, rng):
    for _ in range(1400):
        c.set(rng.randrange(W), rng.randrange(H), HEDGE_LO if rng.random() < 0.5 else "#16241a")
    c.rect(0, 218, W, 46, ROAD)
    for _ in range(500):
        c.set(rng.randrange(W), 226 + rng.randrange(26), mix(hexrgb(ROAD), (255, 255, 255) if rng.random() < 0.5 else (0, 0, 0), 0.08))
    for y0, y1 in ((218, 226), (252, 264)):
        c.rect(0, y0, W, y1 - y0, PAVING)
        for x in range(0, W, 6):
            c.rect(x + (3 if (x // 6) % 2 else 0), y0, 1, y1 - y0, mix(hexrgb(PAVING), (0, 0, 0), 0.22))
        for y in range(y0 + 3, y1, 4):
            c.rect(0, y, W, 1, mix(hexrgb(PAVING), (0, 0, 0), 0.15))
    c.rect(64, 218, 44, 8, "#4a4a50")
    for x in range(64, 108, 4):
        c.rect(x, 218, 1, 7, "#3e3e44")
    c.rect(64, 224, 44, 1, "#c9a020")
    c.rect(0, 225, W, 1, CURB)
    c.rect(0, 252, W, 1, CURB)
    for k in range(30, 45, 3):
        c.rect(k, 226, 2, 26, "#9a9aa0")
    for x in range(0, W, 4):
        c.rect(x, 230, 2, 6, "#24201c")
    for ry in (229, 236):
        c.rect(0, ry, W, 1, "#6a6a74")
        for x in range(0, W, 7):
            c.set(x, ry, "#9a9aa6")
    for x in range(2, W, 14):
        c.rect(x, 241, 7, 1, "#8a7020")
    c.dither(80, 246, 10, 3, ROAD, "#20304a", 0.5)
    c.rect(2, 252, 26, 1, "#3a8a4a")
    c.text(4, 258, "VAN", "#3a7a44")
    c.set(18, 258, "#3a7a44")
    for px, py in ((17, 260), (20, 259), (19, 261), (21, 261)):
        c.set(px, py, "#3a7a44")


def hedge_wall(c, rng):
    bx, by, bw, bh = 2, 4, 108, 214
    shadow(c, bx, by, bw, bh, True, 2, 2)
    for y in range(by, by + bh):
        for x in range(bx, bx + bw):
            r = rng.random()
            c.set(x, y, HEDGE_LO if r < 0.22 else HEDGE_HI if r < 0.36 else HEDGE)
    for _ in range(18):
        x = rng.choice([rng.randrange(2, 6), rng.randrange(106, 110)])
        c.set(x, rng.randrange(8, 214), rng.choice(["#e8a0c8", "#f0e0a0", "#c8a0f0"]))


def grounds(c, rng):
    ix, iy, iw, ih = 6, 8, 100, 206
    for y in range(iy, iy + ih):
        for x in range(ix, ix + iw):
            r = rng.random()
            c.set(x, y, GRASS_LO if r < 0.2 else GRASS_HI if r < 0.3 else GRASS)
    for _ in range(160):
        x, y = rng.randrange(ix, ix + iw), rng.randrange(66, 212)
        c.set(x, y, GRASS_HI)
        c.set(x, y - 1, "#2f5232")
    path_blob(c, rng, 6, 59, 106, 71)
    path_blob(c, rng, 42, 71, 49, 120)
    path_blob(c, rng, 42, 114, 62, 122)
    path_blob(c, rng, 46, 122, 60, 214)
    path_blob(c, rng, 60, 150, 96, 156)
    path_blob(c, rng, 14, 180, 46, 186)
    for px, py in ((48, 140), (52, 146), (49, 152), (53, 158), (50, 190), (54, 196)):
        c.set(px, py, DIRT_LO)
        c.set(px + 1, py, DIRT_LO)
        c.set(px, py - 1, DIRT_LO)
    c.glow(52, 58, 56, "#ffc070", 0.12, ry=18)
    c.glow(56, 160, 60, "#9ad0ff", 0.05, ry=56)
    for _ in range(14):
        x, y = rng.randrange(10, 102), rng.randrange(74, 210)
        c.set(x, y, "#d8ff7a")
        c.glow(x, y, 3, "#d8ff7a", 0.25)


def clinic(c, rng):
    for y in range(8, 34, 4):
        for x in range(6, 106, 4):
            c.rect(x, y, 4, 4, "#a8d0c8" if ((x + y) // 4) % 2 else "#78a098")
    c.shade(6, 8, 100, 26, "#000000", 0.42)
    c.rect(6, 8, 100, 6, "#1c2826")
    for kx in (10, 24, 72, 86):
        c.rect(kx, 9, 8, 4, "#0e1414")
        c.rect(kx + 1, 10, 6, 2, "#2a3e3c")
        for i, col in enumerate(rng.sample(["#e0302a", "#5ad8ff", "#ffe14a", "#e0e0e8", "#7aff8a", "#c890ff"], 3)):
            c.set(kx + 1 + i * 2, 10, col)
            c.set(kx + 1 + i * 2, 11, mix(hexrgb(col), (0, 0, 0), 0.4))
        c.set(kx + 6, 10, "#e8e8f0")
    for kx in (17, 79):
        c.rect(kx, 9, 3, 4, "#e8e8f0")
        c.rect(kx + 1, 9, 1, 4, "#e0302a")
        c.rect(kx, 10, 3, 1, "#e0302a")
    c.glow(30, 11, 18, "#7ae0ff", 0.2, ry=3)
    c.glow(84, 11, 18, "#7ae0ff", 0.2, ry=3)
    for tx in (12, 72):
        c.rect(tx, 24, 22, 4, "#9aa4ac")
        c.rect(tx, 24, 22, 1, "#d8e0e8")
        c.rect(tx + 2, 25, 18, 2, "#3f8a6a")
        c.rect(tx + 2, 25, 18, 1, "#5aa884")
        c.set(tx + 3, 26, "#e8e8f0")
        c.set(tx + 4, 26, "#e8e8f0")
    for px, py in ((22, 25), (24, 25), (21, 26), (25, 26), (23, 27)):
        c.set(px, py, "#cfe8d8")
    c.rect(2, 16, 4, 10, "#141c1a")
    c.text(80, 30, "CLINIC", "#5a7a74")

    c.rect(6, 34, 100, 8, "#1a2220")
    c.rect(6, 37, 100, 1, "#2e3a36")
    c.rect(44, 34, 20, 8, "#2a3a36")
    c.rect(44, 38, 20, 2, "#8a96a0")
    c.rect(44, 38, 20, 1, "#c8d0d8")
    for k in list(range(8, 42, 3)) + list(range(66, 104, 3)):
        col = rng.choice(["#e0302a", "#5ad8ff", "#ffe14a", "#e0e0e8", "#7aff8a", "#c890ff", "#c8a060"])
        c.set(k, 35, col)
        c.set(k + 1, 35, mix(hexrgb(col), (255, 255, 255), 0.4))
        c.set(k, 39, rng.choice(["#c8a060", "#a88a50", "#e0e0e8", "#7aff8a"]))
        c.set(k + 1, 39, "#8a6a3a")
    c.rect(46, 34, 5, 5, "#e8e8f0")
    c.rect(48, 34, 1, 5, "#e0302a")
    c.rect(46, 36, 5, 1, "#e0302a")
    c.text(52, 34, "VET", "#bff0e0")


def feeding_counter(c, rng):
    c.rect(8, 53, 88, 6, "#5a3c1e")
    for x in range(8, 96, 6):
        c.rect(x, 53, 1, 6, "#4a2e16")
    c.rect(8, 53, 88, 1, "#7a5430")
    c.rect(8, 58, 88, 1, "#2a1a0c")
    c.rect(96, 42, 10, 17, "#5a3c1e")
    c.rect(96, 42, 1, 17, "#7a5430")
    for y in range(44, 59, 4):
        c.rect(97, y, 9, 1, "#4a2e16")
    foods = ["#ff8a2a", "#e0302a", "#ffe14a", "#9ac8ff", "#7ac84a"]
    for i, gx in enumerate(range(12, 94, 8)):
        col = foods[i % len(foods)]
        c.set(gx, 55, col)
        c.set(gx + 1, 55, mix(hexrgb(col), (0, 0, 0), 0.35))
        if col == "#ff8a2a":
            c.set(gx - 1, 55, "#5ab84a")
    for i in range(8):
        x = 12 + i * 11
        disc(c, x, 63, 2, "#8a96a4")
        c.rect(x - 1, 62, 3, 3, "#c8782a")
        c.set(x, 62, "#e8a050")
        c.set(x - 1, 61, "#c8d0d8")
    c.rect(98, 48, 5, 4, "#8a96a4")
    c.rect(98, 48, 5, 1, "#c8d0d8")
    c.rect(99, 49, 3, 1, "#ff8a2a")
    c.set(100, 47, OUTLINE)
    c.set(99, 47, "#c8d0d8")
    c.set(101, 47, "#c8d0d8")


def pond(c, rng):
    c.rect(50, 76, 14, 38, "#4a4a46")
    for (x, y) in ((50, 76), (63, 76), (50, 113), (63, 113)):
        c.set(x, y, GRASS)
    for y in range(76, 114, 3):
        c.set(50, y, "#3a3a36")
        c.set(63, y + 1, "#5a5a54")
    c.rect(52, 78, 10, 34, "#163a52")
    c.dither(52, 78, 10, 34, "#163a52", "#1c4862", 0.3)
    for y in range(81, 110, 5):
        c.rect(53 + (y % 3), y, 3, 1, "#3a6e8e")
    c.rect(55, 86, 2, 1, "#cfe8ff")
    c.set(56, 87, "#9ac8e8")
    for (x, y) in ((53, 95), (59, 101), (54, 106)):
        c.rect(x, y, 2, 2, "#3a8a3a")
        c.set(x + 1, y, "#163a52")
    c.set(60, 80, "#e8a0c8")
    for y in (79, 80, 81):
        c.set(61, y - 1, "#4a7a3a")
    c.glow(57, 95, 10, "#5ab8ff", 0.18, ry=20)


def popcorn_cart(c, rng):
    c.glow(11, 79, 14, "#ffd36a", 0.35)
    shadow(c, 6, 72, 10, 15, True, 1, 1)
    c.rect(6, 72, 10, 4, OUTLINE)
    for x in range(7, 15):
        c.rect(x, 72, 1, 4, "#e0302a" if x % 2 else "#f0e8d8")
    c.rect(6, 75, 10, 1, "#a01820")
    c.rect(7, 76, 8, 6, "#d8e8f0")
    c.rect(6, 76, 1, 6, OUTLINE)
    c.rect(15, 76, 1, 6, OUTLINE)
    for (x, y) in ((8, 78), (10, 77), (12, 79), (9, 80), (11, 80), (13, 78), (8, 81), (10, 81), (12, 81), (13, 81), (11, 78), (9, 79)):
        c.set(x, y, "#fff2b0" if (x + y) % 2 else "#ffd36a")
    c.rect(6, 82, 10, 4, "#c02028")
    c.rect(6, 82, 10, 1, "#e85040")
    c.rect(8, 83, 6, 2, "#ffd36a")
    c.set(10, 83, "#c02028")
    c.set(11, 84, "#c02028")
    c.rect(6, 86, 10, 1, OUTLINE)
    c.set(7, 86, "#6a6a74")
    c.set(14, 86, "#6a6a74")


def hay_rock(c, rng, tx, ty):
    shadow(c, tx - 5, ty - 5, 11, 11, True)
    disc(c, tx, ty, 5, "#6a5422")
    for yy in range(-5, 6):
        for xx in range(-5, 6):
            if xx * xx + yy * yy <= 25 and rng.random() < 0.3:
                c.set(tx + xx, ty + yy, rng.choice(["#8a7030", "#a8883a"]))
    disc(c, tx - 1, ty - 1, 3, "#66666e")
    c.rect(tx - 3, ty - 2, 2, 1, "#8a8a96")
    c.set(tx - 2, ty - 3, "#8a8a96")
    c.set(tx, ty + 1, "#44444c")
    c.set(tx + 1, ty, "#44444c")
    c.set(tx - 1, ty + 2, "#44444c")


def trough(c, rng, tx, ty):
    shadow(c, tx - 3, ty - 3, 7, 7, True)
    c.rect(tx - 3, ty - 2, 7, 5, OUTLINE)
    c.rect(tx - 3, ty - 2, 7, 1, "#9a6a3a")
    c.rect(tx - 3, ty + 2, 7, 1, "#5a3a1e")
    c.rect(tx - 2, ty - 1, 5, 3, "#6a8a2a")
    for (dx, dy, col) in ((-2, -1, "#8ab83a"), (0, 0, "#a8c84a"), (2, 1, "#8ab83a"), (1, -1, "#ff8a2a"), (-1, 1, "#ff8a2a")):
        c.set(tx + dx, ty + dy, col)
    c.set(tx - 3, ty - 3, OUTLINE)
    c.set(tx + 3, ty - 3, OUTLINE)


def gate(c):
    c.rect(48, 214, 16, 4, DIRT)
    c.glow(56, 218, 16, "#ffc070", 0.4, ry=8)
    for px in (45, 63):
        shadow(c, px, 209, 4, 9, True, 1, 1)
        c.rect(px, 209, 4, 9, "#6a6660")
        c.rect(px, 209, 4, 1, "#9a968e")
        c.rect(px + 3, 210, 1, 8, "#4a4640")
        c.rect(px + 1, 210, 2, 2, "#ffe08a")
        c.glow(px + 2, 211, 6, "#ffd36a", 0.5)
    c.rect(49, 214, 1, 4, "#2a2a30")
    c.rect(62, 214, 1, 4, "#2a2a30")
    for x in (50, 51, 60, 61):
        c.set(x, 214, "#4a4a54")
    c.rect(38, 219, 10, 3, "#5a3a22")
    c.rect(38, 219, 10, 1, "#7a5232")


def platform(c):
    c.rect(64, 216, 44, 2, "#2a4a34")
    c.rect(64, 216, 44, 1, "#4a7a56")
    for x in range(66, 108, 6):
        c.set(x, 217, "#1a3022")
    c.rect(104, 219, 1, 5, "#6a6a74")
    c.rect(102, 219, 5, 2, "#3a8a4a")


def lamps(c):
    for lx in (8, 56, 104):
        c.glow(lx, 221, 18, "#ffe08a", 0.6, ry=12)
        c.rect(lx - 1, 219, 3, 3, "#fff2c0")


def sign(c):
    c.glow(56, 6, 34, "#6aff7a", 0.3, ry=5)
    c.rect(33, 2, 46, 8, "#5a3a1e")
    c.rect(34, 3, 44, 6, "#0e1a10")
    for x in (33, 78):
        c.set(x, 2, "#3a8a3a")
        c.set(x, 9, "#3a8a3a")
    c.text(36, 4, "THE ZOO", "#d8ffb0", shadow="#2a9a3a")


def background():
    rng = random.Random(7)
    c = Canvas(W, H, bg=NIGHT)
    outside(c, rng)
    hedge_wall(c, rng)
    grounds(c, rng)
    clinic(c, rng)
    feeding_counter(c, rng)
    pond(c, rng)
    popcorn_cart(c, rng)
    for tx, ty in ROUND:
        hay_rock(c, rng, tx, ty)
    for tx, ty in HIGH:
        trough(c, rng, tx, ty)
    gate(c)
    platform(c)
    lamps(c)
    sign(c)
    return c


def svg(rows, palette, path):
    h, w = len(rows), max(len(r) for r in rows)
    rects = []
    for y, row in enumerate(rows):
        x = 0
        while x < len(row):
            ch = row[x]
            if ch not in palette:
                x += 1
                continue
            run = 1
            while x + run < len(row) and row[x + run] == ch:
                run += 1
            rects.append(f'<rect x="{x}" y="{y}" width="{run}" height="1" fill="{palette[ch]}"/>')
            x += run
    with open(path, "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" shape-rendering="crispEdges">{"".join(rects)}</svg>')


def hexs(c):
    return "#%02x%02x%02x" % tuple(hexrgb(c))


def dark(c, t=0.3):
    return hexs(mix(hexrgb(c), (0, 0, 0), t))


WILD_COLLAR = {"r": "#e0302a", "g": "#ffd36a"}
HOME_COLLAR = {"r": "#2f8af0", "g": "#bfe6ff"}

WILD = {
    "rc_0": ([
        ".OmmmmmmO.",
        "OmmffffmmO",
        "OmfeffefmO",
        "OmffnnffmO",
        ".OmmffmmO.",
        ".OrrrgrrO.",
        "..OOOOOO..",
    ], {"m": "#b0601c", "f": "#e8b048", "e": OUTLINE, "n": "#5a2a1a"}),
    "rc_1": ([
        ".OO....OO.",
        "OtOOOOOOtO",
        "OkttkkttkO",
        "OteOttOetO",
        "OtwwnnwwtO",
        ".OrrrgrrO.",
        "..OOOOOO..",
    ], {"t": "#ec7a2a", "k": "#3a1a10", "e": "#ffe14a", "w": "#f0e8d8", "n": "#d06070"}),
    "rc_2": ([
        "..OOOOOO..",
        ".OggggggO.",
        "OsgOssOgsO",
        "OsgssssgsO",
        ".OgsnnsgO.",
        ".OrrrgrrO.",
        "..OOOOOO..",
    ], {"g": "#3e3e4c", "s": "#a89080", "n": "#3a2a2a"}),
    "rc_3": ([
        ".OOO..OOO.",
        "OcyOOOOycO",
        "OccccccccO",
        "OCccccccCO",
        "OwCwCCwCwO",
        ".OrrrgrrO.",
        "..OOOOOO..",
    ], {"c": "#6aa83a", "C": "#3e6e26", "y": "#ffe14a", "w": "#f0f0e0"}),
    "rc_4": ([
        ".O......O.",
        "OgOOOOOOgO",
        "OggggggggO",
        "OgegggegGO",
        ".OglnnlgO.",
        ".OrrrgrrO.",
        "..OOOOOO..",
    ], {"g": "#8a90a0", "G": "#6a7080", "e": "#ffe14a", "l": "#dcdce4", "n": OUTLINE}),
    "rc_5": ([
        "..OOOOOO..",
        ".OkkkkkkO.",
        "OkeybbyekO",
        "OwwbbbbwwO",
        ".OwwbbwwO.",
        ".OrrBBrrO.",
        "..OOOOOO..",
    ], {"k": "#26222e", "e": OUTLINE, "y": "#5ad8ff", "w": "#f0ece0", "b": "#ffb02a", "B": "#ff6a2a"}),
}

HOME = {
    "cmt_0": ([
        "..OOOOOO..",
        ".OkkkkkkO.",
        "OkwwkkwwkO",
        "OkwewwewkO",
        "OkwwyywwkO",
        ".OrrrgrrO.",
        "..OOOOOO..",
    ], {"k": "#2a2a38", "w": "#f0f0f4", "e": OUTLINE, "y": "#ff9a2a"}),
    "cmt_1": ([
        "OO.OOOO.OO",
        "OkOwwwwOkO",
        "OwwwwwwwwO",
        "OwkewwekwO",
        ".OwwkkwwO.",
        ".OrrrgrrO.",
        "..OOOOOO..",
    ], {"k": "#1e1a24", "w": "#f0f0f4", "e": "#f0f0f4"}),
    "cmt_2": ([
        "OOO....OOO",
        "OlgOOOOglO",
        "OggggggggO",
        ".OegnnegO.",
        ".OggnnggO.",
        ".OrrrgrrO.",
        "..OOOOOO..",
    ], {"g": "#9a9cac", "l": "#e8e8f0", "e": OUTLINE, "n": "#2a2a34"}),
    "cmt_3": ([
        "OOOOOOOOOO",
        "OeerrrreeO",
        "OeeqggqeeO",
        "OeeggggeeO",
        ".OOOggOOO.",
        "...OggO...",
        "....OO....",
    ], {"e": "#6a7088", "g": "#9aa0b4", "q": OUTLINE}),
    "cmt_4": ([
        ".OO....OO.",
        "OwOOOOOOwO",
        "OwwwwwwwwO",
        "OwewwwwewO",
        ".OwwnnwwO.",
        ".OrrrgrrO.",
        "..OOOOOO..",
    ], {"w": "#e8ecf0", "e": OUTLINE, "n": OUTLINE}),
    "cmt_5": ([
        ".O......O.",
        "OoOOOOOOoO",
        "OyyyooyyyO",
        "OykyooykyO",
        ".OooBBooO.",
        ".OrrrgrrO.",
        "..OOOOOO..",
    ], {"o": "#8a6a44", "y": "#ffd36a", "k": OUTLINE, "B": "#ff9a2a"}),
}

TOP_PERSON = [
    "...OOOO...",
    "..OhhhhO..",
    ".OOhhhhOO.",
    "OccOhhOccO",
    "OcccOOcccO",
    "OCccccccCO",
    ".OOOOOOOO.",
]
KEEPER = [
    "..OOOOOO..",
    ".OhhHHhhO.",
    "OhhHkkHhhO",
    "OchhhhhhcO",
    "OccOOOOccO",
    "OCcbccbcCO",
    ".OOOOOOOO.",
]
VET = [
    "..OOOOOO..",
    ".OhhhhhhO.",
    ".OhhHhhhO.",
    "OccOmmOccO",
    "OcccOOcccO",
    "OCcsccccCO",
    ".OOOOOOOO.",
]
CATCHER = [
    "...OOOOnnn",
    "..Ohhhhnxn",
    ".OOhhhhnnn",
    "OccOhhOcpO",
    "OcccOOcccO",
    "OCvvvvvvCO",
    ".OOOOOOOO.",
]


def person_svg(name, cap, clothes, rows=TOP_PERSON, extra=None):
    pal = {"O": OUTLINE, "h": cap, "c": clothes, "C": dark(clothes)}
    pal.update(extra or {})
    svg(rows, pal, f"{OUT}/sprites/{name}.svg")


def sprites():
    for name, (rows, pal) in WILD.items():
        svg(rows, {"O": OUTLINE, **WILD_COLLAR, **pal}, f"{OUT}/sprites/{name}.svg")
    for name, (rows, pal) in HOME.items():
        svg(rows, {"O": OUTLINE, **HOME_COLLAR, **pal}, f"{OUT}/sprites/{name}.svg")
    person_svg("bartender", "#c8a86a", "#5a7a3a", KEEPER, {"H": "#a88a50", "k": "#5a3a1e", "b": "#e0c070"})
    person_svg("chef", "#3fb8a0", "#3a9a86", VET, {"H": "#8ae0d0", "m": "#e8f0f0", "s": "#c8d0d8"})
    person_svg("promoter", "#6a4a2a", "#e07a20", CATCHER, {"n": "#e8e4c8", "x": "#5a5a4a", "p": "#c8a060", "v": "#ffe14a"})
    person_svg("driver", "#2a5a3a", "#c8b070")
    person_svg("lookout", "#3a3a48", "#4a5a3a")
    for i, (hair, col) in enumerate([("#6b3b1f", "#8a3a5a"), ("#c9a24a", "#3a5a8a"), ("#2a2a34", "#a87a3a")]):
        person_svg(f"walker_{i}", hair, col)

    van = [
        "OOOOOOOOOOOOOOOOOO",
        "OrGGGGGGGGGGOwwwLO",
        "OwwwwwwwwwwwOggwwO",
        "OwvwvwpwvwvwOggwhO",
        "OwvwvwpwvwvwOggwhO",
        "OwwwwwwwwwwwOggwwO",
        "OrGGGGGGGGGGOwwwLO",
        "OOOOOOOOOOOOOOOOOO",
    ]
    svg(van, {"O": OUTLINE, "w": "#e8e8e0", "G": "#3a8a4a", "v": "#3a3a44", "p": "#ff9a2a", "g": "#203040", "h": "#ffffff", "r": "#c02030", "L": "#fff6c0"}, f"{OUT}/sprites/taxi.svg")
    car = [
        "OOOOOOOOOOOOOOOOOO",
        "OrbbbbbbbbbbbbbbLO",
        "ObbbbgggbbbbggbbbO",
        "ObbbbgggHHHHggbbbO",
        "ObbbbgggHHHHggbbbO",
        "ObbbbgggbbbbggbbbO",
        "OrddddddddddddddLO",
        "OOOOOOOOOOOOOOOOOO",
    ]
    svg(car, {"O": OUTLINE, "b": "#3f6fb5", "d": "#2a4a80", "g": "#203040", "H": "#6a90d0", "r": "#c02030", "L": "#fff6c0"}, f"{OUT}/sprites/car_blue.svg")
    svg(car, {"O": OUTLINE, "b": "#d8d8dc", "d": "#9a9aa0", "g": "#203040", "H": "#f0f0f4", "r": "#c02030", "L": "#fff6c0"}, f"{OUT}/sprites/car_white.svg")

    g = [["." for _ in range(45)] for _ in range(12)]

    def fill(x, y, w, h, ch):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                g[yy][xx] = ch

    fill(0, 0, 36, 12, "O")
    fill(1, 1, 34, 10, "c")
    for x in range(1, 35):
        g[1][x] = "G" if (x // 3) % 2 == 0 else "k"
        g[10][x] = "G" if (x // 3) % 2 == 0 else "k"
    fill(1, 2, 34, 1, "s")
    fill(1, 9, 34, 1, "s")
    g[1][1] = g[10][1] = "r"
    fill(36, 5, 2, 2, "O")
    fill(38, 0, 7, 12, "O")
    fill(39, 1, 5, 10, "e")
    fill(39, 1, 5, 1, "E")
    fill(39, 10, 5, 1, "d")
    fill(40, 4, 2, 4, "O")
    fill(40, 5, 2, 2, "y")
    g[2][44] = g[9][44] = "L"
    g[2][43] = g[9][43] = "L"
    g[0][44] = g[11][44] = "."
    g[0][38] = g[11][38] = "."
    svg(["".join(r) for r in g], {"O": OUTLINE, "c": "#f2e4b8", "s": "#d8c898", "G": "#3a8a4a", "k": "#f2e4b8", "r": "#c02030",
                                  "e": "#2a7a3e", "E": "#4aa05a", "d": "#1a4a26", "y": "#ffd36a", "L": "#fff6c0"}, f"{OUT}/sprites/bus.svg")

    svg(["OaO", "OsO", "OsO", "OOO"], {"O": OUTLINE, "a": "#ff8a2a", "s": "#a8b4c0"}, f"{OUT}/sprites/drink.svg")
    svg(["OOOOO", "OkOkO", "OOOOO"], {"O": "#20202a", "k": "#7fd6ff"}, f"{OUT}/sprites/binoculars.svg")
    svg(["www"], {"w": "#e8e4d8"}, f"{OUT}/sprites/cigarette.svg")
    svg(["OOOOOO", "OwsssO", "OsksmO", ".OOOOO"], {"O": OUTLINE, "w": "#ffffff", "s": "#d8e2ec", "m": "#e0302a", "k": OUTLINE}, f"{OUT}/sprites/bell.svg")


sprites()
bg = background()
bg.save_ppm(f"{OUT}/background.ppm")
subprocess.run(["magick", f"{OUT}/background.ppm", "-filter", "point", "-resize", "400%", f"{OUT}/background.png"], check=True)
os.remove(f"{OUT}/background.ppm")
print("assets in", OUT, len(os.listdir(f"{OUT}/sprites")), "sprites")
