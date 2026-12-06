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
LANE, SIDEWALK, CURB = "#17151e", "#2e2c38", "#4a4656"
ROUND = [(30, 100), (80, 82), (26, 132), (54, 134), (90, 136), (22, 164), (56, 166), (92, 170), (26, 196), (64, 196)]
HIGH = [(98, 96), (84, 108), (100, 118), (98, 186), (100, 204)]
CANDLE, GAS, ECTO = "#ffb347", "#e4f0a0", "#7dff8a"


def disc(c, cx, cy, r, color):
    for yy in range(-r, r + 1):
        for xx in range(-r, r + 1):
            if xx * xx + yy * yy <= r * r:
                c.set(cx + xx, cy + yy, color)


def tint(c, x, y, color, t):
    c.set(x, y, mix(c.get(x, y), hexrgb(color), t))


def cobweb(c, x, y, sx, sy, size):
    for k in range(size + 1):
        tint(c, x + sx * k, y + sy * k, "#c8c8d8", 0.45)
        tint(c, x + sx * k, y, "#c8c8d8", 0.35)
        tint(c, x, y + sy * k, "#c8c8d8", 0.35)
    for ring in range(3, size + 1, 3):
        for k in range(ring + 1):
            tint(c, x + sx * k, y + sy * (ring - k), "#c8c8d8", 0.3)


def tombstone(c, x, y, kind):
    stone, dark = "#6a6a78", "#3a3a46"
    if kind == "cross":
        c.rect(x + 1, y, 1, 5, stone)
        c.rect(x, y + 1, 3, 1, stone)
        c.set(x + 2, y + 4, dark)
        return
    c.rect(x, y + 1, 4, 4, stone)
    c.rect(x + 1, y, 2, 1, stone)
    c.rect(x + 3, y + 1, 1, 4, dark)
    c.rect(x + 1, y + 2, 1, 1, dark)
    c.set(x + 2, y + 2, dark)


