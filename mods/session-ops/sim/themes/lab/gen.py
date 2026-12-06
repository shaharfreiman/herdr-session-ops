import math
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_lib"))
from pixel import Canvas, hexrgb, mix
from topdown import shadow

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
os.makedirs(f"{OUT}/sprites", exist_ok=True)

W, H = 112, 264
ROUND = [(30, 100), (80, 82), (26, 132), (54, 134), (90, 136), (22, 164), (56, 166), (92, 170), (26, 196), (64, 196)]
HIGH = [(98, 96), (84, 108), (100, 118), (98, 186), (100, 204)]
ALLEY, ALLEY_SPECK = "#16141e", "#221e2c"
WALK, WALK_LINE, CURB = "#33303e", "#26232f", "#4a4658"
CONCRETE, JOINT = "#2e3236", "#23272b"
WALL, RIB = "#1e242c", "#2c3540"
STEEL, STEEL_HI, STEEL_LO = "#5a626e", "#8a94a2", "#343a44"
CYAN, AMBER, MAGENTA, LIME, RIFT = "#3ae0ff", "#ffb347", "#ff4fd8", "#b8ff4a", "#ff6a3a"


def disc(c, cx, cy, r, color):
    for yy in range(-r, r + 1):
        for xx in range(-r, r + 1):
            if xx * xx + yy * yy <= r * r + r * 0.3:
                c.set(cx + xx, cy + yy, color)


def ring(c, cx, cy, r, color):
    for yy in range(-r, r + 1):
        for xx in range(-r, r + 1):
            d = xx * xx + yy * yy
            if (r - 1) ** 2 + (r - 1) * 0.3 < d <= r * r + r * 0.3:
                c.set(cx + xx, cy + yy, color)


def ellipse(c, cx, cy, rx, ry, color):
    for yy in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for xx in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1:
                c.set(xx, yy, color)


def cable(c, pts, color):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            c.set(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), color)


def stain(c, rng, cx, cy, rx, ry):
    for yy in range(cy - ry, cy + ry + 1):
        for xx in range(cx - rx, cx + rx + 1):
            d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 + rng.random() * 0.35
            if d < 1:
                c.set(xx, yy, mix(c.get(xx, yy), hexrgb("#0e1012"), 0.55 if d < 0.6 else 0.3))
    c.set(cx - 1, cy, mix(hexrgb("#6a3aa8"), hexrgb(CONCRETE), 0.4))
    c.set(cx, cy, mix(hexrgb("#2a8a8a"), hexrgb(CONCRETE), 0.4))
    c.set(cx + 1, cy, mix(hexrgb("#8a7a2a"), hexrgb(CONCRETE), 0.5))


def floor(c, rng, ix, iy, iw, ih):
    c.rect(ix, iy, iw, ih, CONCRETE)
    for _ in range(700):
        x, y = ix + rng.randrange(iw), iy + rng.randrange(ih)
        c.set(x, y, mix(hexrgb(CONCRETE), (255, 255, 255) if rng.random() < 0.45 else (0, 0, 0), 0.07))
    for y in range(iy + 22, iy + ih, 24):
        c.rect(ix, y, iw, 1, JOINT)
    for x in range(ix + 24, ix + iw, 25):
        c.rect(x, iy, 1, ih, JOINT)
    for x, y, n in ((70, 120, 5), (18, 150, 4), (40, 182, 6), (84, 150, 3)):
        for k in range(n):
            c.set(x + k, y + (k * 7) % 3, "#1a1d20")


def corrugated_wall(c, bx, by, bw, bh):
    c.rect(bx, by, bw, bh, WALL)
    for x in range(bx, bx + bw, 3):
        c.rect(x, by, 1, bh, RIB)
    for y in range(by, by + bh, 3):
        c.rect(bx, y, 4, 1, RIB)
        c.rect(bx + bw - 4, y, 4, 1, RIB)
    for x, y in ((3, 60), (3, 140), (107, 30), (107, 120), (107, 190), (3, 200)):
        c.rect(x, y, 2, 6, "#4a2a1a")
        c.set(x, y + 1, "#7a4a2a")


