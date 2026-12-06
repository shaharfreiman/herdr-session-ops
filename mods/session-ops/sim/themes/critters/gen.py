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
ASPHALT, SIDEWALK, CURB = "#14171d", "#383b45", "#4c505c"
ROUND = [(30, 100), (80, 82), (26, 132), (54, 134), (90, 136), (22, 164), (56, 166), (92, 170), (26, 196), (64, 196)]
HIGH = [(98, 96), (84, 108), (100, 118), (98, 186), (100, 204)]
INK = "#141018"


def disc(c, cx, cy, r, color):
    for yy in range(-r, r + 1):
        for xx in range(-r, r + 1):
            if xx * xx + yy * yy <= r * r:
                c.set(cx + xx, cy + yy, color)


def ring(c, cx, cy, r, color):
    for yy in range(-r, r + 1):
        for xx in range(-r, r + 1):
            d = xx * xx + yy * yy
            if (r - 1) * (r - 1) < d <= r * r:
                c.set(cx + xx, cy + yy, color)


def road(c, rng):
    for _ in range(900):
        c.set(rng.randrange(W), rng.randrange(H), mix(hexrgb(ASPHALT), (255, 255, 255) if rng.random() < 0.5 else (0, 0, 0), 0.08))
    c.rect(0, 218, W, 8, SIDEWALK)
    for x in range(0, W, 8):
        c.rect(x, 218, 1, 8, mix(hexrgb(SIDEWALK), (0, 0, 0), 0.2))
    c.rect(0, 225, W, 1, CURB)
    for x in range(2, W, 14):
        c.rect(x, 239, 7, 1, "#7a6a2a")
    for k in range(30, 45, 3):
        c.rect(k, 226, 2, 26, "#464a56")
    c.dither(80, 244, 10, 3, ASPHALT, "#1e3448", 0.5)


def tall_grass(c, rng):
    c.rect(0, 252, W, 12, "#16301c")
    c.rect(0, 252, W, 1, CURB)
    for _ in range(160):
        x, y = rng.randrange(W), rng.randrange(254, 264)
        c.set(x, y, rng.choice(["#1c3a22", "#122818"]))
    blades = ["#2a5a30", "#357036", "#448a40", "#5aa64a"]
    for x in range(0, W):
        h = rng.choice([2, 3, 3, 4, 5])
        base = 263 - rng.randrange(0, 4)
        col = rng.choice(blades)
        for k in range(h):
            c.set(x, base - k * 2 - (x % 2), col)
        if rng.random() < 0.25:
            c.set(x, base - h * 2 - 1, mix(hexrgb(col), (255, 255, 255), 0.25))
    for x in range(0, W, 3):
        c.set(x, 253, rng.choice(["#448a40", "#357036"]))
    for ex, ey, col in ((44, 257, "#ffd84a"), (77, 259, "#ff8a4a"), (98, 256, "#ffd84a")):
        c.rect(ex - 1, ey - 1, 6, 3, "#0e1e12")
        c.set(ex, ey, col)
        c.set(ex + 3, ey, col)
        c.glow(ex + 1.5, ey, 4, col, 0.25, ry=2)
    c.rect(0, 253, 31, 11, SIDEWALK)
    for x in range(0, 31, 8):
        c.rect(x, 253, 1, 11, mix(hexrgb(SIDEWALK), (0, 0, 0), 0.2))
    c.rect(2, 253, 26, 1, "#5ab0e0")
    c.text(2, 257, "COURIER", "#4a86b0")