def background():
    rng = random.Random(1313)
    c = Canvas(W, H, bg=LANE)
    for y in range(226, 252):
        for x in range(W):
            if (x + (y // 3) * 2) % 5 == 0 or y % 3 == 0:
                tint(c, x, y, "#000000", 0.25)
    for _ in range(900):
        c.set(rng.randrange(W), rng.randrange(H), mix(hexrgb(LANE), (255, 255, 255) if rng.random() < 0.5 else (0, 0, 0), 0.08))

    c.rect(0, 218, W, 8, SIDEWALK)
    for x in range(0, W, 7):
        c.rect(x, 218, 1, 8, mix(hexrgb(SIDEWALK), (0, 0, 0), 0.3))
    c.rect(0, 221, W, 1, mix(hexrgb(SIDEWALK), (0, 0, 0), 0.2))
    for _ in range(40):
        c.set(rng.randrange(W), rng.randrange(218, 226), rng.choice(["#3a5a3a", "#2e4a34", "#4a4a40"]))
    c.rect(0, 225, W, 1, CURB)

    c.rect(0, 252, W, 12, "#1c1a1e")
    for _ in range(70):
        c.set(rng.randrange(W), rng.randrange(253, 264), rng.choice(["#2e4a30", "#3a5a34", "#26261e", "#2a3a2a"]))
    c.rect(0, 252, W, 1, CURB)
    for x in range(30, W, 3):
        c.set(x, 262, "#2c2a36")
        c.set(x, 263, "#2c2a36")
        c.set(x, 261, "#3a3848" if x % 6 == 0 else "#1c1a1e")
    for x, kind in ((34, "stone"), (44, "cross"), (56, "stone"), (86, "cross"), (95, "stone"), (106, "stone")):
        tombstone(c, x, 257, kind)
    c.rect(2, 252, 26, 1, "#6a4a8a")
    c.rect(3, 257, 6, 4, "#4a3a5a")
    c.rect(4, 258, 4, 2, "#2a2034")
    c.set(5, 258, "#8a7aa0")
    c.text(10, 257, "RIP", "#6a5a80")

    for x in range(2, W, 14):
        c.rect(x, 239, 7, 1, "#3a5a40")
    for k in range(30, 45, 3):
        c.rect(k, 226, 2, 26, "#4a4652")
    for x in range(60, W, 3):
        c.rect(x, 228, 1, 9, "#2a2026")
    c.rect(60, 229, W - 60, 1, "#6a6a74")
    c.rect(60, 235, W - 60, 1, "#6a6a74")
    c.rect(57, 228, 3, 9, "#8a2a2a")
    c.rect(57, 230, 3, 1, "#e8e0d0")
    c.rect(57, 233, 3, 1, "#e8e0d0")
    c.dither(78, 244, 12, 3, LANE, "#2a6a3a", 0.5)
    c.set(83, 245, "#7dff8a")

    bx, by, bw, bh = 2, 4, 108, 214
    shadow(c, bx, by, bw, bh, True, 2, 2)
    c.rect(bx, by, bw, bh, "#2a2230")
    for y in range(by, by + bh, 3):
        c.rect(bx, y, bw, 1, "#1c1622")
        for x in range(bx + (y // 3 % 2) * 3, bx + bw, 6):
            c.set(x, y + 1, "#1c1622")
    for _ in range(60):
        side = rng.choice([(rng.randrange(2, 6), rng.randrange(40, 214)), (rng.randrange(106, 110), rng.randrange(40, 214))])
        c.set(*side, rng.choice(["#2e5a30", "#3a6a34", "#244a2a"]))

    ix, iy, iw, ih = 6, 8, 100, 206
    A, B = "#2c2236", "#221a2a"
    for y in range(42, iy + ih, 6):
        for x in range(ix, ix + iw, 6):
            c.rect(x, y, 6, 6, A if ((x - ix) // 6 + (y - 42) // 6) % 2 else B)
    for _ in range(14):
        x, y = rng.randrange(ix + 2, ix + iw - 6), rng.randrange(66, 210)
        for k in range(rng.randrange(3, 6)):
            tint(c, x + k, y + (k // 2), "#000000", 0.45)
    for _ in range(120):
        tint(c, rng.randrange(ix, ix + iw), rng.randrange(42, iy + ih), "#000000", 0.18)

    c.rect(49, 59, 14, 155, "#3a0e1c")
    for y in range(59, 214):
        c.set(49, y, "#7a5a2a" if y % 2 else "#3a0e1c")
        c.set(62, y, "#7a5a2a" if y % 2 else "#3a0e1c")
        if y % 6 == 0:
            c.set(55, y, "#5a1a2a")
            c.set(56, y + 3, "#5a1a2a")

    c.glow(52, 56, 56, CANDLE, 0.12, ry=20)
    c.glow(56, 160, 60, CANDLE, 0.05, ry=56)

    for y in range(8, 34, 4):
        for x in range(6, 106, 4):
            c.rect(x, y, 4, 4, "#3a4440" if ((x + y) // 4) % 2 else "#2a3230")
    c.shade(6, 8, 100, 26, "#000000", 0.3)
    c.rect(6, 8, 100, 6, "#1a1620")
    for kx in (10, 24, 72, 86):
        cx = kx + 4
        c.glow(cx, 11, 11, ECTO, 0.3, ry=6)
        for fx in (cx - 3, cx - 1, cx + 1, cx + 3):
            c.set(fx, 14, "#ff7a30")
            c.set(fx + 1, 14, "#ffd040")
        disc(c, cx, 10, 4, "#06040a")
        disc(c, cx, 10, 3, "#4a4656")
        for yy in range(-2, 3):
            for xx in range(-2, 3):
                if xx * xx + yy * yy <= 5:
                    c.set(cx + xx, 10 + yy, "#2e9a3a")
        c.rect(cx - 1, 9, 2, 1, "#5ae05a")
        c.set(cx - 1, 9, "#d8ffb8")
        c.set(cx + 1, 11, "#b8ff9a")
        c.set(cx + 2, 8, "#d8ffb8")
        c.set(cx - 4, 10, "#2a2a32")
        c.set(cx + 4, 10, "#2a2a32")
    c.glow(56, 11, 6, ECTO, 0.15)
    for x0 in (12, 72):
        c.rect(x0, 24, 22, 4, "#3a2a22")
        c.rect(x0, 24, 22, 1, "#5a4030")
        c.rect(x0, 27, 22, 1, "#241812")
    c.set(14, 25, "#7a3ab0")
    c.set(14, 24, "#c8a0ff")
    c.set(16, 25, "#3ab05a")
    c.set(16, 24, "#a0ffb8")
    c.rect(19, 25, 3, 2, "#e8dcc0")
    c.set(19, 25, "#141018")
    c.set(21, 25, "#141018")
    c.rect(25, 25, 5, 2, "#5a2a6a")
    c.rect(27, 25, 1, 2, "#d8b048")
    c.set(32, 25, "#e8e8f0")
    c.set(32, 26, "#3a8ad8")
    c.rect(74, 25, 3, 2, "#6a6a74")
    c.set(75, 25, "#2a2a30")
    c.set(80, 25, "#c03030")
    c.set(81, 25, "#e8e0d0")
    c.set(84, 25, "#d8a23a")
    c.set(84, 24, "#ffe08a")
    c.set(87, 25, "#3ab05a")
    c.rect(89, 25, 4, 2, "#7a5a3a")
    c.set(90, 25, "#e8e0d0")
    c.rect(2, 16, 4, 10, "#141018")
    cobweb(c, 6, 14, 1, 1, 6)
    cobweb(c, 105, 14, -1, 1, 6)
    c.text(80, 29, "BREWS", "#4a7a5a")

    c.rect(6, 34, 100, 8, "#1a1018")
    for k in range(8, 42, 3):
        col = rng.choice(["#3fd86a", "#b03ad8", "#d8a23a", "#5a8fd8", "#e84a4a", "#7dffcf"])
        c.set(k, 36, col)
        c.set(k, 35, mix(hexrgb(col), (255, 255, 255), 0.5))
        c.set(k + 1, 39, rng.choice(["#e8dcc0", "#3fd86a", "#b03ad8", "#6a4a2a"]))
    c.rect(8, 37, 34, 1, "#3a2a22")
    c.rect(8, 40, 34, 1, "#3a2a22")
    c.set(20, 38, "#e8dcc0")
    c.set(21, 38, "#e8dcc0")
    for kx in range(67, 104, 4):
        for ky in (35, 38):
            c.rect(kx, ky, 3, 3, "#0e0a10")
            c.rect(kx, ky, 3, 1, "#3a2a22")
            if rng.random() < 0.7:
                c.set(kx + 1, ky + 1, "#d8b048")
    c.rect(44, 34, 20, 8, "#0e0a10")
    c.rect(44, 34, 1, 8, "#5a5a66")
    c.rect(63, 34, 1, 8, "#5a5a66")
    for y in range(34, 42, 2):
        c.set(46, y, "#8a8a96")
        c.set(61, y, "#8a8a96")
    c.rect(45, 40, 18, 2, "#5a3a22")
    c.rect(45, 40, 18, 1, "#7a5232")
    c.set(53, 39, "#7dff6a")
    c.set(53, 38, "#e8e0f0")
    c.text(47, 34, "LIFT", "#7dff8a")
    c.glow(54, 38, 10, ECTO, 0.2, ry=4)

    c.rect(8, 53, 88, 6, "#3a161c")
    c.rect(8, 53, 88, 1, "#5a2a2e")
    c.rect(8, 57, 88, 1, "#b08a3a")
    c.rect(8, 58, 88, 1, "#1c0a0e")
    c.rect(96, 42, 10, 17, "#3a161c")
    c.rect(96, 42, 1, 17, "#5a2a2e")
    c.rect(18, 54, 6, 2, "#e8e0c8")
    c.rect(21, 54, 1, 2, "#8a7a60")
    c.set(25, 54, "#e8e8f0")
    c.rect(38, 54, 1, 2, "#e8e0d0")
    c.set(38, 53, "#ffd36a")
    c.glow(38, 54, 6, CANDLE, 0.45)
    c.rect(60, 54, 2, 2, "#e8dcc0")
    c.set(60, 55, "#141018")
    c.set(74, 54, "#7a3ab0")
    c.set(74, 55, "#5a2a8a")
    for i in range(8):
        disc(c, 12 + i * 11, 63, 2, "#5e1430")
        c.set(11 + i * 11, 62, "#9a2a50")
    c.rect(97, 49, 4, 3, "#c9a24a")
    c.rect(98, 48, 2, 1, "#ffe08a")
    c.rect(97, 51, 4, 1, "#8a6a2a")
    c.rect(98, 44, 6, 3, "#2a1014")
    c.rect(99, 45, 4, 1, "#d8b048")
    cobweb(c, 105, 59, -1, 1, 6)
    cobweb(c, 6, 213, 1, -1, 7)
    cobweb(c, 105, 42, -1, 1, 4)

    shadow(c, 50, 76, 14, 38, True)
    c.rect(50, 76, 14, 38, "#24100c")
    c.rect(51, 77, 12, 36, "#4a2418")
    c.rect(52, 78, 10, 34, "#164a40")
    c.dither(52, 78, 10, 34, "#164a40", "#1a5648", 0.3)
    for px, py in ((51, 77), (62, 77), (51, 94), (62, 94), (51, 112), (62, 112)):
        c.set(px, py, "#05040a")
    c.set(56, 84, "#ffffff")
    c.glow(56, 84, 4, "#c8fff0", 0.5)
    c.set(58, 96, "#d02020")
    c.rect(54, 104, 2, 2, "#e8dcc0")
    c.set(54, 104, "#141018")
    for k in range(7):
        tint(c, 53 + k, 100 + k, "#e8e0ff", 0.4)

    c.glow(11, 79, 14, "#a070ff", 0.35)
    c.rect(6, 72, 10, 15, "#2a1220")
    for i, hgt in enumerate([4, 6, 7, 8, 8, 7, 6, 4]):
        x = 7 + i
        c.rect(x, 80 - hgt, 1, hgt, "#c8a048" if i % 2 else "#a07a30")
        c.set(x, 80 - hgt, "#ffe08a")
    c.rect(6, 80, 10, 7, "#3a1a2a")
    c.rect(7, 81, 8, 2, "#e8e4d8")
    for x in (8, 10, 13):
        c.set(x, 81, "#141018")
    c.rect(7, 84, 8, 1, "#5a2a3a")
    c.set(10, 85, "#c8a048")
    c.set(17, 73, "#c8a0ff")
    c.set(18, 71, "#c8a0ff")
    c.set(18, 72, "#c8a0ff")

    for k, (tx, ty) in enumerate(ROUND):
        shadow(c, tx - 5, ty - 5, 11, 11, True)
        disc(c, tx, ty, 5, "#40204a")
        for yy in range(-5, 6):
            for xx in range(-5, 6):
                d = xx * xx + yy * yy
                if 17 <= d <= 25 and (xx + yy) % 2 == 0:
                    c.set(tx + xx, ty + yy, "#a090b8")
        c.set(tx, ty - 1, "#e8e0d0")
        c.set(tx, ty, "#ffd36a")
        c.glow(tx, ty, 7, CANDLE, 0.4)
        cup = (tx + 2, ty + 1) if k % 2 else (tx - 2, ty + 2)
        c.set(*cup, "#e8e4f0")
        if k % 3 == 0:
            c.set(tx + 2, ty - 2, "#e8dcc0")
    for tx, ty in HIGH:
        shadow(c, tx - 3, ty - 3, 7, 7, True)
        disc(c, tx, ty, 3, "#1e1c26")
        disc(c, tx, ty, 1, "#3a3848")
        for fx, fy in ((tx - 2, ty - 1), (tx + 2, ty - 1), (tx, ty + 2)):
            c.set(fx, fy, "#ffe08a")
        c.glow(tx, ty, 7, CANDLE, 0.45)

    c.rect(50, 214, 12, 4, "#2c2236")
    c.rect(50, 214, 3, 4, "#4a2e22")
    c.rect(59, 214, 3, 4, "#4a2e22")
    c.set(52, 216, "#c9a24a")
    c.set(59, 216, "#c9a24a")
    c.set(50, 214, "#141018")
    c.set(61, 214, "#141018")
    c.glow(56, 218, 16, CANDLE, 0.35, ry=8)
    c.rect(38, 219, 10, 3, "#3a2a22")
    c.rect(38, 219, 10, 1, "#5a4232")
    c.set(40, 222, "#1c1418")
    c.set(46, 222, "#1c1418")

    c.rect(64, 216, 44, 2, "#22302a")
    c.rect(64, 216, 44, 1, "#4a6a5a")
    c.rect(106, 213, 2, 5, "#2a2a30")
    c.set(106, 213, ECTO)
    c.glow(106, 214, 8, ECTO, 0.4)

    for lx in (8, 56, 104):
        c.glow(lx, 221, 18, GAS, 0.5, ry=12)
        c.rect(lx - 1, 219, 3, 3, "#141018")
        c.set(lx, 220, "#fff8d0")

    for gx, gy, r, ry in ((20, 232, 22, 4), (90, 246, 26, 5), (60, 258, 30, 4), (4, 222, 12, 3), (100, 224, 16, 3)):
        c.glow(gx, gy, r, "#8a98b8", 0.16, ry=ry)
    for dx, dy in ((0, 0), (1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (2, 1), (3, 1), (-1, 2), (0, 2), (1, 2), (2, 2), (3, 2), (-1, 3), (1, 3), (3, 3)):
        tint(c, 98 + dx, 243 + dy, "#e8f0ff", 0.22)
    tint(c, 98, 244, "#000000", 0.4)
    tint(c, 100, 244, "#000000", 0.4)

    c.glow(56, 6, 34, "#5aff8a", 0.3, ry=5)
    c.rect(34, 3, 44, 6, "#100c14")
    end = c.text(36, 4, "GHOST I", "#d8ffd8", shadow="#20a050")
    end = c.text(end, 4, "N", "#d8ffd8", shadow="#20a050")
    c.text(end, 4, "N", "#3a5a44")
    for bx_, by_ in ((24, 2), (86, 1), (92, 3)):
        c.set(bx_, by_, "#0a080c")
        c.set(bx_ - 1, by_ - 1, "#0a080c")
        c.set(bx_ + 1, by_ - 1, "#0a080c")
    return c


def svg(name, rows, palette):
    h, w = len(rows), len(rows[0])
    assert all(len(r) == w for r in rows), (name, [len(r) for r in rows])
    rects = []
    for y, row in enumerate(rows):
        x = 0
        while x < w:
            ch = row[x]
            if ch not in palette:
                x += 1
                continue
            run = 1
            while x + run < w and row[x + run] == ch:
                run += 1
            rects.append(f'<rect x="{x}" y="{y}" width="{run}" height="1" fill="{palette[ch]}"/>')
            x += run
    with open(f"{OUT}/sprites/{name}.svg", "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" shape-rendering="crispEdges">{"".join(rects)}</svg>')


def hexs(c):
    return "#%02x%02x%02x" % tuple(hexrgb(c))


def dk(c, t=0.3):
    return hexs(mix(hexrgb(c), (0, 0, 0), t))


INK = "#141018"

RC = [
    ([
        "...OOOO...",
        "..OwwwwO..",
        ".OwewwewO.",
        "OwwwwOwwwO",
        "OswwwwwwsO",
        "OrsswwssrO",
        ".OO.OO.OO.",
    ], {"O": "#2a0a12", "w": "#f4ecec", "s": "#cdb4bc", "e": "#1a0a0e", "r": "#ff4a3a"}),
    ([
        "...OOOO...",
        "..ObbbbO..",
        ".OOebbeOO.",
        "ObbOkkObbO",
        "ObkbbbbkbO",
        "OBbkbbkbBO",
        ".OOOOOOOO.",
    ], {"O": "#1a0a0e", "b": "#e8dcc0", "B": "#a89a80", "e": "#ff3020", "k": "#4a2a2a"}),
    ([
        "...OOOO...",
        "..OtTtlO..",
        ".OOeltlOO.",
        "OtlOttOltO",
        "OltlOOtltO",
        "OTlttltlTO",
        ".OOOOOOOtO",
    ], {"O": "#2a120a", "t": "#e0d0a8", "T": "#b0a080", "l": "#8a7650", "e": "#ff3020"}),
    ([
        "....OgO...",
        "..OpPpppO.",
        ".OpyppypPO",
        ".OpyyyyppO",
        "OcOOppOOcO",
        "OCccOOccCO",
        ".OOOOOOOO.",
    ], {"O": "#1e0a0a", "g": "#3a9a3a", "p": "#f07a1a", "P": "#ffa040", "y": "#ffe040", "c": "#4a1a3a", "C": "#2e0e24"}),
    ([
        "......OrO.",
        "..OOOOOhhO",
        ".OaaRRaOOO",
        "OaAaRRaAaO",
        "OaAaaaaAaO",
        "OAaaaaaaAO",
        ".OOOOOOOO.",
    ], {"O": "#1a0e12", "r": "#e02a2a", "h": "#b8d0a0", "a": "#a8aebe", "A": "#6a7080", "R": "#b01818"}),
    ([
        "..O.OO.O..",
        ".OfOFfOfO.",
        ".OfFffffO.",
        "OfeffffefO",
        "OffOOOOffO",
        ".OfffffFO.",
        "..OO.O.OO.",
    ], {"O": "#3a0a0a", "f": "#ff5a2a", "F": "#ffb040", "e": "#fff0a0"}),
]

CMT = [
    ([
        "O..OOOO..O",
        "sOOshssOOs",
        "sOOseesOOs",
        "OccOssOccO",
        "OcCcOOcCcO",
        "OCcCccCcCO",
        ".OOO.OOOO.",
    ], {"O": "#0e1418", "s": "#8ab8a8", "h": "#3a4a3a", "e": "#e8f0e0", "c": "#3a62b0", "C": "#22407a"}),
    ([
        "..OO..OO..",
        "..OfOOfO..",
        ".OfeffefO.",
        "OcOfssfOcO",
        "OccOnnOccO",
        "OCccccccCO",
        ".OOOOOOOO.",
    ], {"O": "#0e1018", "f": "#7a8aa8", "e": "#9ff0ff", "s": "#a8b4c8", "n": "#141018", "c": "#2f5aa0", "C": "#1e3a6a"}),
    ([
        "...OOOO...",
        "..OhhhhO..",
        ".OhehhehO.",
        "OhhhOOhhhO",
        "OHhhOOhhHO",
        "OHhHhhHhHO",
        ".O.HO.OH.O",
    ], {"O": "#0a1428", "h": "#c0e4ff", "H": "#6aa8e8", "e": "#1a2a5a"}),
    ([
        "..OOOOOO..",
        "..OkkkkO..",
        ".bOgxggOb.",
        "OccOggOccO",
        "OcxcOOcxcO",
        "OCccccccCO",
        ".OOOOOOOO.",
    ], {"O": "#0e1018", "k": "#2a2a34", "g": "#7ac08a", "x": "#1e3a2a", "b": "#b8c0d0", "c": "#2a4a8a", "C": "#1a305e"}),
    ([
        "O..H..H..O",
        "wO.OhhO.Ow",
        "wwOheehOww",
        "wWwOhhOwWw",
        "OwWwOOwWwO",
        ".OwO..OwO.",
        "..O....O..",
    ], {"O": "#0a0e20", "H": "#c8d8ff", "h": "#5a6ad8", "e": "#9ff0ff", "w": "#2a3a7a", "W": "#4a62b8"}),
    ([
        "...OffO...",
        "..OsffsO..",
        ".OeOssOeO.",
        "OsgOssOgsO",
        "OssgOOgssO",
        "OSsssssSsO",
        ".OO.OO.OO.",
    ], {"O": "#06141a", "f": "#7ae0d0", "s": "#2a8a8a", "S": "#1a5a6a", "e": "#d0fff0", "g": "#0e3a40"}),
]

for i, (rows, pal) in enumerate(RC):
    svg(f"rc_{i}", rows, pal)
for i, (rows, pal) in enumerate(CMT):
    svg(f"cmt_{i}", rows, pal)

HOOD = [
    "...OOOO...",
    "..OccccO..",
    ".OcOOOOcO.",
    "OccOeeOccO",
    "OcccOOcccO",
    "OCccccccCO",
    ".O.O.O.O..",
]
for i, col in enumerate(["#9a8ab8", "#8aa898", "#8a8a98"]):
    svg(f"walker_{i}", HOOD, {"O": "#141018", "c": col, "C": dk(col), "e": "#e8f0ff"})

svg("bartender", [
    "...OOOO...",
    "..OhhhhO..",
    ".ORhsshRO.",
    "OkROwwORkO",
    "OkkOrrOkkO",
    "OKkkwwkkKO",
    ".OOOOOOOO.",
], {"O": INK, "h": "#3a3050", "s": "#e8e0f0", "R": "#c81830", "k": "#2e2040", "K": "#1e1430", "w": "#f0f0f4", "r": "#d02040"})
svg("chef", [
    "..OOOOOO..",
    ".ObbbbbbO.",
    "ObbgGGgbbO",
    "ObbgPPgbbO",
    "ObbbggbbbO",
    ".ObbbbbbO.",
    "sOOOOOOOOs",
], {"O": INK, "b": "#3e2858", "g": "#4ad86a", "G": "#6a4a90", "P": "#8a6ab8", "s": "#8ae08a"})
svg("promoter", [
    "...OOOO...",
    "..OrRrrO..",
    ".OOyyyyOO.",
    "OccOOOOccO",
    "OcccyyccOL",
    "OCcccccCOL",
    ".OOOOOOOO.",
], {"O": INK, "r": "#c82a3a", "R": "#ff6a6a", "y": "#e8c040", "c": "#7a1a30", "C": "#4e0e1e", "L": "#ffe070"})
svg("driver", [
    "..OOOOOO..",
    ".OkkkkkkO.",
    ".OkpKKpkO.",
    "OcOkKKkOcO",
    "OccOkkOccO",
    "OCccccccCO",
    ".OOOOOOOO.",
], {"O": INK, "k": "#26202e", "K": "#4a4058", "p": "#8a4ab8", "c": "#2e2a3a", "C": "#1e1a26"})
svg("lookout", [
    "..O....O..",
    ".OkO..OkO.",
    ".OkkkkkkO.",
    ".OgkkkkgO.",
    "..OkkkkO..",
    "..OkkkkOO.",
    "...OOOOkkO",
], {"O": "#06040a", "k": "#2e2838", "g": "#9aff6a"})

T = "O" * 18
svg("taxi", [
    T,
    "O" + "r" + "s" * 14 + "L" + "O",
    "O" + "b" + "w" * 7 + "bb" + "g" + "B" * 4 + "b" + "O",
    "O" + "b" + "w" + "cfcCc" + "w" + "bb" + "g" + "B" * 4 + "b" + "O",
    "O" + "b" + "w" + "cCcCc" + "w" + "bb" + "g" + "B" * 4 + "b" + "O",
    "O" + "b" + "w" * 7 + "bb" + "g" + "B" * 4 + "b" + "O",
    "O" + "r" + "s" * 14 + "L" + "O",
    T,
], {"O": "#06040a", "r": "#c02030", "s": "#a8a8b8", "L": "#fff6c0", "b": "#241c2c", "B": "#3a3048", "w": "#2a3448", "g": "#4a5a78", "c": "#6a3a22", "C": "#c9a24a", "f": "#e05a8a"})
CAR = [
    T,
    "OrbbbbbbbbbbbbbbLO",
    "ObbbbgggbbbbggbbbO",
    "ObbbbgggHHHHggbbbO",
    "ObbbbgggHHHHggbbbO",
    "ObbbbgggbbbbggbbbO",
    "OrddddddddddddddLO",
    T,
]
svg("car_blue", CAR, {"O": "#0a0e18", "b": "#2a3a6a", "d": "#1a2648", "g": "#141c2a", "H": "#4a5a8a", "r": "#c02030", "L": "#e4f0a0"})
svg("car_white", CAR, {"O": "#3a4a5a", "b": "#c8d8e0", "d": "#8a9aa8", "g": "#5a6a7a", "H": "#e8f4f8", "r": "#7dff8a", "L": "#e8fff0"})

bus = [list("O" + "b" * 43 + "O") for _ in range(12)]
bus[0] = bus[11] = list("O" * 45)
bus[1] = list("Or" + "h" * 41 + "LO")
bus[10] = list("Or" + "d" * 41 + "LO")
for y in range(2, 10):
    for x in range(2, 22):
        bus[y][x] = "k" if y in (2, 9) or x in (2, 21) else "n"
for k, wx in enumerate((23, 27, 31, 35)):
    for y in range(3, 9):
        for x in range(wx, wx + 3):
            bus[y][x] = "p"
    if k % 2 == 0:
        bus[4][wx:wx + 3] = list("geg")
        bus[5][wx:wx + 3] = list("ggg")
        bus[6][wx:wx + 3] = list("gpg")
    else:
        bus[7][wx + 1] = "r"
for y in range(2, 10):
    bus[y][40] = bus[y][41] = "w"
bus = ["".join(r) for r in bus]
svg("bus", bus, {"O": "#0e1418", "r": "#7dff8a", "h": "#e8fff0", "b": "#9cd4b0", "d": "#5a9878", "k": "#5a9878", "n": "#eef8e4", "p": "#2a2040", "g": "#f4f4ff", "e": "#141018", "w": "#2a3a4a", "L": "#fff6c0"})
svg("drink", [".c.", "OgO", "OGO", "OOO"], {"O": "#141018", "c": "#a07a4a", "g": "#7dff6a", "G": "#b040e0"})
svg("binoculars", ["OOOOO", "OkOkO", "OOOOO"], {"O": "#3a2a14", "k": "#c8fff0"})
svg("cigarette", ["ppw"], {"p": "#4a2e1a", "w": "#8a6a40"})
svg("bell", ["..OO..", ".OcHO.", "OccccO", "OOOOOO"], {"O": "#2a1a08", "c": "#d8b048", "H": "#fff2c0"})

bg = background()
bg.save_ppm(f"{OUT}/background.ppm")
subprocess.run(["magick", f"{OUT}/background.ppm", "-filter", "point", "-resize", "400%", f"{OUT}/background.png"], check=True)
os.remove(f"{OUT}/background.ppm")
print("hotel assets in", OUT, len(os.listdir(f"{OUT}/sprites")), "sprites")