def vat(c, rng, kx):
    cx, cy = kx + 4, 10
    c.glow(cx, cy, 10, CYAN, 0.3, ry=6)
    ellipse(c, cx, cy + 1, 5.6, 3.6, "#06080c")
    ellipse(c, cx, cy, 5.6, 3.6, STEEL)
    ellipse(c, cx, cy, 4.6, 2.8, "#0e3a44")
    ellipse(c, cx, cy, 3.8, 2.2, "#1a9aaa")
    c.rect(cx - 1, cy - 1, 3, 2, "#a8e0c0")
    c.set(cx - 1, cy - 1, "#e8fff0")
    c.set(cx - 1, cy, "#14101a")
    c.set(cx + 1, cy, "#14101a")
    for bx, by in ((cx + 3, cy - 1), (cx - 3, cy + 1), (cx + 2, cy + 2), (cx - 2, cy - 2)):
        c.set(bx, by, "#bff8ff")
    c.set(cx - 4, cy - 2, STEEL_HI)
    c.set(cx - 5, cy, STEEL_HI)


def bench_top(c, rng, x, y, w):
    c.rect(x, y, w, 4, STEEL)
    c.rect(x, y, w, 1, STEEL_HI)
    c.rect(x, y + 3, w, 1, STEEL_LO)
    for k in range(x + 2, x + w - 2, 4):
        col = rng.choice([LIME, CYAN, MAGENTA, AMBER, "#e8e8f0"])
        c.set(k, y + 1, "#c8d8e8")
        c.set(k, y + 2, col)
    c.rect(x + w - 6, y + 1, 4, 2, "#20262e")
    c.set(x + w - 5, y + 1, LIME)


def workbench(c, rng):
    c.rect(8, 53, 88, 6, "#4a4038")
    c.rect(8, 53, 88, 1, "#7a6a58")
    c.rect(8, 58, 88, 1, "#24201c")
    for x in range(10, 94, 6):
        c.set(x, 57, "#3a322a")
    c.rect(10, 54, 6, 3, "#c8c0b0")
    c.set(11, 55, "#5a7ab0")
    c.set(13, 55, "#5a7ab0")
    c.rect(20, 54, 2, 3, "#c03020")
    c.rect(22, 55, 4, 1, STEEL_HI)
    c.set(26, 55, "#ffe080")
    c.glow(26, 55, 4, "#ff9a3a", 0.5)
    c.rect(32, 54, 5, 3, "#2a3038")
    c.rect(33, 55, 3, 1, LIME)
    c.set(40, 54, "#e8e8f0")
    c.set(41, 55, CYAN)
    c.set(40, 56, "#e8e8f0")
    c.rect(46, 54, 7, 3, "#5a4a30")
    c.rect(47, 55, 5, 1, "#8a6a40")
    for x, col in ((56, MAGENTA), (58, LIME), (60, CYAN)):
        c.set(x, 54, "#e8e8f0")
        c.set(x, 55, col)
        c.set(x, 56, col)
    c.rect(64, 54, 6, 3, "#1a1e24")
    c.rect(65, 55, 4, 1, "#3aff9a")
    c.rect(74, 54, 3, 3, "#8a8a92")
    c.set(75, 55, "#3a3a44")
    c.rect(80, 55, 8, 1, "#b0642a")
    c.set(88, 55, "#ffd06a")
    c.rect(90, 54, 4, 3, "#e8d8a0")
    c.set(91, 55, "#5a4a30")
    c.set(92, 56, "#5a4a30")
    c.rect(96, 42, 10, 17, "#3a3a44")
    c.rect(96, 42, 1, 17, "#5a5a68")
    for y in range(44, 58, 4):
        c.rect(98, y, 7, 3, "#2a2a32")
        c.rect(100, y + 1, 3, 1, STEEL_HI)
    c.rect(97, 49, 4, 3, "#e8c020")
    c.rect(98, 48, 2, 1, "#ff3030")
    for i in range(8):
        sx = 12 + i * 11
        disc(c, sx, 63, 2, "#24282e")
        ring(c, sx, 63, 2, STEEL)
        c.set(sx, 63, "#e8c020")
        c.set(sx - 1, 62, STEEL_HI)


