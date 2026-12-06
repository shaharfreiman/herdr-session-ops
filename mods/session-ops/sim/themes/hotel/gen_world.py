import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_lib"))
from pixel import Canvas, hexrgb, mix

OUT = sys.argv[1]
W, H = 112, 264
rng = random.Random(13)

WALL, WALL_D, WALL_L = "#3a3044", "#221a2a", "#5a4a66"
LINE = "#0e0a12"


def box(c, x0, y0, x1, y1, col):
    c.rect(x0, y0, x1 - x0 + 1, y1 - y0 + 1, col)


def noise(c, x0, y0, x1, y1, cols, weights=None):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c.set(x, y, rng.choices(cols, weights)[0] if weights else rng.choice(cols))


def shadow(c, x0, y0, x1, y1, t=0.45, d=1):
    c.shade(x0 + d, y0 + d, x1 - x0 + 1, y1 - y0 + 1, "#000000", t)


def wall(c, x0, y0, x1, y1):
    box(c, x0, y0, x1, y1, WALL)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (y % 3 == 0 and (x + y // 3 * 2) % 6 == 0) or rng.random() < 0.06:
                c.set(x, y, WALL_D)
    box(c, x0, y0, x1, y0, WALL_L)


def disc(c, cx, cy, r, col, edge=None):
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            d = dx * dx + dy * dy
            if d <= r * r:
                c.set(cx + dx, cy + dy, edge if edge and d > (r - 1) * (r - 1) else col)


def tiles(c, x0, y0, x1, y1, a, b, size=4):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c.set(x, y, a if ((x - x0) // size + (y - y0) // size) % 2 == 0 else b)


def planks(c, x0, y0, x1, y1, a, b, gap):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            c.set(x, y, gap if (y - y0) % 3 == 2 else (a if ((x + (y // 3) * 5) // 7) % 2 else b))


def label(c, x, y, s, col="#d8c8ff", sh="#0a0610"):
    c.text(x, y, s, col, shadow=sh)


def sky(c):
    for y in range(0, 10):
        for x in range(W):
            c.set(x, y, mix(hexrgb("#0a0818"), hexrgb("#1a1230"), y / 10))
    for _ in range(30):
        c.set(rng.randrange(W), rng.randrange(0, 9), rng.choice(["#ffffff", "#c8c8ff", "#8a8ab0"]))
    disc(c, 102, 4, 3, "#f0ecc8")
    c.set(101, 3, "#c8c4a0")
    c.set(103, 5, "#c8c4a0")
    c.glow(102, 4, 8, "#f0ecc8", 0.25)
    for bx, by in ((10, 3), (18, 6), (88, 2)):
        c.set(bx, by, "#000000")
        c.set(bx - 1, by - 1, "#000000")
        c.set(bx + 1, by - 1, "#000000")
    label(c, 26, 2, "THE GRAND GHOUL", "#9affb0", "#06200e")


def kitchen(c):
    tiles(c, 4, 14, 47, 49, "#1e2a22", "#16201a", 3)
    for x in range(5, 47, 4):
        c.rect(x, 14, 3, 2, "#4a3a2a")
        c.set(x + 1, 14, rng.choice(["#7affa0", "#ff7ad0", "#ffd04a", "#7ab8ff"]))
    for x0, y0, r in ((14, 30, 4), (27, 30, 4), (40, 30, 4)):
        shadow(c, x0 - r, y0 - r, x0 + r, y0 + r, 0.5)
        disc(c, x0, y0, r, "#0a0a0e", "#6a6a76")
        disc(c, x0, y0, r - 1, "#1a1a1e")
        disc(c, x0, y0, r - 2, "#3aff6a")
        c.set(x0 - 1, y0 - 1, "#e0ffe8")
        c.set(x0 + 1, y0 + 1, "#c8ffd0")
        c.set(x0, y0, "#1a8a3a")
        c.glow(x0, y0, 6, "#5aff8a", 0.22)
        for dx in (-r - 1, r + 1):
            c.set(x0 + dx, y0, "#6a6a76")
    box(c, 4, 40, 7, 49, "#3a2414")
    box(c, 5, 41, 6, 48, "#2a180c")
    c.set(6, 44, "#c9a24a")
    for y in range(36, 46):
        c.set(46, y, "#8a5a2a")
    for x in range(44, 48):
        c.set(x, 45, "#c9a24a")
    label(c, 17, 44, "KITCHEN", "#9affb0", "#06200e")


def ballroom(c):
    planks(c, 4, 54, 47, 109, "#3a2418", "#32200f", "#24160c")
    tiles(c, 14, 70, 41, 101, "#d8d0e0", "#1a1420", 3)
    c.shade(14, 70, 28, 32, "#4a2a6a", 0.25)
    shadow(c, 5, 55, 19, 64, 0.45, 2)
    c.bitmap(5, 55, [
        "OOOOOOOOOOOOOOO",
        "OkkkkkkkkkkkkkO",
        "OkLLLLLLLLLLLkO",
        "OkLkkkkkkkkkLkO",
        "OkLkkkkkkkkLkO.",
        "OkLkkkkkkkLkO..",
        "OkLLLLLLLLkO...",
        "OkkkkkkkkkO....",
        "OWBWBWWBWBO....",
        "OOOOOOOOOOO....",
    ], {"O": LINE, "k": "#1a1420", "L": "#3a3044", "W": "#f0f0f0", "B": "#141018"})
    box(c, 8, 65, 12, 66, "#3a2418")
    box(c, 36, 55, 46, 60, "#d8d0c8")
    box(c, 36, 60, 46, 60, "#a89a90")
    disc(c, 41, 57, 2, "#3aff6a", "#c8c8d0")
    c.glow(41, 57, 5, "#5aff8a", 0.3)
    c.glow(29, 86, 14, "#ffd88a", 0.28)
    for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4), (-3, -3), (3, 3), (-3, 3), (3, -3)):
        c.set(29 + dx, 86 + dy, "#ffe8a0")
    disc(c, 29, 86, 2, "#c9a24a")
    c.set(29, 86, "#fff4c8")
    label(c, 8, 103, "BALLROOM", "#ffd88a", "#2a1006")


def hall(c):
    box(c, 52, 14, 61, 109, "#2a1a24")
    box(c, 54, 23, 59, 109, "#6a1420")
    for y in range(23, 110, 4):
        c.set(54, y, "#c9a24a")
        c.set(59, y, "#c9a24a")
    for y in range(14, 23):
        box(c, 52, y, 61, y, "#4a3a3a" if y % 2 else "#2a2020")
    box(c, 52, 22, 61, 22, "#6a5a5a")
    c.text(54, 16, "UP", "#a89a90")


def rooms(c):
    box(c, 66, 28, 107, 49, "#2a1838")
    box(c, 66, 36, 107, 41, "#4a1a3a")
    for x in range(66, 108, 3):
        c.set(x, 36, "#c9a24a")
        c.set(x + 1, 41, "#c9a24a")
    wall(c, 66, 14, 107, 27)
    wall(c, 66, 50, 107, 68)
    nums = (("13", "237", "404"), ("666", "999", "42"))
    for row, (y0, y1, ny) in enumerate(((19, 27, 21), (50, 58, 52))):
        for i, cx in enumerate((73, 87, 101)):
            box(c, cx - 6, y0, cx + 5, y1, "#1a0e08")
            box(c, cx - 5, y0 + 1, cx + 4, y1 - 1, "#5a1a14")
            box(c, cx - 4, y0 + 2, cx + 3, y1 - 2, "#7a2a1c")
            n = nums[row][i]
            label(c, cx - 2 * len(n) + 1, ny, n, "#ffd88a", "#2a1006")
            c.set(cx + 3, y1 - 2 if row == 0 else y0 + 6, "#c9a24a")
    for x in range(68, 106, 14):
        c.glow(x + 6, 33, 5, "#ffb060", 0.18)


def gallery(c):
    box(c, 66, 69, 107, 109, "#2a0e16")
    for y in range(69, 110):
        for x in range(66, 108):
            if (x + y) % 5 == 0:
                c.set(x, y, "#3a121e")
    for x0, col in ((68, "#7a9ad0"), (78, "#c86a6a"), (88, "#9ac87a"), (98, "#c8a8e0")):
        box(c, x0, 64, x0 + 7, 68, "#c9a24a")
        box(c, x0 + 1, 65, x0 + 6, 67, col)
        c.set(x0 + 3, 66, "#f0ecc8")
        c.set(x0 + 4, 66, "#f0ecc8")
    for y0 in (74, 90):
        box(c, 104, y0, 107, y0 + 7, "#c9a24a")
        box(c, 105, y0 + 1, 106, y0 + 6, "#5a5a7a")
    box(c, 78, 88, 94, 91, "#8a1a2a")
    box(c, 78, 88, 94, 88, "#b02a3a")
    for x in (78, 94):
        box(c, x, 87, x, 92, "#c9a24a")
    label(c, 72, 104, "GALLERY", "#ffb0c0", "#200008")


def lobby(c):
    tiles(c, 4, 114, 107, 147, "#2a2632", "#1e1a26", 4)
    box(c, 18, 110, 34, 113, "#3a2418")
    box(c, 22, 134, 46, 147, "#5a1a24")
    box(c, 23, 135, 45, 146, "#7a2230")
    for x in range(23, 46, 3):
        c.set(x, 135, "#c9a24a")
        c.set(x, 146, "#c9a24a")
    box(c, 50, 140, 62, 151, "#7a2230")
    box(c, 4, 117, 7, 133, "#4a4048")
    box(c, 5, 120, 7, 130, "#141018")
    for y in range(121, 130):
        c.set(6, y, rng.choice(["#3aff6a", "#7affa0", "#1a8a3a"]))
    c.glow(9, 125, 8, "#5aff8a", 0.35)
    for x0, y0, x1, y1 in ((10, 119, 15, 124), (10, 128, 15, 133)):
        shadow(c, x0, y0, x1, y1)
        box(c, x0, y0, x1, y1, "#6a1420")
        box(c, x0 + 1, y0 + 1, x1 - 1, y1 - 1, "#8a2430")
    box(c, 40, 114, 45, 118, "#3a2414")
    box(c, 41, 114, 44, 116, "#c8c0a0")
    c.set(42, 115, "#141018")
    c.set(43, 115, "#141018")
    for x in range(66, 106, 4):
        c.set(x, 112, "#c9a24a")
        c.set(x, 113, "#a89a60")
    shadow(c, 68, 124, 107, 128, 0.5)
    box(c, 68, 124, 107, 128, "#3a2414")
    box(c, 68, 124, 107, 124, "#c9a24a")
    box(c, 68, 125, 107, 125, "#5a3a20")
    label(c, 70, 126, "CHECK-IN", "#ffd88a", "#1a0a04")
    c.bitmap(102, 123, [".yy.", "yyyy", "OOOO"], {"y": "#ffd04a", "O": "#8a6a20"})
    c.glow(104, 124, 5, "#ffd88a", 0.3)
    c.glow(57, 142, 10, "#ffd88a", 0.12)


def exterior(c):
    noise(c, 0, 151, W - 1, 263, ["#141a18", "#18201a", "#121614"])
    for y in range(152, 173):
        for x in range(W):
            c.set(x, y, "#2a2830" if (x // 3 + (y // 2) % 2) % 2 else "#24222a")
            if rng.random() < 0.08:
                c.set(x, y, "#1a1820")
    box(c, 0, 151, W - 1, 151, "#4a4652")
    box(c, 0, 173, W - 1, 174, "#4a4652")
    box(c, 50, 151, 62, 155, "#7a2230")
    for px in (44, 92):
        box(c, px, 152, px + 2, 154, "#8a8496")
        c.glow(px + 1, 152, 7, "#9affb0", 0.3)
        c.set(px + 1, 152, "#d8ffe0")
    for x in (8, 104):
        c.set(x, 162, "#9affb0")
        c.glow(x, 162, 10, "#9affb0", 0.25)


def graveyard(c):
    noise(c, 3, 177, 57, 227, ["#1e2a1e", "#1a2418", "#24301e", "#2a2a1e"])
    for x in range(2, 59):
        for y in (176, 226):
            if not (22 <= x <= 34 and y == 176):
                c.set(x, y, "#5a5a66")
                c.set(x, y + 1, "#2a2a32")
                if x % 3 == 0:
                    c.set(x, y - 1, "#8a8a96")
    for x in (2, 56):
        for y in range(176, 229):
            c.set(x, y, "#5a5a66")
            c.set(x + 1, y, "#2a2a32")
            if y % 3 == 0:
                c.set(x + 2 if x == 2 else x - 1, y, "#8a8a96")
    for gx in (21, 35):
        box(c, gx, 174, gx + 1, 178, "#8a8a96")
    for tx, ty in ((8, 186), (16, 186), (42, 186), (50, 186), (8, 197), (48, 198), (8, 210)):
        shadow(c, tx, ty, tx + 3, ty + 4, 0.5)
        box(c, tx, ty + 1, tx + 3, ty + 4, "#8a8a96")
        box(c, tx + 1, ty, tx + 2, ty, "#8a8a96")
        box(c, tx + 1, ty + 1, tx + 2, ty + 1, "#b0b0bc")
        c.set(tx + 1, ty + 3, "#4a4a52")
        c.set(tx + 2, ty + 3, "#4a4a52")
    box(c, 14, 199, 23, 204, "#3a2a1a")
    box(c, 15, 200, 22, 203, "#0a0604")
    c.glow(18, 201, 7, "#9affb0", 0.35)
    for x in range(14, 24):
        c.set(x, 198, "#5a3e22")
    box(c, 24, 200, 25, 202, "#5a3e22")
    c.set(24, 199, "#7a5432")
    shadow(c, 38, 211, 55, 225, 0.5, 2)
    box(c, 38, 211, 55, 225, "#5a5a66")
    box(c, 38, 211, 55, 212, "#8a8a96")
    box(c, 43, 213, 50, 225, "#2a2a32")
    box(c, 44, 214, 49, 224, "#141018")
    c.set(46, 211, "#c8c8d0")
    c.set(46, 210, "#c8c8d0")
    c.set(45, 210, "#c8c8d0")
    c.set(47, 210, "#c8c8d0")
    c.set(46, 209, "#c8c8d0")
    for x0 in (39, 51):
        box(c, x0, 214, x0 + 2, 224, "#6a6a76")
    label(c, 5, 219, "GRAVEYARD", "#c8c8d0", "#0a0a10")
    for _ in range(9):
        c.glow(rng.randrange(8, 52), rng.randrange(182, 224), rng.randrange(6, 11), "#c8d8d0", 0.12, ry=3)


def lawn(c):
    noise(c, 59, 175, W - 1, 225, ["#1c2a1a", "#203018", "#18241a"])
    for _ in range(40):
        c.set(rng.randrange(60, W), rng.randrange(176, 225), rng.choice(["#3a4a2a", "#4a3a2a"]))
    cx, cy, r = 98, 190, 5
    shadow(c, cx - r, cy - r, cx + r, cy + r, 0.5, 2)
    for ex, ey in ((-6, -3), (5, -5), (6, 3), (-3, 6), (1, -7), (-6, 4)):
        n = max(abs(ex), abs(ey))
        for k in range(n + 1):
            c.set(cx + round(ex * k / n), cy + round(ey * k / n), "#4a3424" if k < n - 1 else "#5a4430")
    for ex, ey, fx, fy in ((-4, -2, -5, -5), (3, -3, 6, -2), (4, 2, 4, 5), (-2, 4, 1, 6)):
        c.set(cx + fx, cy + fy, "#5a4430")
    disc(c, cx, cy, 1, "#2a1a10")
    c.set(cx + 5, cy - 6, "#000000")
    c.set(cx + 6, cy - 6, "#000000")
    for px, py in ((66, 182), (104, 210), (88, 220)):
        disc(c, px, py, 2, "#d86a1a", "#8a3a0a")
        c.set(px, py - 3, "#3a8a3a")
        c.set(px - 1, py, "#ffd04a")
        c.set(px + 1, py, "#ffd04a")
        c.glow(px, py, 5, "#ffa040", 0.25)
    cx, cy, r = 76, 204, 5
    shadow(c, cx - r, cy - r, cx + r, cy + r, 0.4)
    disc(c, cx, cy, r, "#2a8a5a", "#8a8a96")
    disc(c, cx, cy, 1, "#8a8a96")
    c.set(cx, cy - 1, "#c8c8d0")
    c.glow(cx, cy, 9, "#5affb0", 0.3)
    for x in range(59, W):
        if not 70 <= x <= 90:
            for y in range(226, 230):
                c.set(x, y, rng.choice(["#1a3a1e", "#14301a", "#224a26"]))
    c.text(84, 214, "LAWN", "#6a8a6a", shadow="#0a100a")


def station(c):
    for y in range(230, 246):
        for x in range(W):
            c.set(x, y, "#4a4652" if ((x // 6 + (y // 4)) % 2) else "#3e3a46")
            if (y - 230) % 4 == 0 or x % 6 == 0 and rng.random() < 0.5:
                c.set(x, y, "#34303c")
    for x in range(W):
        c.set(x, 244, "#c9a020" if x % 4 < 2 else "#1a1a1a")
        c.set(x, 245, "#2a2630")
    for y in range(246, H):
        for x in range(W):
            c.set(x, y, rng.choice(["#141216", "#1a161c", "#100e12"]))
    for x in range(0, W, 4):
        box(c, x, 248, x + 1, 257, "#3a2a1e")
    for y in (249, 255):
        box(c, 0, y, W - 1, y, "#8a8a96")
    for y in range(246, 260):
        for x in range(100, W):
            t = (x - 100) / 12
            if rng.random() < t:
                c.set(x, y, rng.choice(["#5affb0", "#2a8a6a", "#c8ffe8"]))
    c.glow(111, 252, 12, "#5affb0", 0.5, ry=8)
    label(c, 26, 259, "TO THE OTHER SIDE", "#9affb0", "#06200e")
    for lx in (12, 60, 100):
        box(c, lx, 231, lx, 233, "#2a2630")
        c.glow(lx, 231, 8, "#9affb0", 0.25)
        c.set(lx, 231, "#d8ffe0")


def background():
    c = Canvas(W, H, "#0a0810")
    sky(c)
    kitchen(c)
    ballroom(c)
    hall(c)
    rooms(c)
    gallery(c)
    lobby(c)
    exterior(c)
    graveyard(c)
    lawn(c)
    station(c)
    for x0, y0, x1, y1 in (
        (0, 10, 111, 13), (0, 10, 3, 150), (108, 10, 111, 150), (0, 148, 49, 150), (63, 148, 111, 150),
        (48, 14, 51, 33), (48, 47, 51, 73), (48, 93, 51, 110), (4, 50, 47, 53),
        (4, 110, 17, 113), (35, 110, 51, 113), (62, 14, 65, 31), (62, 47, 65, 81), (62, 95, 65, 110), (62, 110, 107, 113),
    ):
        wall(c, x0, y0, x1, y1)
    for x in range(66, 106, 4):
        c.set(x, 112, "#c9a24a")
    for x in range(64, 106, 3):
        c.set(x, 111, "#8a7a40")
    for x0, y0, x1, y1 in ((48, 34, 51, 46), (48, 74, 51, 92), (62, 32, 65, 46), (62, 82, 65, 94), (18, 110, 34, 113)):
        box(c, x0, y0, x1, y1, "#4a2a1a")
    box(c, 50, 148, 62, 150, "#4a2a1a")
    box(c, 49, 148, 49, 150, "#c9a24a")
    box(c, 63, 148, 63, 150, "#c9a24a")
    for _ in range(14):
        c.set(rng.randrange(0, W), rng.randrange(176, 226), "#d8ffa0")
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
        ".OOO.",
        "OcccO",
        "OgWgO",
        "OgggO",
        ".OOO.",
    ], {"O": "#c8d8e0", "c": "#8a5a2a", "g": "#3aff6a", "W": "#ffffff"}, f"{S}/jar.svg")
    svg([
        "..O..",
        ".OOO.",
        "OyYyO",
        "OyyyO",
        ".OOO.",
    ], {"O": "#4a4a52", "y": "#ffd04a", "Y": "#fff6c0"}, f"{S}/lantern.svg")
    svg([
        "pw.p.",
        ".pwp.",
        "..b..",
        "..b..",
        "..b..",
    ], {"p": "#8a4ab0", "w": "#e0c8f0", "b": "#6a4420"}, f"{S}/duster.svg")
    svg([
        ".OOO.",
        "OtttO",
        "OyyyO",
        "OtttO",
        "OOOOO",
    ], {"O": "#2a1a0e", "t": "#8a4a24", "y": "#c9a24a"}, f"{S}/trunk.svg")
    svg([
        ".OOOOOOOOOOOOOOOOOOOO.",
        "OrssssssssssssssssssLO",
        "OskkkkpppppppkwwkkkkhO",
        "OskwkkpPPPPPpkwwkkkkhO",
        "OskkkkpPPWPPpkwwkkkkhO",
        "OskwkkpPPPPPpkwwkkkkhO",
        "OskkkkpppppppkwwkkkkhO",
        "OrssssssssssssssssssLO",
        ".OOOOOOOOOOOOOOOOOOOO.",
    ], {"O": "#06040a", "s": "#8a8a96", "k": "#141018", "w": "#3a4a6a", "h": "#2a2a34", "p": "#5a2a6a", "P": "#3a1a4a", "W": "#c8c8d0", "r": "#c02030", "L": "#fff6c0"}, f"{S}/taxi.svg")
    svg([
        "..OOOOOOOOOOOOOOOO.OOOOOOOOOOOOOOOO.OOOOOOOOOO.......",
        ".OGGGGGGGGGGGGGGGGOGGGGGGGGGGGGGGGGOOkkkkkkkkkO..OO..",
        ".OGGGGGGGGGGGGGGGGOGwGwGwGwGwGwGwGGOOkkkkkkkkkkOOccO.",
        ".OGGGGGGGGGGGGGGGGOGGGGGGGGGGGGGGGGOOkkggggkkkkkkkkO.",
        "OOGGGGGGGGGGGGGGGGOGGGGGGGGGGGGGGGGOOkkgYYgkkkkkkkkLL",
        "OOGGGGGGGGGGGGGGGGOGGGGGGGGGGGGGGGGOOkkgYYgkkkkkkkkLL",
        ".OGGGGGGGGGGGGGGGGOGGGGGGGGGGGGGGGGOOkkggggkkkkkkkkO.",
        ".OGGGGGGGGGGGGGGGGOGwGwGwGwGwGwGwGGOOkkkkkkkkkkOOccO.",
        ".OGGGGGGGGGGGGGGGGOGGGGGGGGGGGGGGGGOOkkkkkkkkkO..OO..",
        "..OOOOOOOOOOOOOOOO.OOOOOOOOOOOOOOOO.OOOOOOOOOO.......",
        "...rr.......rr.......rr.......rr.....rr....rr........",
    ], {"O": "#0e1418", "G": "#d8f0e0", "w": "#5aff8a", "k": "#1a1a22", "g": "#3a8a5a", "Y": "#9affb0", "c": "#c8ffe0", "L": "#e8fff0", "r": "#c02030"}, f"{S}/bus.svg")


os.makedirs(f"{OUT}/sprites", exist_ok=True)
bg = background()
bg.save_ppm(f"{OUT}/world.ppm")
subprocess.run(["magick", f"{OUT}/world.ppm", "-filter", "point", "-resize", "400%", f"{OUT}/world.png"], check=True)
os.remove(f"{OUT}/world.ppm")
sprites()
print("ok")