def building(c, rng):
    bx, by, bw, bh = 2, 4, 108, 214
    shadow(c, bx, by, bw, bh, True, 2, 2)
    c.rect(bx, by, bw, bh, "#1d3a40")
    for y in range(by, by + bh, 3):
        c.rect(bx, y, bw, 1, "#142a30")
    ix, iy, iw, ih = 6, 8, 100, 206
    for y in range(iy, iy + ih, 6):
        for x in range(ix, ix + iw, 6):
            c.rect(x, y, 6, 6, "#26363a" if ((x - ix) // 6 + (y - iy) // 6) % 2 else "#2a3b3f")
    for y in range(iy, iy + ih, 6):
        c.rect(ix, y, iw, 1, "#1f2d31")
    for x in range(ix, ix + iw, 6):
        c.rect(x, iy, 1, ih, "#1f2d31")
    for _ in range(140):
        x, y = rng.randrange(ix, ix + iw), rng.randrange(iy, iy + ih)
        c.set(x, y, mix(c.get(x, y), (255, 255, 255), 0.05))


def rugs(c):
    c.rect(36, 70, 42, 50, "#4a2630")
    c.rect(37, 71, 40, 48, "#5c2e36")
    for x in range(37, 77, 4):
        c.set(x, 71, "#c8705a")
        c.set(x + 2, 118, "#c8705a")
    for y in range(73, 118, 4):
        c.set(37, y, "#c8705a")
        c.set(76, y, "#c8705a")
    c.rect(39, 73, 36, 1, "#7a3e44")
    c.rect(39, 116, 36, 1, "#7a3e44")
    c.rect(39, 73, 1, 44, "#7a3e44")
    c.rect(74, 73, 1, 44, "#7a3e44")

    c.rect(9, 66, 86, 3, "#2a4a46")
    c.rect(9, 66, 86, 1, "#3a6a62")
    for x in range(11, 94, 4):
        c.set(x, 67, "#4a8a7a")

    for yy in range(-6, 1):
        for xx in range(-12, 13):
            if (xx / 12) ** 2 + (yy / 6) ** 2 <= 1:
                c.set(56 + xx, 213 + yy, "#4a8a7a")
    for yy in range(-5, 1):
        for xx in range(-10, 11):
            if (xx / 10) ** 2 + (yy / 5) ** 2 <= 1:
                c.set(56 + xx, 213 + yy, "#24443e")
    leaf(c, 54, 208, "#7ad07a", "#4a9a52")


def leaf(c, x, y, light, dark):
    c.bitmap(x, y, [".ab.", "abbl", "lbb.", ".l.."], {"a": light, "b": dark, "l": light})


def recovery_room(c, rng):
    for y in range(8, 34, 4):
        for x in range(6, 106, 4):
            c.rect(x, y, 4, 4, "#b8d4ce" if ((x + y) // 4) % 2 else "#94b4ae")
    c.shade(6, 8, 100, 26, "#000000", 0.45)
    c.rect(6, 8, 100, 6, "#1a2c30")
    for kx in (10, 24, 72, 86):
        c.glow(kx + 4, 11, 9, "#5ff0d0", 0.35, ry=5)
        c.rect(kx, 9, 8, 5, INK)
        c.rect(kx + 1, 9, 6, 4, "#cfe0dc")
        c.rect(kx + 2, 10, 4, 2, "#5ff0d0")
        c.set(kx + 2, 10, "#c8fff0")
        c.set(kx + 1, 12, "#8aa8a2")
        c.set(kx + 6, 12, "#8aa8a2")
    for kx in (12, 72):
        for bx in (kx, kx + 12):
            c.rect(bx, 24, 10, 5, INK)
            c.rect(bx + 1, 24, 8, 4, "#d8e8e4")
            c.rect(bx + 1, 24, 2, 4, "#f4fffc")
            c.rect(bx + 4, 25, 5, 3, "#4aa890")
            c.rect(bx + 4, 25, 5, 1, "#6ac8ae")
    c.rect(2, 16, 4, 10, "#0e1a1c")
    c.text(73, 30, "RECOVERY", "#4e7a74")


def hatch_row(c, rng):
    c.rect(6, 34, 100, 8, "#14262a")
    c.rect(6, 41, 100, 1, "#0c181a")
    for k in list(range(8, 42, 3)) + list(range(66, 104, 3)):
        if rng.random() < 0.5:
            col = rng.choice(["#5ff0b0", "#ff7a9a", "#7ab8ff", "#ffd36a", "#c88aff"])
            c.set(k, 35, "#d8e8e4")
            c.set(k, 36, col)
            c.set(k, 37, mix(hexrgb(col), (0, 0, 0), 0.3))
        else:
            c.set(k, 36, rng.choice(["#d04060", "#7a4ac0", "#3a7ad0"]))
            c.set(k + 1, 37, rng.choice(["#d04060", "#7a4ac0", "#e05a3a"]))
            c.set(k, 37, "#5a3a22")
        c.set(k, 39, rng.choice(["#4aa860", "#d04060", "#ffd36a", "#d8e8e4"]))
    c.rect(44, 34, 20, 8, "#2a4448")
    c.rect(44, 38, 20, 2, "#8aa8a2")
    c.rect(44, 38, 20, 1, "#cfe0dc")
    c.rect(44, 34, 20, 1, "#5ff0d0")
    c.text(45, 34, "HATCH", "#ffd98a")


def desk(c):
    c.glow(52, 56, 56, "#ffcf8a", 0.13, ry=20)
    c.glow(56, 150, 60, "#7fffd0", 0.05, ry=60)
    c.rect(8, 53, 88, 6, "#3e6862")
    c.rect(8, 53, 88, 1, "#7ab0a6")
    c.rect(8, 54, 88, 1, "#5a8a82")
    c.rect(8, 58, 88, 1, "#1c3230")
    c.rect(8, 57, 88, 1, "#e0a050")
    c.rect(96, 42, 10, 17, "#3e6862")
    c.rect(96, 42, 1, 17, "#7ab0a6")
    for gx in range(14, 94, 11):
        c.set(gx, 55, "#d8fff0")
        c.set(gx + 1, 55, "#5ff0b0")
    c.bitmap(20, 54, ["ab"], {"a": "#e8e4d0", "b": "#c8c4b0"})
    c.bitmap(62, 54, ["gG"], {"g": "#4a9a52", "G": "#7ad07a"})
    for i in range(8):
        x = 12 + i * 11
        disc(c, x, 63, 2, "#2a7a66")
        c.set(x - 1, 62, "#5fd0b0")
        c.set(x, 63, "#4ab094")
    c.rect(97, 49, 4, 3, "#a8b8c0")
    c.rect(98, 48, 2, 1, "#e0f0f8")
    c.set(97, 51, "#6a7880")


def vending(c):
    c.glow(11, 79, 14, "#ffb060", 0.35)
    c.rect(6, 72, 10, 15, INK)
    c.rect(7, 72, 8, 14, "#d0682a")
    c.rect(7, 72, 8, 1, "#ffa060")
    c.rect(8, 74, 5, 9, "#1a2a3a")
    snacks = ["#ffd36a", "#ff6a7a", "#7ad07a", "#7ab8ff", "#c88aff", "#ffd36a"]
    for j, y in enumerate((75, 78, 81)):
        for i, x in enumerate((8, 10, 12)):
            c.set(x, y, snacks[(i + j * 2) % len(snacks)])
        c.rect(8, y + 1, 5, 1, "#3a5060")
    c.set(14, 75, "#5ff0d0")
    c.set(14, 77, "#ffe14a")
    c.rect(14, 79, 1, 2, INK)
    c.rect(8, 84, 5, 1, "#2a1a10")


def arena(c):
    c.rect(50, 76, 14, 38, INK)
    c.rect(51, 77, 12, 36, "#8a6a3a")
    c.rect(51, 77, 12, 1, "#a8844a")
    c.rect(52, 78, 10, 34, "#7a5a32")
    for y in (78, 111):
        c.rect(52, y, 10, 1, "#e8e0c8")
    for x in (52, 61):
        c.rect(x, 78, 1, 34, "#e8e0c8")
    c.rect(53, 94, 8, 1, "#a8844a")
    ring(c, 57, 86, 2, "#c8604a")
    ring(c, 57, 103, 2, "#4a8ac8")
    c.set(57, 86, "#c8604a")
    c.set(57, 103, "#4a8ac8")
    for px, py, col in ((50, 76, "#ff7a5a"), (63, 76, "#5ab0ff"), (50, 113, "#5ab0ff"), (63, 113, "#ff7a5a")):
        c.set(px, py, col)


def mats(c):
    for tx, ty in ROUND:
        shadow(c, tx - 4, ty - 4, 9, 9, True, 1, 1)
        disc(c, tx, ty, 5, "#16283a")
        disc(c, tx, ty, 4, "#2a5480")
        disc(c, tx, ty, 2, "#3a6c9c")
        c.set(tx, ty, "#ffd36a")
        c.set(tx - 2, ty - 3, "#5a90c0")
        c.set(tx - 3, ty - 2, "#5a90c0")
        c.glow(tx, ty, 6, "#ffd36a", 0.2)


def bowls(c, rng):
    for tx, ty in HIGH:
        shadow(c, tx - 3, ty - 3, 7, 7, True)
        disc(c, tx, ty, 3, "#6a4a2a")
        disc(c, tx, ty, 2, "#3a2614")
        for dx, dy in ((-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1), (0, -2), (2, 0)):
            c.set(tx + dx, ty + dy, rng.choice(["#e04060", "#8a4ad0", "#4a8ae0", "#e04060"]))
        c.set(tx - 2, ty - 2, "#9a7040")
        c.set(tx + 1, ty - 2, "#6ac05a")


def outside_front(c):
    c.rect(50, 214, 12, 4, "#1a2a30")
    c.rect(51, 214, 5, 3, "#5ab8c8")
    c.rect(56, 214, 5, 3, "#5ab8c8")
    c.rect(56, 214, 1, 3, "#1a2a30")
    c.set(52, 214, "#c8f8ff")
    c.set(57, 214, "#c8f8ff")
    c.glow(56, 218, 16, "#7fffd0", 0.35, ry=8)
    c.rect(38, 219, 10, 3, "#5a3a22")
    c.rect(38, 219, 10, 1, "#7a5232")
    c.rect(64, 216, 44, 2, "#2e2a5a")
    c.rect(64, 216, 44, 1, "#6a5ac8")
    for sx in (70, 86, 102):
        c.set(sx, 216, "#ffd36a")
    for lx in (8, 56, 104):
        c.glow(lx, 221, 18, "#ffe08a", 0.55, ry=12)
        c.rect(lx - 1, 219, 3, 3, "#fff2c0")


def sign(c):
    c.glow(56, 6, 34, "#3fe0a8", 0.35, ry=5)
    c.rect(34, 3, 44, 6, "#0c1a1c")
    c.text(40, 4, "CRITTERS", "#d0fff0", shadow="#1fa878")
    c.set(36, 5, "#ffd36a")
    c.set(75, 5, "#ffd36a")


def background():
    rng = random.Random(42)
    c = Canvas(W, H, bg=ASPHALT)
    road(c, rng)
    tall_grass(c, rng)
    building(c, rng)
    rugs(c)
    recovery_room(c, rng)
    hatch_row(c, rng)
    desk(c)
    vending(c)
    arena(c)
    mats(c)
    bowls(c, rng)
    outside_front(c)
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


def light(c, t=0.4):
    return hexs(mix(hexrgb(c), (255, 255, 255), t))


def sprite(name, rows, palette):
    assert len(rows) == 7 and all(len(r) == 10 for r in rows), name
    svg(rows, {"O": INK, **palette}, f"{OUT}/sprites/{name}.svg")


CRITTERS = {
    "rc_0": ([
        "........y.",
        ".OOOO..Ofy",
        "OaeaeO..fO",
        "OaaaaaOOaO",
        "ObbbbaaaO.",
        ".OaOOaOO..",
        "..O..O....",
    ], {"a": "#e8602a", "b": "#ffc070", "e": INK, "f": "#ff9a2a", "y": "#ffe85a"}),
    "rc_1": ([
        "..O....O..",
        "...OAAO...",
        "OOOagaaOOO",
        ".OaaAaggO.",
        "OOagaAaaOO",
        ".OaaAagaO.",
        "..OOOOOO..",
    ], {"a": "#b8342a", "A": "#6a1a16", "g": "#9a9aa4"}),
    "rc_2": ([
        "O.O.OO.O.O",
        "OsOssssOsO",
        "OssSssSssO",
        "OsfeffefsO",
        "OsffKKffsO",
        ".OsffffsO.",
        "..OOOOOO..",
    ], {"s": "#c0303a", "S": "#ff6a5a", "f": "#f0c090", "e": INK, "K": "#5a2a2a"}),
    "rc_3": ([
        "..O..O....",
        "..y..y....",
        ".OaOOaOOO.",
        "OaaacaaaaO",
        "OacaaacaaO",
        "OAAAAAAAAO",
        ".OOOOOOOOO",
    ], {"a": "#a8301e", "A": "#5a1812", "c": "#ffa03a", "y": "#ffe85a"}),
    "rc_4": ([
        "OO....OO..",
        "OkOOOOkO..",
        "OaeaaeaO.y",
        "OabKKbaOff",
        ".ObbbbOafO",
        "..OaaaaaO.",
        "..O.O.OO..",
    ], {"a": "#e8782a", "b": "#ffe0b0", "k": "#5a2010", "e": INK, "K": INK, "f": "#ffb040", "y": "#fff0a0"}),
    "rc_5": ([
        "...O..O...",
        "O.OaOOaO.O",
        "OAOyaayOAO",
        "OAAaaaaAAO",
        "OAAOaaOAAO",
        ".OA.OO.AO.",
        "..O....O..",
    ], {"a": "#d04a2a", "A": "#7a1e22", "y": "#ffe85a"}),
    "cmt_0": ([
        "..OO..OO..",
        ".OwOOOOwO.",
        "OaeaaaaeaO",
        "OaaaaaaaaO",
        "OaAbbbbAaO",
        "OaOaaaaOaO",
        ".OO.OO.OO.",
    ], {"a": "#3a8ad8", "A": "#22568a", "b": "#a8dcff", "w": "#e8f8ff", "e": INK}),
    "cmt_1": ([
        ".OO....OO.",
        "OAAOOOOAAO",
        "OAOaaaaOAO",
        ".OaeaaeaO.",
        ".OaaKKaaO.",
        "..ObaabO..",
        "...OOOO...",
    ], {"a": "#d0ecff", "A": "#4a7ac8", "b": "#8ac0f0", "e": INK, "K": "#2a3a5a"}),
    "cmt_2": ([
        "...OOOO...",
        "..OaaaaO..",
        "..OeaaeO..",
        ".wOaKKaOw.",
        "OOObbbbOOO",
        "OAAabbaAAO",
        ".OOOOOOOO.",
    ], {"a": "#5a80b0", "A": "#2e4a78", "b": "#b0c8e8", "e": INK, "K": "#1a2440", "w": "#c8d8f0"}),
    "cmt_3": ([
        ".O......O.",
        "OaO....OaO",
        "OaaOOOOaaO",
        "OaeaaaaeaO",
        "OpaaKKaapO",
        "OAaaaaaaAO",
        ".OAOAOAOA.",
    ], {"a": "#e4f2ff", "A": "#98b8e8", "e": INK, "K": "#6a8ac0", "p": "#a8c8ff"}),
    "cmt_4": ([
        "..OOOOOO..",
        "..OheehO..",
        ".OOOhhOOO.",
        "OhOsmSmsOh",
        "OOsSmsSmOO",
        "OhOsSmsSOh",
        ".OOOOOOOO.",
    ], {"h": "#7ab0a8", "e": INK, "s": "#2a7a9a", "S": "#1a5470", "m": "#5ab060"}),
    "cmt_5": ([
        ".OO....OO.",
        ".OaOOOOaO.",
        "OaWEaaEWaO",
        "OaaayyaaaO",
        "OAbbbbbbAO",
        "OAbAbbAbAO",
        ".OOOOOOOO.",
    ], {"a": "#34479a", "A": "#1e2a60", "b": "#7a9ad8", "W": "#e8f4ff", "E": INK, "y": "#ffc84a"}),
}

HUMAN = [
    "...OOOO...",
    "..OhhhhO..",
    ".OOhhhhOO.",
    "OccOhhOccO",
    "OcccOOcccO",
    "OCccccccCO",
    ".OOOOOOOO.",
]


def human(name, cap, clothes, rows=HUMAN, extra=None):
    sprite(name, rows, {"h": cap, "c": clothes, "C": dark(clothes), **(extra or {})})


for name, (rows, pal) in CRITTERS.items():
    sprite(name, rows, pal)

human("bartender", "#5fd8b0", "#e8f0ec", rows=[
    "...OOOO...",
    "..OhwwhO..",
    ".OOhwwhOO.",
    "OccOhhOccO",
    "OcmOOOOmcO",
    "OCccccccCO",
    ".OOOOOOOO.",
], extra={"w": "#f4fffa", "m": "#3fae8a"})
sprite("chef", [
    "....yO....",
    "..OOOOOO..",
    ".OwwwwwwO.",
    ".OvVvvVvO.",
    "OgOwwwwOgO",
    ".OwwmmwwO.",
    "..OOOOOO..",
], {"y": "#5ff0d0", "w": "#e0e8ec", "v": "#1a4a5a", "V": "#7ff8ff", "g": "#8a9aa4", "m": "#3fae8a"})
human("promoter", "#7a8a3a", "#d8782a", rows=[
    "...OOOO...",
    "..OhhhhO..",
    ".OOhbbhOO.",
    "OccOhhOcTO",
    "OcccOOcgTO",
    "OCccccccCO",
    ".OOOOOOOO.",
], extra={"b": "#a8b850", "T": "#3ac8b0", "g": "#ffd36a"})
human("driver", "#2a5ab0", "#e8c040", rows=[
    "...OOOO...",
    "..OhhhhO..",
    ".OOhyyhOO.",
    "OccOhhOscO",
    "OccsOOsccO",
    "OCsccccCCO",
    ".OOOOOOOO.",
], extra={"y": "#ffe060", "s": "#6a4a2a"})
human("lookout", "#6a4a2a", "#4a7a3a", extra={})
human("walker_0", "#c8a870", "#3a8a5a")
sprite("walker_1", [
    "..O....O..",
    ".OaO..OaO.",
    ".OaOOOOaO.",
    "OaaeaaeaaO",
    "OaaapPaaaO",
    ".OaaaaaaO.",
    "..OO..OO..",
], {"a": "#b8a8d8", "e": INK, "p": "#ff9ac0", "P": "#ff9ac0"})
human("walker_2", "#6a4ab0", "#8a8a98")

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
VAN = [
    "OOOOOOOOOOOOOOOOOO",
    "OrbbbbbbbbbbbbgbLO",
    "ObssssssssssssggbO",
    "ObbbbwwbbbbbbbggbO",
    "ObbbwwwwbbbbbbggbO",
    "ObssssssssssssggbO",
    "OrddddddddddddgdLO",
    "OOOOOOOOOOOOOOOOOO",
]
svg(VAN, {"O": INK, "b": "#e8eef4", "d": "#9aa8b8", "s": "#3a7ad8", "w": "#ffd36a", "g": "#203040", "r": "#c02030", "L": "#fff6c0"}, f"{OUT}/sprites/taxi.svg")
svg(CAR, {"O": INK, "b": "#3f6fb5", "d": "#2a4a80", "g": "#203040", "H": "#6a90d0", "r": "#c02030", "L": "#fff6c0"}, f"{OUT}/sprites/car_blue.svg")
svg(CAR, {"O": INK, "b": "#d8d8dc", "d": "#9a9aa0", "g": "#203040", "H": "#f0f0f4", "r": "#c02030", "L": "#fff6c0"}, f"{OUT}/sprites/car_white.svg")
BUS = (["O" * 44 + "."]
       + ["Or" + "b" * 40 + "LO."]
       + ["Ob" + ("bvvvvb" * 6)[:36] + "bbbggO."] * 2
       + ["O" + "s" * 41 + "ggO"]
       + ["O" + "b" * 41 + "ggO"] * 3
       + ["O" + "s" * 41 + "ggO"]
       + ["O" + "b" * 39 + "bbggO"]
       + ["Or" + "d" * 40 + "LO.", "O" * 44 + "."])
svg(BUS, {"O": INK, "b": "#5a4ab8", "s": "#ffd36a", "d": "#3a2e80", "v": "#a8c8ff", "g": "#203040", "r": "#c02030", "L": "#fff6c0"}, f"{OUT}/sprites/bus.svg")
svg([".k.", "OgO", "OgO", "OOO"], {"O": INK, "k": "#c8a070", "g": "#5ff0b0"}, f"{OUT}/sprites/drink.svg")
svg(["OOOOO", "OkOkO", "OOOOO"], {"O": "#20302a", "k": "#7fffd0"}, f"{OUT}/sprites/binoculars.svg")
svg(["ggy"], {"g": "#4a9a40", "y": "#c8e870"}, f"{OUT}/sprites/cigarette.svg")
svg(["..yy..", ".OccO.", "OccccO", "OOOOOO"], {"O": INK, "c": "#b8c8d4", "y": "#5ff0d0"}, f"{OUT}/sprites/bell.svg")

bg = background()
bg.save_ppm(f"{OUT}/background.ppm")
subprocess.run(["magick", f"{OUT}/background.ppm", "-filter", "point", "-resize", "400%", f"{OUT}/background.png"], check=True)
os.remove(f"{OUT}/background.ppm")
print("assets in", OUT, len(os.listdir(f"{OUT}/sprites")), "sprites")