def accelerator(c):
    c.glow(57, 95, 14, MAGENTA, 0.3, ry=24)
    c.rect(50, 76, 14, 38, "#1a1a22")
    c.rect(51, 77, 12, 36, STEEL_LO)
    c.rect(51, 77, 1, 36, STEEL)
    c.rect(54, 79, 6, 32, "#120a1a")
    c.rect(55, 79, 4, 32, "#3a1048")
    for y in range(80, 110):
        c.set(56 + (y // 3) % 2, y, "#ff7ae8" if y % 5 else "#ffffff")
    for y in range(78, 112, 6):
        c.rect(52, y, 10, 2, "#b0642a")
        c.rect(52, y, 10, 1, "#e8944a")
    c.rect(53, 76, 8, 2, "#2a2a34")
    c.rect(53, 112, 8, 2, "#2a2a34")
    c.set(56, 77, CYAN)
    c.set(57, 113, CYAN)
    c.set(62, 80, "#ff3030")
    c.set(62, 106, LIME)


def console(c):
    c.glow(11, 79, 13, "#ffb347", 0.32)
    c.rect(6, 72, 10, 15, "#2a2e36")
    c.rect(6, 72, 10, 1, "#4a505c")
    ellipse(c, 11, 75, 3.6, 2.3, "#c8ccd4")
    ellipse(c, 11, 75, 2.4, 1.3, "#8a909c")
    c.set(11, 75, "#ff3030")
    c.set(10, 74, "#ffffff")
    c.rect(7, 79, 8, 4, "#0a1a10")
    for x, y in ((7, 81), (8, 80), (9, 81), (10, 82), (11, 81), (12, 80), (13, 81), (14, 82)):
        c.set(x, y, "#ffc84a")
    c.set(7, 84, "#ff3030")
    c.set(9, 84, LIME)
    c.set(11, 84, CYAN)
    c.set(13, 84, "#ffc84a")
    c.rect(7, 85, 8, 1, "#141820")
    c.set(14, 84, "#c8ccd4")
    c.rect(6, 86, 10, 1, "#141820")


def crate(c, rng, tx, ty, k):
    shadow(c, tx - 5, ty - 5, 11, 11, True)
    c.rect(tx - 5, ty - 5, 11, 11, "#1c140c")
    c.rect(tx - 4, ty - 4, 9, 9, "#6a4a28")
    for y in (ty - 2, ty + 1):
        c.rect(tx - 4, y, 9, 1, "#4a321a")
    c.rect(tx - 4, ty - 4, 9, 1, "#8a6a3a")
    cable(c, [(tx - 4, ty - 4), (tx + 4, ty + 4)], "#4a321a")
    glow = [LIME, MAGENTA, CYAN][k % 3]
    c.set(tx, ty, glow)
    c.set(tx + 1, ty - 1, mix(hexrgb(glow), (255, 255, 255), 0.5))
    c.set(tx - 1, ty + 1, glow)
    c.glow(tx, ty, 7, glow, 0.35)


def reactor(c, tx, ty, k):
    shadow(c, tx - 5, ty - 5, 11, 11, True)
    disc(c, tx, ty, 5, "#14181e")
    disc(c, tx, ty, 4, "#4a525e")
    ring(c, tx, ty, 4, "#6a7482")
    for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4)):
        c.set(tx + dx, ty + dy, "#e8c020")
    disc(c, tx, ty, 2, "#0a1a14")
    core = [LIME, CYAN, AMBER][k % 3]
    c.set(tx, ty, "#ffffff")
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        c.set(tx + dx, ty + dy, core)
    c.glow(tx, ty, 8, core, 0.4)


def jar(c, tx, ty, k):
    shadow(c, tx - 3, ty - 3, 7, 7, True)
    liquid = ["#6ac83a", "#c85ab8", "#3ab8c8", "#d8a83a", "#8a6ae8"][k % 5]
    c.glow(tx, ty, 6, liquid, 0.3)
    disc(c, tx, ty, 3, "#141018")
    ring(c, tx, ty, 3, "#b8c8d0")
    disc(c, tx, ty, 2, liquid)
    c.set(tx - 2, ty - 1, "#e8f8ff")
    c.set(tx, ty, "#ffffff")
    c.set(tx - 1, ty, "#ffffff")
    c.set(tx, ty - 1, "#ffffff")
    c.set(tx, ty, "#141018")


