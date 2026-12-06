import math
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_lib"))
import pixel
from pixel import Canvas, hexrgb, mix

OUT = sys.argv[1]
W, H = 112, 264
rng = random.Random(11)

pixel.FONT["Q"] = ["###", "#.#", "#.#", "##.", ".##"]
pixel.FONT["J"] = ["..#", "..#", "..#", "#.#", "###"]

OUT_L = "#0c0a12"
WALL, WALL_HI, WALL_LO = "#3c4458", "#6a7690", "#232836"
ROCK = ["#2a2433", "#2e2838", "#26202e", "#322b3c"]
CYAN, AMBER, VIOLET, MAGENTA, RED, LIME = "#3ae0ff", "#ffb347", "#b48aff", "#ff4fd8", "#ff3a3a", "#c8ff5a"


def box(c, x0, y0, x1, y1, col):
    c.rect(x0, y0, x1 - x0 + 1, y1 - y0 + 1, col)


def shadow(c, x0, y0, x1, y1, t=0.4):
    c.shade(x0 + 1, y0 + 1, x1 - x0 + 1, y1 - y0 + 1, "#000000", t)


def tiles(c, x0, y0, x1, y1, a, b, step=6):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            col = a if rng.random() < 0.9 else mix(hexrgb(a), (255, 255, 255), 0.05)
            if (x - x0) % step == 0 or (y - y0) % step == 0:
                col = b
            c.set(x, y, col)


def wall(c, x0, y0, x1, y1):
    box(c, x0, y0, x1, y1, WALL)
    if y1 - y0 >= x1 - x0:
        box(c, x0, y0, x0, y1, WALL_HI)
        box(c, x1, y0, x1, y1, WALL_LO)
    else:
        box(c, x0, y0, x1, y0, WALL_HI)
        box(c, x0, y1, x1, y1, WALL_LO)


