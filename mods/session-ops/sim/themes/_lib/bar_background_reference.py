import random
import subprocess
import sys

from pixel import Canvas, hexrgb, mix
from topdown import shadow

OUT = sys.argv[1]
W, H = 112, 264
ASPHALT, SIDEWALK, CURB = "#15161c", "#3a3a44", "#4e4e5a"
ROUND = [(30, 100), (80, 82), (26, 132), (54, 134), (90, 136), (22, 164), (56, 166), (92, 170), (26, 196), (64, 196)]
HIGH = [(98, 96), (84, 108), (100, 118), (98, 186), (100, 204)]


def disc(c, cx, cy, r, color):
    for yy in range(-r, r + 1):
        for xx in range(-r, r + 1):
            if xx * xx + yy * yy <= r * r:
                c.set(cx + xx, cy + yy, color)


def background():
    rng = random.Random(42)
    c = Canvas(W, H, bg=ASPHALT)
    for _ in range(900):
        c.set(rng.randrange(W), rng.randrange(H), mix(hexrgb(ASPHALT), (255, 255, 255) if rng.random() < 0.5 else (0, 0, 0), 0.08))
    for y0, y1 in ((218, 226), (252, 264)):
        c.rect(0, y0, W, y1 - y0, SIDEWALK)
        for x in range(0, W, 8):
            c.rect(x, y0, 1, y1 - y0, mix(hexrgb(SIDEWALK), (0, 0, 0), 0.2))
    c.rect(0, 225, W, 1, CURB)
    c.rect(0, 252, W, 1, CURB)
    for x in range(2, W, 14):
        c.rect(x, 239, 7, 1, "#8a7020")
    for k in range(30, 45, 3):
        c.rect(k, 226, 2, 26, "#4a4a54")
    c.dither(80, 244, 10, 3, ASPHALT, "#20304a", 0.5)
    c.rect(2, 252, 26, 1, "#c9a020")
    c.text(4, 258, "TAXI", "#8a7020")

    bx, by, bw, bh = 2, 4, 108, 214
    shadow(c, bx, by, bw, bh, True, 2, 2)
    c.rect(bx, by, bw, bh, "#3a1610")
    for y in range(by, by + bh, 3):
        c.rect(bx, y, bw, 1, "#260c08")
    ix, iy, iw, ih = 6, 8, 100, 206
    c.rect(ix, iy, iw, ih, "#3a2616")
    for y in range(iy, iy + ih, 4):
        c.rect(ix, y, iw, 1, "#2a1a0e")
        off = (y // 4) * 11 % 30
        for x in range(ix + off, ix + iw, 30):
            c.rect(x, y, 1, 4, "#2a1a0e")
    c.glow(52, 56, 56, "#ffb347", 0.14, ry=20)
    c.glow(56, 160, 60, "#ffb347", 0.07, ry=56)

    for y in range(8, 34, 4):
        for x in range(6, 106, 4):
            c.rect(x, y, 4, 4, "#c8c8cc" if ((x + y) // 4) % 2 else "#8a8a92")
    c.shade(6, 8, 100, 26, "#000000", 0.35)
    c.rect(6, 8, 100, 6, "#2a2a30")
    for kx in (10, 24, 72, 86):
        c.rect(kx, 9, 8, 4, "#141418")
        c.rect(kx + 1, 10, 6, 2, "#3a3a44")
    c.glow(30, 11, 18, "#ff7a30", 0.22, ry=3)
    c.glow(84, 11, 18, "#ff7a30", 0.22, ry=3)
    c.rect(12, 24, 22, 4, "#a8a8b0")
    c.rect(12, 24, 22, 1, "#d8d8e0")
    c.rect(72, 24, 22, 4, "#a8a8b0")
    c.rect(72, 24, 22, 1, "#d8d8e0")
    c.rect(2, 16, 4, 10, "#1e140a")
    c.text(80, 30, "KITCHEN", "#6a6a74")

    c.rect(6, 34, 100, 8, "#1e140a")
    c.rect(44, 34, 20, 8, "#3a2616")
    c.rect(44, 38, 20, 2, "#8a8a92")
    c.rect(44, 38, 20, 1, "#c8c8cc")
    for k in list(range(8, 42, 3)) + list(range(66, 104, 3)):
        col = rng.choice(["#3fa86a", "#b0442e", "#d8a23a", "#5a8fd8", "#e0e0e8", "#6a3a1a", "#c04fa0"])
        c.set(k, 36, col)
        c.set(k + 1, 36, mix(hexrgb(col), (255, 255, 255), 0.4))
        c.set(k, 39, rng.choice(["#3fa86a", "#b0442e", "#d8a23a", "#e0e0e8"]))
    c.text(46, 34, "PASS", "#ffd98a")

    c.rect(8, 53, 88, 6, "#4a2c18")
    c.rect(8, 53, 88, 1, "#6a4024")
    c.rect(8, 58, 88, 1, "#2a1a0c")
    c.rect(96, 42, 10, 17, "#4a2c18")
    c.rect(96, 42, 1, 17, "#6a4024")
    for gx in range(12, 94, 8):
        c.set(gx, 55, "#cfe0e8")
    for i in range(8):
        disc(c, 12 + i * 11, 63, 2, "#b03040")
    c.rect(97, 49, 4, 3, "#c9a24a")
    c.rect(98, 48, 2, 1, "#e8c870")

    c.rect(50, 76, 14, 38, "#2a1a0c")
    c.rect(52, 78, 10, 34, "#1e6a3a")
    c.set(56, 84, "#ffffff")
    c.set(58, 96, "#d02020")
    c.set(55, 104, "#ffd020")

    c.glow(11, 79, 14, "#ff7ad9", 0.35)
    CH, WOOD, DARK = "#d8d8e8", "#6a2a1a", "#1a0e14"
    c.rect(8, 72, 6, 1, CH)
    c.rect(7, 73, 8, 1, CH)
    c.rect(6, 74, 10, 13, WOOD)
    c.set(6, 74, DARK)
    c.set(15, 74, DARK)
    for x, col in zip(range(7, 15), ["#ff3030", "#ff9a3a", "#ffe14a", "#5aff8a", "#5ad8ff", "#7a5cff", "#ff5ad8", "#ff3030"]):
        c.set(x, 74, col)
    c.rect(7, 75, 1, 11, "#ff9a3a")
    c.rect(14, 75, 1, 11, "#ff9a3a")
    c.set(7, 77, "#ffe14a")
    c.set(14, 79, "#ffe14a")
    c.set(7, 81, "#ffe14a")
    c.set(14, 83, "#ffe14a")
    c.rect(8, 75, 6, 4, "#2a1a4a")
    c.rect(9, 76, 4, 2, DARK)
    c.set(10, 76, "#ff5ad8")
    c.set(11, 77, "#ff5ad8")
    c.rect(8, 79, 6, 1, CH)
    for x in (8, 10, 12):
        c.set(x, 80, "#fff2c0")
    for x in (9, 11, 13):
        c.set(x, 80, "#c0102a")
    for y in (81, 83, 85):
        c.rect(8, y, 6, 1, "#7a5cff")
    for y in (82, 84):
        c.rect(8, y, 6, 1, DARK)
    c.rect(6, 86, 10, 1, CH)

    for tx, ty in ROUND:
        shadow(c, tx - 5, ty - 5, 11, 11, True)
        disc(c, tx, ty, 5, "#2e1a0c")
        c.set(tx, ty, "#ffd36a")
        c.glow(tx, ty, 6, "#ffd36a", 0.4)
    for tx, ty in HIGH:
        shadow(c, tx - 3, ty - 3, 7, 7, True)
        disc(c, tx, ty, 3, "#6a4a2a")
        c.set(tx - 1, ty - 1, "#8a6a40")
        c.set(tx, ty, "#ffd36a")

    c.rect(50, 214, 12, 4, "#3a2616")
    c.glow(56, 218, 16, "#ffb347", 0.4, ry=8)
    c.rect(38, 219, 10, 3, "#5a3a22")
    c.rect(38, 219, 10, 1, "#7a5232")
    c.rect(64, 216, 44, 2, "#2a3a4a")
    c.rect(64, 216, 44, 1, "#4a6a8a")
    for lx in (8, 56, 104):
        c.glow(lx, 221, 18, "#ffe08a", 0.6, ry=12)
        c.rect(lx - 1, 219, 3, 3, "#fff2c0")
    c.glow(56, 6, 34, "#ff4fd8", 0.35, ry=5)
    c.rect(34, 3, 44, 6, "#14101a")
    c.text(36, 4, "THE BAR", "#ffd1f5", shadow="#ff2fb0")
    return c


bg = background()
bg.save_ppm(f"{OUT}/background.ppm")
subprocess.run(["magick", f"{OUT}/background.ppm", "-filter", "point", "-resize", "400%", f"{OUT}/background.png"], check=True)
print("ok")