def garage_door(c):
    c.rect(48, 212, 16, 6, "#1a1e24")
    c.rect(50, 214, 12, 4, "#4a4e58")
    for y in (214, 216):
        c.rect(50, y, 12, 1, "#6a707c")
    for x in range(50, 62, 2):
        c.set(x, 217, "#e8c020")
        c.set(x + 1, 217, "#141018")
    c.glow(56, 218, 16, "#ffb347", 0.4, ry=8)


def portal(c, rng):
    cx, cy = 4, 220
    c.glow(cx, cy, 14, RIFT, 0.5, ry=16)
    c.glow(cx, cy, 7, "#ffb070", 0.5, ry=10)
    for yy in range(cy - 9, cy + 10):
        half = 3.6 * math.sqrt(max(0, 1 - ((yy - cy) / 9.5) ** 2))
        for xx in range(round(cx - half), round(cx + half) + 1):
            edge = abs(xx - cx) > half - 1.1
            inner = "#3a0a1e" if (xx * 3 + yy) % 4 else "#a02a4a"
            c.set(xx, yy, ("#ffd070" if yy % 3 == 0 else "#ff5a2a") if edge else inner)
    for dx, dy in ((0, -5), (1, -1), (-1, 3), (0, 6), (1, 2)):
        c.set(cx + dx, cy + dy, "#ffe0a0")
    for dx, dy in ((6, -8), (7, 1), (5, 8), (8, -3), (6, 5), (-4, -9)):
        c.set(cx + dx, cy + dy, "#ffb070")


def jump_pad(c):
    c.rect(64, 216, 44, 2, "#123040")
    c.rect(64, 216, 44, 1, CYAN)
    for x in range(66, 106, 6):
        c.set(x, 217, "#bff8ff")
        c.set(x + 1, 217, "#7ff0ff")
    c.glow(86, 217, 24, CYAN, 0.22, ry=4)


def street(c, rng):
    c.rect(0, 0, W, H, ALLEY)
    for _ in range(900):
        c.set(rng.randrange(W), rng.randrange(H), mix(hexrgb(ALLEY), (255, 255, 255) if rng.random() < 0.5 else (0, 0, 0), 0.08))
    for y0, y1 in ((218, 226), (252, 264)):
        c.rect(0, y0, W, y1 - y0, WALK)
        for x in range(0, W, 8):
            c.rect(x, y0, 1, y1 - y0, WALK_LINE)
    c.rect(0, 225, W, 1, CURB)
    c.rect(0, 252, W, 1, CURB)
    for x in range(2, W, 14):
        c.rect(x, 239, 7, 1, "#5a4a7a")
    for k in range(30, 45, 3):
        c.rect(k, 226, 2, 26, "#3a3648")
    for gx, gy in ((84, 244), (20, 232)):
        ellipse(c, gx, gy, 4, 1.6, "#1e3a1a")
        ellipse(c, gx, gy, 2.6, 1, "#3a8a2a")
        c.set(gx - 1, gy, "#b8ff4a")
        c.glow(gx, gy, 6, LIME, 0.2, ry=3)
    c.rect(96, 230, 5, 5, "#0a0a10")
    c.rect(97, 231, 3, 3, "#24222e")
    c.set(98, 232, "#ff4fd8")
    c.rect(2, 252, 26, 1, "#7ab8e8")
    c.text(4, 258, "SAUCER", "#3a6a9a")
    ellipse(c, 15, 247, 9, 2.5, "#1a2a3a")
    ellipse(c, 15, 247, 9, 2.5, "#1a2a3a")
    for x in range(8, 23, 3):
        c.set(x, 247, "#3a6a9a")


