import os
import random
import subprocess
import sys

from pixel import Canvas, hexrgb, mix
from topdown import ac_unit, roof, shadow

OUT = sys.argv[1]
os.makedirs(f"{OUT}/sprites", exist_ok=True)

ASPHALT, SIDEWALK, CURB = "#15161c", "#3a3a44", "#4e4e5a"


def background():
    rng = random.Random(42)
    c = Canvas(bg=ASPHALT)
    for _ in range(1800):
        c.set(rng.randrange(256), rng.randrange(144), mix(hexrgb(ASPHALT), (255, 255, 255) if rng.random() < 0.5 else (0, 0, 0), 0.08))
    c.rect(0, 100, 256, 8, SIDEWALK)
    c.rect(0, 136, 256, 8, SIDEWALK)
    for x in range(0, 256, 8):
        c.rect(x, 100, 1, 8, mix(hexrgb(SIDEWALK), (0, 0, 0), 0.2))
        c.rect(x, 136, 1, 8, mix(hexrgb(SIDEWALK), (0, 0, 0), 0.2))
    c.rect(0, 107, 256, 1, CURB)
    c.rect(0, 136, 256, 1, CURB)
    for x in range(4, 256, 14):
        c.rect(x, 121, 7, 1, "#8a7020")
    for k in range(92, 108, 3):
        c.rect(k, 108, 2, 28, "#4a4a54")
    for mx, my in ((60, 126), (170, 112)):
        c.rect(mx, my, 5, 5, "#0e0e12")
        c.rect(mx + 1, my + 1, 3, 3, "#2a2a30")
    c.dither(40, 129, 10, 4, ASPHALT, "#20304a", 0.5)
    c.rect(8, 108, 34, 1, "#c9a020")
    c.text(12, 110, "TAXI", "#8a7020")

    bx, by, bw, bh = 2, 4, 252, 96
    shadow(c, bx, by, bw, bh, True, 2, 2)
    c.rect(bx, by, bw, bh, "#3a1610")
    for y in range(by, by + bh, 3):
        c.rect(bx, y, bw, 1, "#260c08")
    ix, iy, iw, ih = 6, 8, 244, 88
    c.rect(ix, iy, iw, ih, "#3a2616")
    for y in range(iy, iy + ih, 4):
        c.rect(ix, y, iw, 1, "#2a1a0e")
        off = (y // 4) * 11 % 30
        for x in range(ix + off, ix + iw, 30):
            c.rect(x, y, 1, 4, "#2a1a0e")
    c.glow(136, 40, 110, "#ffb347", 0.12, ry=26)

    c.rect(ix, iy, iw, 7, "#1e140a")
    for k in range(ix + 2, ix + iw - 2, 3):
        col = rng.choice(["#3fa86a", "#b0442e", "#d8a23a", "#5a8fd8", "#e0e0e8", "#6a3a1a", "#c04fa0"])
        c.set(k, iy + 2, col)
        c.set(k + 1, iy + 2, mix(hexrgb(col), (255, 255, 255), 0.4))
        c.set(k, iy + 5, rng.choice(["#3fa86a", "#b0442e", "#d8a23a", "#e0e0e8"]))

    for y in range(15, 49, 4):
        for x in range(6, 58, 4):
            c.rect(x, y, 4, 4, "#c8c8cc" if ((x + y) // 4) % 2 else "#8a8a92")
    c.shade(6, 15, 52, 34, "#000000", 0.35)
    c.rect(6, 15, 52, 6, "#2a2a30")
    for kx in (10, 22, 34, 46):
        c.rect(kx, 16, 6, 4, "#141418")
        c.rect(kx + 1, 17, 4, 2, "#3a3a44")
    c.glow(32, 18, 16, "#ff7a30", 0.25, ry=4)
    c.rect(10, 36, 34, 5, "#a8a8b0")
    c.rect(10, 36, 34, 1, "#d8d8e0")
    c.rect(58, 15, 2, 34, "#4a2c18")
    c.rect(58, 23, 2, 8, "#d8d8e0")
    c.rect(2, 26, 4, 10, "#1e140a")
    c.text(14, 43, "KITCHEN", "#6a6a74")

    c.rect(62, 27, 150, 6, "#4a2c18")
    c.rect(62, 27, 150, 1, "#6a4024")
    c.rect(62, 32, 150, 1, "#2a1a0c")
    for gx in range(68, 210, 9):
        c.set(gx, 29, "#cfe0e8")
    for i in range(12):
        sx = 68 + i * 12
        for yy in range(-2, 3):
            for xx in range(-2, 3):
                if xx * xx + yy * yy <= 5:
                    c.set(sx + 4 + xx, 37 + yy, "#b03040")

    c.rect(214, 15, 36, 26, "#2a1e30")
    c.rect(214, 15, 1, 26, "#14101a")
    c.rect(214, 40, 36, 1, "#14101a")
    c.rect(222, 18, 22, 8, "#ffd98a")
    c.rect(222, 18, 22, 1, "#fff2c0")
    c.rect(232, 18, 1, 8, "#c9a24a")
    c.glow(233, 22, 16, "#ffd98a", 0.35)
    c.rect(220, 30, 16, 6, "#5a3a22")
    c.rect(222, 31, 4, 3, "#e8e4d8")
    c.text(238, 30, "BOSS", "#c8b0e0")
    c.rect(210, 23, 3, 3, "#c9a24a")

    for tx, ty in [(22, 62), (22, 84), (48, 74), (74, 62), (74, 86)]:
        shadow(c, tx - 5, ty - 5, 11, 11, True)
        for yy in range(-5, 6):
            for xx in range(-5, 6):
                if xx * xx + yy * yy <= 25:
                    c.set(tx + xx, ty + yy, "#2e1a0c")
        c.set(tx, ty, "#ffd36a")
        c.glow(tx, ty, 6, "#ffd36a", 0.4)

    c.rect(100, 50, 16, 34, "#2a1a0c")
    c.rect(102, 52, 12, 30, "#1e6a3a")
    c.set(106, 58, "#ffffff")
    c.set(109, 70, "#d02020")
    c.set(105, 76, "#ffd020")

    for tx, ty in [(160, 60), (192, 60), (176, 80), (208, 80), (224, 60)]:
        shadow(c, tx - 3, ty - 3, 7, 7, True)
        for yy in range(-3, 4):
            for xx in range(-3, 4):
                if xx * xx + yy * yy <= 9:
                    c.set(tx + xx, ty + yy, "#6a4a2a")
        c.set(tx - 1, ty - 1, "#8a6a40")
        c.set(tx, ty, "#ffd36a")
    c.rect(240, 46, 9, 14, "#3a1a3a")
    c.rect(241, 47, 7, 5, "#ff9a3a")
    c.rect(241, 53, 7, 6, "#7a5cff")
    c.glow(244, 53, 16, "#ff7ad9", 0.4)
    c.text(228, 88, "LOUNGE", "#6a5040")

    c.rect(120, 96, 14, 4, "#3a2616")
    c.glow(127, 100, 20, "#ffb347", 0.4, ry=10)

    c.rect(148, 101, 16, 3, "#5a3a22")
    c.rect(148, 101, 16, 1, "#7a5232")
    c.rect(149, 104, 1, 2, "#2a1a0c")
    c.rect(162, 104, 1, 2, "#2a1a0c")

    c.rect(214, 98, 30, 3, "#2a3a4a")
    c.rect(214, 98, 30, 1, "#4a6a8a")
    c.rect(214, 101, 1, 6, "#2a3a4a")
    c.rect(243, 101, 1, 6, "#2a3a4a")

    c.rect(196, 99, 3, 6, "#141018")
    for lx in (16, 120, 236):
        c.glow(lx, 104, 30, "#ffe08a", 0.6, ry=18)
        c.rect(lx - 1, 101, 3, 3, "#fff2c0")
    c.glow(128, 6, 60, "#ff4fd8", 0.35, ry=6)
    c.rect(94, 4, 68, 4, "#14101a")
    c.text(98, 3, "THE BAR", "#ffd1f5", shadow="#ff2fb0")
    return c


TOP_PERSON = [
    "...OOOO...",
    "..OhhhhO..",
    ".OOhhhhOO.",
    "OccOhhOccO",
    "OcccOOcccO",
    "OCccccccCO",
    ".OOOOOOOO.",
]
CHEF = [
    "..OOOOOO..",
    ".OhhhhhhO.",
    ".OhhHhhhO.",
    "OccOhhOccO",
    "OcccOOcccO",
    "OCccccccCO",
    ".OOOOOOOO.",
]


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


def person_svg(name, cap, clothes, rows=TOP_PERSON):
    svg(rows, {"O": "#141018", "h": cap, "H": "#d8d8e0", "c": clothes, "C": hexs(mix(hexrgb(clothes), (0, 0, 0), 0.3))}, f"{OUT}/sprites/{name}.svg")


CLOTHES = ["#3f6fb5", "#b54a3f", "#3f9a6a", "#8a4fb0", "#c98a2e", "#2f7f8f", "#c94f86", "#d8d0c0"]
for i, col in enumerate(CLOTHES[:6]):
    person_svg(f"rc_{i}", "#e0302a", col)
    person_svg(f"cmt_{i}", "#2f8af0", col)
person_svg("bartender", "#2a1c14", "#e8e8f0")
person_svg("promoter", "#c9a24a", "#e0302a")
person_svg("driver", "#141018", "#c9a020")
person_svg("chef", "#f4f4f8", "#f0f0f4", rows=CHEF)
for i, (hair, col) in enumerate([("#6b3b1f", "#6a3a5a"), ("#c9a24a", "#3a4a6a"), ("#3a3a48", "#7a5a3a")]):
    person_svg(f"walker_{i}", hair, col)

CAR = [
    "OOOOOOOOOOOOOOOOOO",
    "OrbbbbbbbbbbbbbbLO",
    "ObbbbgggbbbbggbbbO",
    "ObbbbgggHHHHggbbbO",
    "ObbbbgggHHHHggbbbO",
    "ObbbbgggbbbbggbbbO",
    "OrddddddddddddddLO",
    "OOOOOOOOOOOOOOOOOO",
]
svg(CAR, {"O": "#141018", "b": "#e8b820", "d": "#a07a10", "g": "#203040", "H": "#f0e0a0", "r": "#c02030", "L": "#fff6c0"}, f"{OUT}/sprites/taxi.svg")
svg(CAR, {"O": "#141018", "b": "#3f6fb5", "d": "#2a4a80", "g": "#203040", "H": "#6a90d0", "r": "#c02030", "L": "#fff6c0"}, f"{OUT}/sprites/car_blue.svg")
svg(CAR, {"O": "#141018", "b": "#d8d8dc", "d": "#9a9aa0", "g": "#203040", "H": "#f0f0f4", "r": "#c02030", "L": "#fff6c0"}, f"{OUT}/sprites/car_white.svg")
BUS = ["O" * 44] + ["Or" + "b" * 40 + "LO"] + ["Ob" + ("bvvvvb" * 6)[:36] + "bbbggO"] * 2 + ["O" + "b" * 39 + "bbggO"] * 6 + ["Or" + "d" * 40 + "LO", "O" * 44]
svg(BUS, {"O": "#141018", "b": "#d8a020", "d": "#9a6a10", "v": "#8a6a20", "g": "#203040", "r": "#c02030", "L": "#fff6c0"}, f"{OUT}/sprites/bus.svg")
svg(["OOO", "OwO", "OwO", "OOO"], {"O": "#141018", "w": "#ffd36a"}, f"{OUT}/sprites/drink.svg")
svg(["OOOOO", "OkOkO", "OOOOO"], {"O": "#20202a", "k": "#7fd6ff"}, f"{OUT}/sprites/binoculars.svg")
svg(["www"], {"w": "#e8e4d8"}, f"{OUT}/sprites/cigarette.svg")
svg(["..OO..", ".OccO.", "OccccO", "OOOOOO"], {"O": "#141018", "c": "#c9a24a"}, f"{OUT}/sprites/bell.svg")

bg = background()
bg.save_ppm(f"{OUT}/background.ppm")
subprocess.run(["magick", f"{OUT}/background.ppm", "-filter", "point", "-resize", "400%", f"{OUT}/background.png"], check=True)
print("assets in", OUT, len(os.listdir(f"{OUT}/sprites")), "sprites")