def hazard(c, x0, y0, x1, y1):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c.set(x, y, "#e0b020" if ((x + y) // 2) % 2 == 0 else "#1a1a1a")


def label(c, x, y, s, col="#cfe8ff", sh="#0a0c14"):
    c.text(x, y, s, col, shadow=sh)


def disc(c, cx, cy, r, col):
    for yy in range(-r, r + 1):
        for xx in range(-r, r + 1):
            if xx * xx + yy * yy <= r * r + r * 0.4:
                c.set(cx + xx, cy + yy, col)


def stars(c, x0, y0, x1, y1, n):
    for _ in range(n):
        x, y = rng.randrange(x0, x1), rng.randrange(y0, y1)
        c.set(x, y, rng.choice(["#ffffff", "#a8c8ff", "#ffe8b0", "#6a6a8a", "#8a7aaa"]))


def regolith(c, x0, y0, x1, y1):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c.set(x, y, rng.choice(ROCK))
    for _ in range((x1 - x0) * (y1 - y0) // 50):
        cx, cy, r = rng.randrange(x0, x1), rng.randrange(y0, y1), rng.randrange(1, 4)
        for yy in range(-r, r + 1):
            for xx in range(-r, r + 1):
                d = xx * xx + yy * yy
                if d <= r * r and x0 <= cx + xx <= x1 and y0 <= cy + yy <= y1:
                    c.set(cx + xx, cy + yy, "#1c1824" if yy < 0 else "#3a3346")


def exterior_top(c):
    regolith(c, 0, 0, 111, 23)
    shadow(c, 4, 3, 44, 11, 0.5)
    box(c, 4, 3, 44, 11, "#1c2030")
    box(c, 4, 3, 44, 3, "#4a5470")
    label(c, 7, 5, "THE LAB", AMBER, "#2a1406")
    c.glow(24, 7, 22, AMBER, 0.12, ry=6)
    for i, (dx, dy) in enumerate(((10, 17), (30, 17))):
        disc(c, dx, dy, 4, "#8a94a6")
        disc(c, dx, dy, 3, "#c8d0dc")
        disc(c, dx, dy, 1, "#3a4050")
        c.set(dx + 2, dy - 3, RED)
        c.glow(dx + 2, dy - 3, 3, RED, 0.4)
    disc(c, 86, 12, 11, "#1e2230")
    disc(c, 86, 12, 9, "#2c3244")
    for a in range(0, 360, 30):
        x, y = 86 + round(10 * math.cos(math.radians(a))), 12 + round(10 * math.sin(math.radians(a)))
        c.set(x, y, AMBER)
        c.glow(x, y, 2, AMBER, 0.4)
    label(c, 80, 10, "CAB", "#8a94a6", "#12141c")
    hazard(c, 51, 20, 61, 21)
    box(c, 63, 13, 72, 21, "#2a3040")
    box(c, 64, 20, 71, 21, "#4a5470")


def exterior_bottom(c):
    regolith(c, 0, 230, 111, 263)
    edge = [34 + round(4 * math.sin(y / 3.0)) + rng.randrange(-1, 2) for y in range(230, 264)]
    for i, y in enumerate(range(230, 264)):
        for x in range(0, edge[i]):
            c.set(x, y, "#05040a")
        c.set(edge[i], y, "#4a4058")
    stars(c, 0, 230, 36, 264, 40)
    c.glow(10, 252, 14, "#5a3aa8", 0.15)
    label(c, 4, 258, "VOID", "#6a5a8a", "#000000")
    pts = [(91, 238), (89, 241), (92, 244), (88, 247), (91, 250), (89, 253), (90, 257)]
    c.glow(90, 248, 16, VIOLET, 0.35, ry=14)
    c.glow(90, 248, 7, "#ff8a3a", 0.3, ry=10)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for k in range(n + 1):
            x, y = round(x0 + (x1 - x0) * k / n), round(y0 + (y1 - y0) * k / n)
            c.set(x - 1, y, "#7a3ad8")
            c.set(x + 1, y, "#ff8a3a")
            c.set(x, y, "#fff4ff")
    for _ in range(14):
        a, r = rng.random() * 6.28, rng.randrange(3, 9)
        c.set(90 + round(r * math.cos(a)), 248 + round(r * math.sin(a) * 1.4), rng.choice(["#ffd0ff", "#ffb347", VIOLET]))
    label(c, 96, 256, "RIFT", "#e0c8ff", "#1a0a2a")
    shadow(c, 98, 240, 110, 250, 0.5)
    box(c, 98, 240, 110, 250, "#5a5040")
    box(c, 99, 241, 109, 249, "#8a7a5a")
    box(c, 99, 241, 109, 241, "#b0a07a")
    box(c, 101, 248, 104, 250, "#2a2418")
    for sx, sy in ((50, 236), (78, 234)):
        c.set(sx, sy, "#8a94a6")
        c.set(sx - 1, sy + 2, "#8a94a6")
        c.set(sx + 1, sy + 2, "#8a94a6")
        c.set(sx, sy + 1, "#8a94a6")
        c.set(sx, sy - 1, CYAN)
        c.glow(sx, sy - 1, 3, CYAN, 0.4)


def outer_walls(c):
    wall(c, 2, 24, 109, 27)
    wall(c, 2, 226, 109, 229)
    wall(c, 2, 24, 4, 229)
    wall(c, 107, 24, 109, 229)
    for x0, x1, y0, y1 in ((51, 61, 24, 27), (62, 74, 226, 229), (12, 24, 226, 229)):
        box(c, x0, y0, x1, y1, "#1a1e28")
        hazard(c, x0 - 1, y0, x0 - 1, y1)
        hazard(c, x1 + 1, y0, x1 + 1, y1)


def room_floors(c):
    tiles(c, 5, 28, 106, 225, "#262c3a", "#20252f")
    tiles(c, 51, 28, 61, 174, "#2c3240", "#232836", 4)
    for y in range(30, 172, 8):
        c.set(56, y, CYAN)
    tiles(c, 5, 28, 47, 73, "#1e2a3c", "#1a2232")
    tiles(c, 65, 28, 106, 73, "#2e2430", "#261e28")
    tiles(c, 5, 77, 47, 123, "#1e3034", "#1a282c")
    for y in range(77, 124):
        for x in range(65, 107):
            c.set(x, y, "#3a2440" if (x + y) % 5 else "#44304c")
    tiles(c, 5, 127, 47, 171, "#16223a", "#121c30")
    tiles(c, 65, 127, 106, 171, "#2c2c30", "#242428")
    tiles(c, 37, 175, 106, 225, "#283040", "#20262f", 8)
    for y in range(188, 226):
        for x in range(5, 34):
            c.set(x, y, "#2a1c1c" if (x // 3 + y // 3) % 2 else "#241818")


def interior_walls(c):
    for r in ((48, 28, 50, 59), (48, 71, 50, 99), (48, 111, 50, 149), (48, 161, 50, 174),
              (62, 28, 64, 59), (62, 71, 64, 99), (62, 111, 64, 149), (62, 161, 64, 174),
              (5, 74, 47, 76), (5, 124, 47, 126), (62, 74, 106, 76), (62, 124, 106, 126),
              (5, 172, 50, 174), (62, 172, 106, 174), (34, 175, 36, 205), (34, 219, 36, 225)):
        wall(c, *r)
    for y0, y1, x in ((60, 70, 48), (60, 70, 62), (100, 110, 48), (100, 110, 62), (150, 160, 48), (150, 160, 62)):
        box(c, x, y0 - 1, x + 2, y0 - 1, CYAN)
        box(c, x, y1 + 1, x + 2, y1 + 1, CYAN)
    hazard(c, 34, 206, 36, 206)
    hazard(c, 34, 218, 36, 218)


def console_room(c):
    shadow(c, 8, 29, 44, 37)
    box(c, 8, 29, 44, 37, "#3a4458")
    box(c, 8, 29, 44, 29, "#6a7690")
    for i, sx in enumerate(range(10, 42, 8)):
        box(c, sx, 30, sx + 6, 34, "#0a1420")
        col = [CYAN, LIME, AMBER, MAGENTA][i]
        for k in range(5):
            c.set(sx + 1 + k, 32 + (k * 3 + i) % 2 - (1 if k == 2 else 0), col)
        c.glow(sx + 3, 32, 6, col, 0.15)
    for k in range(12):
        c.set(12 + k * 2, 36, rng.choice([RED, AMBER, LIME, CYAN]))
    box(c, 41, 30, 44, 33, "#2a0a0a")
    disc(c, 42, 31, 1, RED)
    c.glow(42, 31, 8, RED, 0.45)
    for sx, sy in ((8, 47), (22, 47), (36, 47), (8, 58), (22, 58), (36, 58)):
        for yy in range(-1, 9):
            for xx in range(-1, 11):
                d = ((xx - 4.5) / 6) ** 2 + ((yy - 3.5) / 5) ** 2
                if 0.75 < d <= 1:
                    c.set(sx + xx, sy + yy, "#4a8ab0")
                elif d <= 0.75:
                    c.set(sx + xx, sy + yy, "#1a3044")
        c.set(sx + 4, sy + 8, CYAN)
    label(c, 7, 68, "CONSOLE")


def quarantine(c):
    for x0, x1 in ((65, 78), (81, 92), (95, 106)):
        box(c, x0, 28, x1, 45, "#3a1e28")
        for x in range(x0, x1 + 1):
            if x % 2 == 0:
                c.set(x, 46, MAGENTA)
            c.set(x, 45, "#ff9af0" if x % 3 else MAGENTA)
        c.glow((x0 + x1) // 2, 45, 7, MAGENTA, 0.25, ry=3)
        c.set(x0 + 1, 29, RED)
    for x0, x1 in ((79, 80), (93, 94)):
        box(c, x0, 28, x1, 45, "#5a6478")
    box(c, 86, 53, 104, 54, "#8a94a6")
    box(c, 86, 69, 104, 70, "#8a94a6")
    box(c, 103, 53, 104, 70, "#8a94a6")
    box(c, 86, 53, 87, 56, "#8a94a6")
    box(c, 86, 67, 87, 70, "#8a94a6")
    for x in range(88, 103, 3):
        box(c, x, 55, x, 68, "#2e2a36")
    for y in range(56, 68, 3):
        box(c, 88, y, 102, y, "#2e2a36")
    hazard(c, 65, 72, 106, 73)
    label(c, 66, 47, "QUARANTINE", "#ffb0e8", "#1a0410")


def cloning_bay(c):
    for x0, x1 in ((7, 17), (20, 31), (34, 45)):
        cx = (x0 + x1) // 2
        box(c, x0 - 1, 77, x1 + 1, 79, "#5a6478")
        for y in range(80, 95):
            for x in range(x0 + 1, x1):
                c.set(x, y, "#1a4a5a" if (x + y) % 3 else "#2a6a7a")
        for y in range(80, 95):
            c.set(x0, y, "#9ad8f0")
            c.set(x1, y, "#9ad8f0")
            if y % 4 == 0:
                c.set(cx + (y % 3) - 1, y, "#cfffff")
        c.glow(cx, 86, 8, CYAN, 0.25)
        box(c, x0 - 1, 95, x1 + 1, 96, "#5a6478")
        box(c, cx - 1, 95, cx + 1, 95, AMBER)
    for r in ((5, 77, 7, 95), (17, 77, 20, 95), (31, 77, 34, 95), (45, 77, 47, 95)):
        box(c, *r, "#3a4458")
        box(c, r[0], r[1], r[2], r[1], "#6a7690")
    shadow(c, 5, 111, 14, 123)
    box(c, 5, 111, 14, 123, "#2a3a44")
    box(c, 6, 112, 13, 122, "#3a8a9a")
    for y in range(113, 122, 2):
        c.set(7 + (y % 5), y, "#d0ffff")
    box(c, 6, 112, 13, 112, "#8ad8e8")
    c.glow(9, 117, 8, CYAN, 0.3)
    label(c, 16, 117, "CLONING", "#a8f0ff", "#06141a")


def lounge(c):
    shadow(c, 68, 77, 102, 82)
    box(c, 68, 77, 102, 82, "#6a3a7a")
    box(c, 68, 77, 102, 78, "#8a4a9a")
    for x in (79, 91):
        box(c, x, 79, x, 82, "#4a2458")
    box(c, 68, 77, 70, 84, "#5a2a6a")
    box(c, 100, 77, 102, 84, "#5a2a6a")
    box(c, 101, 92, 104, 93, "#2a2a30")
    box(c, 101, 94, 104, 98, "#ff6a3a")
    c.set(102, 95, "#ffd040")
    c.set(103, 97, "#ffd040")
    box(c, 101, 99, 104, 100, "#2a2a30")
    c.glow(102, 96, 10, "#ff8a3a", 0.35)
    shadow(c, 66, 116, 92, 123)
    box(c, 66, 116, 92, 123, "#2a3040")
    box(c, 66, 116, 92, 116, "#5a6478")
    for k, x in enumerate(range(68, 91, 3)):
        col = [LIME, MAGENTA, CYAN, AMBER, VIOLET][k % 5]
        box(c, x, 118, x, 120, col)
        c.set(x, 117, "#e8e8f0")
    c.glow(79, 119, 12, LIME, 0.12, ry=5)
    for rx, ry in ((86, 94), (74, 98)):
        disc(c, rx, ry, 3, "#5a3466")
    label(c, 80, 100, "LOUNGE", "#ffc8f0", "#1a0418")


def gallery(c):
    for y0, y1 in ((129, 146), (151, 170)):
        for y in range(y0, y1 + 1):
            for x in range(6, 41):
                c.set(x, y, "#123a5a" if (y - y0) > 2 else "#1e5a7a")
        for _ in range(16):
            c.set(rng.randrange(7, 40), rng.randrange(y0 + 2, y1), "#6ac8ff")
        for x in range(6, 41, 5):
            c.set(x, y1, "#2a6a3a")
            c.set(x, y1 - 1, "#3a8a4a")
        c.glow(23, (y0 + y1) // 2, 18, "#3a8aff", 0.18, ry=8)
    box(c, 5, 147, 42, 149, "#5a6478")
    for r in ((41, 127, 42, 132), (41, 143, 42, 149), (41, 149, 42, 154), (41, 165, 42, 171)):
        box(c, *r, "#9ad8f0")
    box(c, 41, 133, 41, 142, "#2a5a7a")
    box(c, 41, 155, 41, 164, "#2a5a7a")
    label(c, 7, 128, "GALLERY", "#a8d8ff", "#06101a")


def workshop(c):
    shadow(c, 68, 129, 92, 134)
    box(c, 68, 129, 92, 134, "#6a5a40")
    box(c, 68, 129, 92, 129, "#8a7a5a")
    for x, col in ((70, "#c0c0c8"), (75, RED), (80, CYAN), (86, AMBER), (90, "#c0c0c8")):
        box(c, x, 131, x + 1, 132, col)
    shadow(c, 98, 138, 106, 166)
    box(c, 98, 138, 106, 166, "#6a5a40")
    box(c, 98, 138, 98, 166, "#8a7a5a")
    for y in range(141, 164, 5):
        box(c, 100, y, 104, y + 1, rng.choice(["#8a94a6", LIME, "#c06a3a", CYAN]))
    disc(c, 74, 160, 5, "#3a4050")
    disc(c, 74, 160, 3, "#ffb347")
    disc(c, 74, 160, 1, "#fff4c0")
    c.glow(74, 160, 12, AMBER, 0.3)
    label(c, 67, 165, "SHOP", "#e0d0b0", "#141008")
    for k in range(6):
        c.set(80 + k * 2, 168, "#1a1a1e")


def gate_hall(c):
    for y in range(176, 222):
        for x in range(37, 64):
            if 37 <= x <= 63 and 180 <= y <= 220:
                c.set(x, y, "#2a3a4a" if (x // 4 + y // 4) % 2 else "#24323f")
    box(c, 37, 179, 63, 179, CYAN)
    box(c, 37, 221, 63, 221, CYAN)
    for sx, sy in ((39, 183), (51, 183), (39, 196), (51, 196), (39, 209), (51, 209)):
        for xx in range(-1, 11):
            c.set(sx + xx, sy + 9, "#4ac8e8" if xx % 2 else "#1a6a8a")
    label(c, 38, 214, "STAGING", "#a8f0ff", "#06141a")
    hazard(c, 62, 220, 74, 221)
    for r in ((70, 180, 74, 204), (105, 180, 106, 204)):
        shadow(c, *r)
        box(c, *r, "#4a5468")
        box(c, r[0], r[1], r[2], r[1], "#8a94a6")
        for y in range(r[1] + 3, r[3], 4):
            box(c, r[0] + (1 if r[2] - r[0] > 2 else 0), y, r[2] - (1 if r[2] - r[0] > 2 else 0), y, AMBER)
    for y in range(205, 212):
        w = 8 + (y - 205)
        box(c, 90 - w, y, 90 + w, y, "#3a4458" if y % 2 else "#4a5468")
    gate_ring(lambda x, y, col: c.set(76 + x, 179 + y, col), dormant=True)
    label(c, 68, 216, "JUMP GATE", "#e0c8ff", "#14081e")


def gate_ring(put, dormant):
    for j in range(26):
        for i in range(28):
            d = math.hypot(i + 0.5 - 14, j + 0.5 - 13)
            if 9 <= d <= 13.6:
                a = math.degrees(math.atan2(j + 0.5 - 13, i + 0.5 - 14)) % 360
                col = "#8a94a6" if d < 10.5 else "#5a6478" if d < 12.5 else "#2a3040"
                if 10.5 <= d < 12.5 and int(a) % 30 < 8:
                    col = "#5a4a30" if dormant else AMBER
                put(i, j, col)
            elif d < 9:
                if dormant:
                    put(i, j, "#0e0c16" if (i + j) % 2 else "#141220")
                else:
                    band = (d * 1.3 + math.atan2(j - 13, i - 14) * 1.5) % 3
                    put(i, j, ["#3a1a6a", "#6a3ab0", "#b48aff"][int(band)] if d > 2 else "#fff4ff")


def airlock(c):
    box(c, 5, 175, 33, 187, "#2a3040")
    for y in range(177, 187, 3):
        box(c, 6, y, 32, y + 1, "#4a5468")
    disc(c, 12, 181, 3, "#5a6478")
    disc(c, 26, 181, 3, "#5a6478")
    hazard(c, 5, 188, 33, 189)
    label(c, 7, 192, "TRASH", "#ffb0a0", "#200606")
    label(c, 7, 199, "AIRLOCK", "#ffb0a0", "#200606")
    for x in range(12, 25):
        c.set(x, 224, RED if x % 2 else "#6a1010")
    c.glow(18, 226, 8, RED, 0.3, ry=4)


def background():
    c = Canvas(W, H, "#05040a")
    exterior_top(c)
    exterior_bottom(c)
    room_floors(c)
    outer_walls(c)
    interior_walls(c)
    console_room(c)
    quarantine(c)
    cloning_bay(c)
    lounge(c)
    gallery(c)
    workshop(c)
    gate_hall(c)
    airlock(c)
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


def svg_px(w, h, px, path):
    rects = [f'<rect x="{x}" y="{y}" width="1" height="1" fill="{col}"/>' for (x, y), col in sorted(px.items(), key=lambda kv: (kv[0][1], kv[0][0]))]
    with open(path, "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" shape-rendering="crispEdges">{"".join(rects)}</svg>')


def sprites():
    S = f"{OUT}/sprites"
    svg([
        "...OOOO...",
        "..OgOOgO..",
        ".OOssssOO.",
        "OwwOssOwwO",
        "OwwwOOwwwO",
        "OWwwrwwwWO",
        ".OOOOOOOO.",
    ], {"O": "#141018", "g": "#ffb347", "s": "#e8c8a0", "w": "#eef2f8", "W": "#a8b4c4", "r": "#ff4fd8"}, f"{S}/bartender.svg")
    svg([
        "...OOOO...",
        "..OsssSO..",
        ".OOssssOO.",
        "OwwOssOwwO",
        "OwwwOOwwwO",
        "OWwwnwwwWO",
        ".OOOOOOOO.",
    ], {"O": "#141018", "s": "#a8e8f0", "S": "#d8ffff", "w": "#8ad0e0", "W": "#4a8aa0", "n": "#ffb347"}, f"{S}/chef.svg")
    svg([
        "..OO..",
        ".OrrO.",
        "OryrrO",
        "OOOOOO",
    ], {"O": "#141018", "r": "#ff3030", "y": "#fff0a0"}, f"{S}/bell.svg")
    svg([
        "...cccccc...",
        ".cc......cc.",
        "c.w.......c.",
        "cw........c.",
        "c..........c",
        "c..........c",
        ".c........c.",
        "..cc....cc..",
        "bbbbbbbbbbbb",
    ], {"c": "#7ae8ff", "w": "#ffffff", "b": "#2a6a8a"}, f"{S}/crate.svg")
    svg([
        "OOOO.",
        "OvvOO",
        "OvVvO",
        "OOOOO",
        ".Og..",
    ], {"O": "#3a4050", "v": "#7a3ad8", "V": "#e0c8ff", "g": "#8a94a6"}, f"{S}/capture.svg")
    svg([
        "OOOOO",
        "OccCO",
        "OcCcO",
        "OOOOO",
        ".OrO.",
    ], {"O": "#2a3040", "c": "#1a6a8a", "C": "#7ae8ff", "r": "#ff3a3a"}, f"{S}/scanner.svg")
    svg([
        "..a..",
        ".aaa.",
        "..g..",
        "..g..",
        ".ggg.",
    ], {"a": "#3ae0ff", "g": "#8a94a6"}, f"{S}/calibrator.svg")
    svg([
        ".n...",
        "nOO..",
        ".OO..",
        ".bbb.",
        ".bbb.",
    ], {"n": "#c8c8d0", "O": "#5a6478", "b": "#ffb347"}, f"{S}/polish.svg")
    px = {}
    gate_ring(lambda x, y, col: px.__setitem__((x, y), col), dormant=False)
    for x in range(2, 26):
        for y in range(0, 7):
            px[(x, y)] = "#141018" if y in (0, 6) or x in (2, 25) else "#e8d8b0"
    svg_px(28, 26, px, f"{S}/bus.svg")
    for old in ("car_blue", "car_white", "cigarette", "binoculars", "lookout"):
        p = f"{S}/{old}.svg"
        if os.path.exists(p):
            os.remove(p)


os.makedirs(f"{OUT}/sprites", exist_ok=True)
bg = background()
bg.save_ppm(f"{OUT}/world.ppm")
subprocess.run(["magick", f"{OUT}/world.ppm", "-filter", "point", "-resize", "400%", f"{OUT}/world.png"], check=True)
os.remove(f"{OUT}/world.ppm")
sprites()
print("ok")