def background():
    rng = random.Random(7)
    c = Canvas(W, H, bg=ALLEY)
    street(c, rng)

    shadow(c, 2, 4, 108, 214, True, 2, 2)
    corrugated_wall(c, 2, 4, 108, 214)
    ix, iy, iw, ih = 6, 8, 100, 206
    floor(c, rng, ix, iy, iw, ih)
    for cx, cy, rx, ry in ((40, 120, 6, 3), (76, 160, 5, 3), (14, 186, 4, 2), (84, 196, 3, 2), (42, 150, 3, 2), (70, 106, 3, 2)):
        stain(c, rng, cx, cy, rx, ry)
    cable(c, [(16, 86), (20, 92), (40, 92), (48, 96), (50, 96)], "#b0642a")
    cable(c, [(16, 87), (22, 120), (38, 124), (44, 150), (60, 152), (76, 150), (88, 158)], "#141018")
    cable(c, [(64, 100), (72, 100), (74, 116), (96, 128), (103, 128)], "#8a2a3a")
    cable(c, [(64, 110), (68, 140), (80, 182), (96, 196)], "#2a5a8a")
    for x, y in ((36, 112), (72, 128), (14, 140), (44, 184), (82, 120)):
        c.set(x, y, "#8a94a2")
        c.set(x + 1, y, "#5a626e")
    for x in range(8, 104, 4):
        c.set(x, 210, "#e8c020")
        c.set(x + 1, 210, "#e8c020")
    c.glow(52, 56, 56, AMBER, 0.12, ry=20)
    c.glow(56, 160, 60, "#7a5cff", 0.06, ry=56)

    for y in range(8, 34, 4):
        for x in range(6, 106, 4):
            c.rect(x, y, 4, 4, "#2a3a44" if ((x + y) // 4) % 2 else "#22303a")
    for y in range(8, 34, 4):
        c.rect(6, y, 100, 1, "#1a242c")
    c.rect(6, 8, 100, 6, "#141a20")
    for kx in (10, 24, 72, 86):
        vat(c, rng, kx)
    cable(c, [(14, 15), (14, 18), (30, 18), (30, 15)], "#1a3a44")
    cable(c, [(76, 15), (76, 18), (92, 18), (92, 15)], "#1a3a44")
    bench_top(c, rng, 12, 24, 22)
    bench_top(c, rng, 72, 24, 22)
    c.rect(2, 16, 4, 10, "#0e1216")
    c.rect(2, 16, 4, 1, "#e8c020")
    c.rect(2, 25, 4, 1, "#e8c020")
    c.text(80, 29, "CLONES", "#3a6a7a")

    c.rect(6, 34, 100, 8, "#14181e")
    c.rect(44, 34, 20, 8, "#2a2e36")
    for x in range(44, 64, 2):
        c.set(x, 34, "#e8c020")
        c.set(x + 1, 34, "#141018")
    c.rect(44, 38, 20, 2, "#5a626e")
    c.rect(44, 38, 20, 1, "#8a94a2")
    c.rect(44, 41, 20, 1, "#0a0c10")
    for k in list(range(8, 42, 3)) + list(range(66, 94, 3)):
        col = rng.choice([LIME, CYAN, MAGENTA, AMBER, "#e8e8f0", "#ff6a3a", "#8a6ae8"])
        c.set(k, 36, "#a8c8d0")
        c.set(k, 37, col)
        c.set(k + 1, 37, mix(hexrgb(col), (0, 0, 0), 0.3))
        c.set(k, 39, rng.choice([LIME, CYAN, "#e8e8f0", AMBER]))
    c.text(45, 35, "CHUTE", "#7ff0ff")

    workbench(c, rng)
    accelerator(c)
    console(c)

    for k, (tx, ty) in enumerate(ROUND):
        if k % 2:
            reactor(c, tx, ty, k)
        else:
            crate(c, rng, tx, ty, k)
    for k, (tx, ty) in enumerate(HIGH):
        jar(c, tx, ty, k)

    garage_door(c)
    c.rect(38, 219, 10, 3, "#3a4048")
    c.rect(38, 219, 10, 1, "#6a7480")
    c.set(39, 222, "#1a1e24")
    c.set(46, 222, "#1a1e24")
    jump_pad(c)
    portal(c, rng)
    for lx in (8, 56, 104):
        c.glow(lx, 221, 18, "#c8b0ff", 0.5, ry=12)
        c.rect(lx - 1, 219, 3, 3, "#f0e8ff")
        c.set(lx, 220, "#ffffff")
    c.glow(56, 6, 34, CYAN, 0.35, ry=5)
    c.rect(34, 3, 44, 6, "#0a0e14")
    c.text(36, 4, "THE LAB", "#d8fbff", shadow="#1a9ab8")
    return c


def svg(rows, palette, path):
    h, w = len(rows), max(len(r) for r in rows)
    assert all(len(r) == w for r in rows), (path, [len(r) for r in rows])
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


def dk(c, t=0.3):
    return hexs(mix(hexrgb(c), (0, 0, 0), t))


def lt(c, t=0.45):
    return hexs(mix(hexrgb(c), (255, 255, 255), t))


INK = "#141018"
EYE, PUPIL = "#fff6e0", "#14101a"

PEOPLE = {
    "rc_0": ([
        "...OOOO...",
        "..OrrrrO..",
        ".OrwwwwgO.",
        "OrrwkkwrrO",
        "OrrrwwrrrO",
        "ORgrrrrrRO",
        ".OOOOOOOO.",
    ], {"r": "#d8402a", "g": "#ffa040"}),
    "rc_1": ([
        "..OOOOOO..",
        ".OooggooO.",
        "OowkoowkoO",
        "OooooooooO",
        "OoOooooOoO",
        "OoOoOOoOoO",
        ".O.O..O.O.",
    ], {"o": "#f07a2a", "g": "#ffc070"}),
    "rc_2": ([
        "h........h",
        ".OhOOOOhO.",
        ".OrrrrrrO.",
        "OrryrryrrO",
        "OrrOwwOrrO",
        "ORrrrrrrRO",
        ".OOOOOOOO.",
    ], {"r": "#b0202a", "h": "#f0d8a8", "y": "#ffe040"}),
    "rc_3": ([
        "..OOOOOO..",
        ".OmmlmmmO.",
        "OmlmmmlmmO",
        "OmymmmmymO",
        "OmmlllllmO",
        "OMmmmlmmMO",
        ".OOOOOOOO.",
    ], {"m": "#5a2a20", "l": "#ff7a20", "y": "#ffe060"}),
    "rc_4": ([
        "...OOOO...",
        "..OppppO..",
        ".OkpkkpkO.",
        "OppkppkppO",
        "OpppwwpppO",
        "OpOpOOpOpO",
        ".O.O..O.O.",
    ], {"p": "#e8506a", "k": "#2a0a14"}),
    "rc_5": ([
        ".OOOOOOOO.",
        ".OrorororO",
        "OOkrrrrkO.",
        ".OrrrrrrrO",
        "OOrrwwrrO.",
        ".OoRoRoRoO",
        "..OOOOOOOO",
    ], {"r": "#ff3a3a", "o": "#ffa030"}),
    "cmt_0": ([
        "..OOOOOO..",
        ".OggggggO.",
        "OgwkggwkgO",
        "OgkkggkkgO",
        ".OggggggO.",
        "OccOggOccO",
        ".OOOOOOOO.",
    ], {"g": "#9ab8d8", "k": "#10142a", "c": "#3a7ad8"}),
    "cmt_1": ([
        "..OOOOOO..",
        ".OjJjjJjO.",
        "OjjkjjkjjO",
        "OjjjjjjjjO",
        ".OOOOOOOO.",
        ".j.j..j.j.",
        "..j.jj.j..",
    ], {"j": "#5ae0ff", "J": "#d8fcff", "k": "#0a2a40"}),
    "cmt_2": ([
        "....yO....",
        "..OOOOOO..",
        ".ObbbbbbO.",
        ".OblbblbO.",
        "OObaaaabOO",
        "ObbbbbbbbO",
        ".OOOOOOOO.",
    ], {"y": "#bff8ff", "b": "#4a6ab8", "l": "#7fffff", "a": "#203050"}),
    "cmt_3": ([
        "....OO....",
        "...OiIO...",
        "..OiIiiO..",
        ".OikiikiO.",
        "OiiiIiiiiO",
        ".OIiiiiIO.",
        "..OOOOOO..",
    ], {"i": "#6ac0f0", "I": "#e8ffff", "k": "#0a1a3a"}),
    "cmt_4": ([
        "..w..w..w.",
        "..O..O..O.",
        ".OtttttttO",
        "OttttttttO",
        "OtTtTtTttO",
        ".OttttttO.",
        "..OOOOOO..",
    ], {"w": "#ffffff", "t": "#2a9ac8", "T": "#8ae0ff"}),
    "cmt_5": ([
        "..OOOOOO..",
        ".OdbbbbdO.",
        "OdbBbbBbdO",
        "OdbbBBbbdO",
        "OddddddddO",
        "OmlmmmmlmO",
        ".OOOOOOOO.",
    ], {"d": "#a8d8ff", "b": "#b89ae8", "B": "#7a5ac8", "m": "#3a4a7a", "l": "#7fd6ff"}),
    "walker_0": ([
        "...OOOO...",
        "..OyyyyO..",
        ".OykykykO.",
        "OccOyyOccO",
        "OcccOOcccO",
        "OCccccccCO",
        ".OOOOOOOO.",
    ], {"y": "#e8d040", "c": "#6a4a8a", "k": "#1a1410"}),
    "walker_1": ([
        ".OOOOOOOO.",
        "OmwmmmwmmO",
        "OmmmwmmmwO",
        ".OOskksOO.",
        "OcccsscccO",
        "OCccccccCO",
        ".OOOOOOOO.",
    ], {"m": "#8a4ab0", "w": "#f0e8f8", "s": "#e8d8b0", "k": "#1a1410", "c": "#5a6a4a"}),
    "walker_2": ([
        "...OOOO...",
        "..OgggggO.",
        ".OgkggkgO.",
        "OccOggOccO",
        "OcccOOcccO",
        "OCccccccCO",
        ".OOOOOOOO.",
    ], {"g": "#6ac84a", "k": "#102010", "c": "#8a7a52"}),
    "bartender": ([
        "w.w.ww.w.w",
        "OwOwwwwOwO",
        ".OwyOOywO.",
        "OccOssOccO",
        "OcxcOOcxcO",
        "OCccccccCO",
        ".OOOOOOOO.",
    ], {"w": "#f4f4ff", "y": "#ffb030", "s": "#f0c8a0", "c": "#3a8a4a", "x": "#e8e8f0"}),
    "chef": ([
        "...OOOO...",
        "..OsHssO..",
        ".OOssssOO.",
        "OccOssOccO",
        "OcccOOcccO",
        "OCcnnccCCO",
        ".OOOOOOOO.",
    ], {"s": "#a8e0c0", "H": "#e8fff0", "c": "#d0e4f0", "n": "#3a8ad0"}),
    "promoter": ([
        "...OOOO...",
        "..OvvvvO..",
        ".OOVVVVOO.",
        "OccOvvOccO",
        "OcccOOcOxO",
        "OCcccccOxO",
        ".OOOOOOOOO",
    ], {"v": "#5a4a6a", "V": "#ff9af0", "c": "#c88a2a", "x": "#9aff7a"}),
    "driver": ([
        "...OOOO...",
        "..OdddDO..",
        ".OOdggdOO.",
        "OccOddOccO",
        "OcccOOcccO",
        "OCccccccCO",
        ".OOOOOOOO.",
    ], {"d": "#a8e0ff", "D": "#ffffff", "g": "#8ad86a", "c": "#b8b8c8"}),
    "lookout": ([
        "...OOOO...",
        "..OhhhhO..",
        ".OOgOOgOO.",
        "OccOhhOccO",
        "OcccOOcccO",
        "OCccccccCO",
        ".OOOOOOOO.",
    ], {"h": "#3a3a48", "g": "#ff9af0", "c": "#4a5a3a"}),
}


def person_svgs():
    for name, (rows, pal) in PEOPLE.items():
        full = {"O": INK, "w": EYE, "k": PUPIL}
        full.update(pal)
        for ch in "crgmotpbjdi":
            if ch in full and ch.upper() not in full and ch.upper() != "O":
                full[ch.upper()] = dk(full[ch])
        svg(rows, full, f"{OUT}/sprites/{name}.svg")


def grid(w, h, fn):
    return ["".join(fn(x, y) for x in range(w)) for y in range(h)]


def saucer_rows():
    return [
        "....OOOOOOOOOO....",
        "..OObbbdddddbbbOO.",
        ".ObbbbdHHgggdbbbbO",
        "OlbbbdHHgggggdbblO",
        "OkbbbdgggggggdbbkL",
        ".ObbbbdgggggdbbbbO",
        "..OlklkdddddklklO.",
        "....OOOOOOOOOO....",
    ]


def van_rows():
    w, h = 45, 12

    def px(x, y):
        if (x in (0, 44) and y in (0, 11)) or (x in (0, 44) and y in (1, 10) and False):
            return "."
        if x == 44 or y in (0, 11) or x == 0:
            return "O"
        if x >= 38 and 2 <= y <= 9:
            if x == 43:
                return "L" if y in (2, 9) else "O"
            return "g" if 39 <= x <= 41 else "b"
        if x <= 2 and 2 <= y <= 9:
            return "t" if y in (3, 4, 7, 8) else "O"
        if y == 1:
            return "h"
        if y == 10:
            return "s" if (x // 2) % 2 else "S"
        if y == 2 and 6 <= x <= 34 and x % 7 in (6, 0):
            return "v" if x % 7 == 6 else "V"
        if (x, y) in ((35, 4), (36, 4), (35, 5), (34, 6), (35, 6), (34, 7), (33, 8)):
            return "s"
        return "b"
    rows = grid(w, h, px)
    rows[0] = "." + rows[0][1:44] + "."
    rows[11] = "." + rows[11][1:44] + "."
    return rows


def vehicle_svgs():
    sp = saucer_rows()
    svg(sp, {"O": INK, "d": "#a07a10", "b": "#e8b820", "k": "#ff4fd8", "g": "#7ad8f0", "H": "#e8fcff", "l": "#7fffd8", "L": "#fff6c0", "r": "#ff3a3a"}, f"{OUT}/sprites/taxi.svg")
    svg(sp, {"O": INK, "d": "#2a4a80", "b": "#3f6fb5", "k": "#ffffff", "g": "#203040", "H": "#8ab0e8", "l": "#7fd6ff", "L": "#fff6c0", "r": "#ff3a3a"}, f"{OUT}/sprites/car_blue.svg")
    svg(sp, {"O": INK, "d": "#8a8a92", "b": "#d8d8e0", "k": "#7fd6ff", "g": "#203040", "H": "#e8e8f0", "l": "#ff9af0", "L": "#fff6c0", "r": "#ff3a3a"}, f"{OUT}/sprites/car_white.svg")
    svg(van_rows(), {"O": INK, "b": "#d8d0ec", "h": "#f4f0ff", "s": "#c83ab0", "S": "#3ab8d8", "g": "#203048", "v": "#3a2a6a", "V": "#7fffff", "t": "#7fffff", "L": "#fff6c0"}, f"{OUT}/sprites/bus.svg")
    svg([".O.", "OgO", "OGO", "OOO"], {"O": INK, "g": "#b8ff4a", "G": "#6ae0a0"}, f"{OUT}/sprites/drink.svg")
    svg(["OOOOO", "OkOkO", "OOOOO"], {"O": "#20202a", "k": "#ff9af0"}, f"{OUT}/sprites/binoculars.svg")
    svg(["wwg"], {"w": "#b08ae0", "g": "#e8d8ff"}, f"{OUT}/sprites/cigarette.svg")
    svg(["..OO..", ".OrrO.", "OyOyOO", "OOOOOO"], {"O": INK, "r": "#ff3030", "y": "#e8c020"}, f"{OUT}/sprites/bell.svg")


person_svgs()
vehicle_svgs()
bg = background()
bg.save_ppm(f"{OUT}/background.ppm")
subprocess.run(["magick", f"{OUT}/background.ppm", "-filter", "point", "-resize", "400%", f"{OUT}/background.png"], check=True)
os.remove(f"{OUT}/background.ppm")
print("lab:", len(os.listdir(f"{OUT}/sprites")), "sprites")
