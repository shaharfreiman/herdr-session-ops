import random
import subprocess
import sys

from pixel import Canvas, hexrgb, mix


TOP_PERSON = [
    "...OOOO...",
    "..OhhhhO..",
    ".OOhhhhOO.",
    "OccOhhOccO",
    "OcccOOcccO",
    "OCccccccCO",
    ".OOOOOOOO.",
]
HAIRS = ["#2a1c14", "#6b3b1f", "#c9a24a", "#9a2f22", "#3a3a48", "#d8d0c0"]
CLOTHES = ["#3f6fb5", "#b54a3f", "#3f9a6a", "#8a4fb0", "#c98a2e", "#2f7f8f", "#c94f86", "#d8d0c0", "#2a2a30"]


def shadow(c, x, y, w, h, night, dx=2, dy=2):
    c.shade(x + dx, y + dy, w, h, "#000000", 0.55 if night else 0.35)


def person(c, x, y, seed, clothes=None, night=False):
    r = random.Random(seed)
    shadow(c, x + 1, y + 1, 8, 6, night, 1, 1)
    col = clothes or r.choice(CLOTHES)
    c.bitmap(x, y, TOP_PERSON, {"O": "#141018", "c": col, "C": mix(hexrgb(col), (0, 0, 0), 0.3), "h": r.choice(HAIRS)})


def car(c, x, y, color, night, horizontal=True, lights=False):
    w, h = (18, 9) if horizontal else (9, 18)
    shadow(c, x, y, w, h, night)
    c.rect(x, y, w, h, "#141018")
    c.rect(x + 1, y + 1, w - 2, h - 2, color)
    hi = mix(hexrgb(color), (255, 255, 255), 0.35)
    dk = mix(hexrgb(color), (0, 0, 0), 0.35)
    if horizontal:
        c.rect(x + 5, y + 2, 3, h - 4, "#203040")
        c.rect(x + 12, y + 2, 2, h - 4, "#203040")
        c.rect(x + 8, y + 2, 4, h - 4, hi)
        c.rect(x + 1, y + 1, w - 2, 1, hi)
        c.rect(x + 1, y + h - 2, w - 2, 1, dk)
        c.set(x + w - 2, y + 1, "#fff6c0")
        c.set(x + w - 2, y + h - 2, "#fff6c0")
        c.set(x + 1, y + 1, "#c02030")
        c.set(x + 1, y + h - 2, "#c02030")
        if lights:
            c.cone(x + w + 8, y + h // 2 - 4, y + h // 2 + 5, 6, 6, "#fff2b0", 0.0)
            c.glow(x + w + 9, y + h // 2, 10, "#fff2b0", 0.45, ry=5)
    else:
        c.rect(x + 2, y + 4, w - 4, 3, "#203040")
        c.rect(x + 2, y + 12, w - 4, 2, "#203040")
        c.rect(x + 2, y + 7, w - 4, 5, hi)
        c.rect(x + 1, y + 1, 1, h - 2, hi)
        c.rect(x + w - 2, y + 1, 1, h - 2, dk)


def bus(c, x, y, night, label):
    w, h = 44, 13
    shadow(c, x, y, w, h, night, 3, 3)
    c.rect(x, y, w, h, "#141018")
    c.rect(x + 1, y + 1, w - 2, h - 2, "#d8a020")
    c.rect(x + 1, y + 1, w - 2, 1, "#f0d060")
    c.rect(x + 1, y + h - 2, w - 2, 1, "#9a6a10")
    for vx in range(x + 6, x + w - 6, 9):
        c.rect(vx, y + 3, 5, 2, "#8a6a20")
    c.rect(x + w - 5, y + 2, 3, h - 4, "#203040")
    c.text(x + 6, y + 6, label, "#3a2008")
    c.set(x + w - 2, y + 2, "#fff6c0")
    c.set(x + w - 2, y + h - 3, "#fff6c0")
    if night:
        c.glow(x + w + 10, y + h // 2, 14, "#fff2b0", 0.45, ry=7)


def roof(c, x, y, w, h, base, rng, night):
    c.rect(x, y, w, h, base)
    for i in range(int(w * h * 0.08)):
        c.set(x + rng.randrange(w), y + rng.randrange(h), mix(hexrgb(base), (0, 0, 0) if rng.random() < 0.5 else (255, 255, 255), 0.12))
    c.rect(x, y, w, 2, mix(hexrgb(base), (255, 255, 255), 0.2))
    c.rect(x, y + h - 2, w, 2, mix(hexrgb(base), (0, 0, 0), 0.3))
    c.rect(x, y, 2, h, mix(hexrgb(base), (255, 255, 255), 0.12))
    c.rect(x + w - 2, y, 2, h, mix(hexrgb(base), (0, 0, 0), 0.25))


def ac_unit(c, x, y, night):
    shadow(c, x, y, 8, 6, night)
    c.rect(x, y, 8, 6, "#9aa0a8")
    c.rect(x + 1, y + 1, 6, 4, "#6a7078")
    for k in range(x + 2, x + 7, 2):
        c.rect(k, y + 1, 1, 4, "#4a5058")


def scene(night):
    rng = random.Random(42)
    c = Canvas(bg="#2a2a2e")
    asphalt = "#2c2d33" if not night else "#15161c"
    sidewalk = "#8a8a8e" if not night else "#3a3a44"
    curb = "#b0b0b4" if not night else "#4e4e5a"

    c.rect(0, 0, 256, 144, asphalt)
    for i in range(1800):
        c.set(rng.randrange(256), rng.randrange(144), mix(hexrgb(asphalt), (255, 255, 255) if rng.random() < 0.5 else (0, 0, 0), 0.08))
    c.rect(0, 100, 256, 8, sidewalk)
    c.rect(0, 136, 256, 8, sidewalk)
    for x in range(0, 256, 8):
        c.rect(x, 100, 1, 8, mix(hexrgb(sidewalk), (0, 0, 0), 0.2))
        c.rect(x, 136, 1, 8, mix(hexrgb(sidewalk), (0, 0, 0), 0.2))
    c.rect(0, 107, 256, 1, curb)
    c.rect(0, 136, 256, 1, curb)
    for x in range(4, 256, 14):
        c.rect(x, 121, 7, 1, "#d8b020" if not night else "#8a7020")
    c.rect(196, 108, 1, 28, "#d8d8d8" if not night else "#5a5a64")
    for k in range(198, 214, 3):
        c.rect(k, 108, 2, 28, "#c8c8c8" if not night else "#4a4a54")
    for mx, my in ((40, 126), (150, 112)):
        c.rect(mx, my, 5, 5, "#1a1a1e")
        c.rect(mx + 1, my + 1, 3, 3, "#3a3a40")
    for px, py in ((88, 129), (170, 115)):
        c.dither(px, py, 10, 4, asphalt, "#3a4a6a" if not night else "#20304a", 0.5)

    roof(c, 0, 0, 54, 96, "#5a5a62" if not night else "#2a2a34", rng, night)
    ac_unit(c, 8, 10, night)
    ac_unit(c, 30, 60, night)
    c.rect(10, 34, 14, 14, "#3a3a42")
    c.rect(12, 36, 10, 10, "#6a5a4a")
    for k in range(12, 22, 3):
        c.rect(k, 36, 1, 10, "#4a3a2a")
    person(c, 40, 26, 70, clothes="#4a5a3a", night=night)
    c.rect(42, 25, 5, 2, "#20202a")
    c.set(43, 25, "#7fd6ff")
    c.set(45, 25, "#7fd6ff")
    c.text(4, 88, "LOOKOUT", "#cfcfd8" if not night else "#6a6a7a")

    roof(c, 206, 0, 50, 96, "#6a5040" if not night else "#2e2420", rng, night)
    shadow(c, 220, 14, 20, 20, night, 4, 4)
    for yy in range(14, 34):
        for xx in range(220, 240):
            if (xx - 230) ** 2 + (yy - 24) ** 2 <= 100:
                c.set(xx, yy, "#7a5a3a" if not night else "#3a2a1c")
    for yy in range(16, 32):
        for xx in range(222, 238):
            if (xx - 230) ** 2 + (yy - 24) ** 2 <= 49:
                c.set(xx, yy, "#9a7a50" if not night else "#4a3a28")
    ac_unit(c, 212, 70, night)
    ac_unit(c, 236, 76, night)

    bx, by, bw, bh = 58, 4, 144, 96
    shadow(c, bx, by, bw, bh, night, 3, 3)
    c.rect(bx, by, bw, bh, "#6a2a20" if not night else "#3a1610")
    for y in range(by, by + bh, 3):
        c.rect(bx, y, bw, 1, "#4a1a12" if not night else "#260c08")
    ix, iy, iw, ih = bx + 4, by + 4, bw - 8, bh - 8
    c.rect(ix, iy, iw, ih, "#7a5232" if not night else "#3a2616")
    for y in range(iy, iy + ih, 4):
        c.rect(ix, y, iw, 1, "#5a3a20" if not night else "#2a1a0e")
        off = (y // 4) * 11 % 30
        for x in range(ix + off, ix + iw, 30):
            c.rect(x, y, 1, 4, "#5a3a20" if not night else "#2a1a0e")

    c.rect(ix, iy, iw, 8, "#3a2614" if not night else "#1e140a")
    for k in range(ix + 2, ix + iw - 2, 3):
        col = rng.choice(["#3fa86a", "#b0442e", "#d8a23a", "#5a8fd8", "#e0e0e8", "#6a3a1a", "#c04fa0"])
        c.set(k, iy + 2, col)
        c.set(k + 1, iy + 2, mix(hexrgb(col), (255, 255, 255), 0.4))
        c.set(k, iy + 5, rng.choice(["#3fa86a", "#b0442e", "#d8a23a", "#e0e0e8"]))
    person(c, 126, iy + 9, 3, clothes="#e8e8f0", night=night)
    c.rect(ix + 6, iy + 18, iw - 30, 6, "#8a5530" if not night else "#4a2c18")
    c.rect(ix + 6, iy + 18, iw - 30, 1, "#b07038" if not night else "#6a4024")
    c.rect(ix + 6, iy + 23, iw - 30, 1, "#4d2c12")
    c.rect(ix + iw - 24, iy + 18, 6, 30, "#8a5530" if not night else "#4a2c18")
    c.rect(ix + iw - 24, iy + 18, 1, 30, "#b07038" if not night else "#6a4024")
    for gx in range(ix + 12, ix + iw - 30, 9):
        c.set(gx, iy + 20, "#cfe0e8")
        c.set(gx + 1, iy + 20, "#ffd36a")
    for i, sx in enumerate(range(ix + 10, ix + iw - 32, 14)):
        for yy in range(-2, 3):
            for xx in range(-2, 3):
                if xx * xx + yy * yy <= 5:
                    c.set(sx + 4 + xx, iy + 30 + yy, "#b03040")
        if i % 2 == 0 or i == 3:
            person(c, sx, iy + 26, 20 + i, night=night)

    for k, (tx, ty) in enumerate([(ix + 14, iy + 50), (ix + 40, iy + 64)]):
        shadow(c, tx - 5, ty - 5, 11, 11, night)
        for yy in range(-5, 6):
            for xx in range(-5, 6):
                if xx * xx + yy * yy <= 25:
                    c.set(tx + xx, ty + yy, "#5a3418" if not night else "#2e1a0c")
        c.set(tx, ty, "#ffd36a")
        person(c, tx - 13, ty - 4, 80 + k, night=night)

    fx, fy = ix + 64, iy + 46
    for j in range(0, 36, 6):
        for i in range(0, 42, 6):
            c.rect(fx + i, fy + j, 6, 6, rng.choice(["#ff4fd8", "#7ff0ff", "#ffd36a", "#7a5cff"]) if night else rng.choice(["#d8d0c0", "#2a2a30"]))
    for k, (dx, dy) in enumerate([(fx + 6, fy + 6), (fx + 22, fy + 14), (fx + 12, fy + 24), (fx + 30, fy + 26)]):
        person(c, dx, dy, 40 + k, clothes=["#ff7ad9", "#7fe0ff", "#ffd36a", "#7a5cff"][k], night=night)

    c.rect(ix + iw - 14, iy + 52, 12, 30, "#1e6a3a")
    c.rect(ix + iw - 15, iy + 51, 14, 32, "#4a2a12")
    c.rect(ix + iw - 13, iy + 53, 10, 28, "#1e7a40")
    c.set(ix + iw - 9, iy + 60, "#ffffff")
    c.set(ix + iw - 7, iy + 70, "#d02020")

    c.rect(bx + 66, by + bh - 4, 14, 4, "#7a5232" if not night else "#3a2616")
    person(c, bx + 82, by + bh + 1, 61, clothes="#141018", night=night)
    c.text(bx + 92, by + bh + 2, "DOOR", "#141018" if not night else "#8a8a9a")
    for k, qx in enumerate(range(bx + 30, bx + 62, 10)):
        person(c, qx, by + bh + 1, 90 + k, night=night)

    bus(c, 70, 111, night, "BATCH 4")
    car(c, 150, 125, "#3f6fb5", night, lights=night)
    car(c, 20, 111, "#b03030", night)
    car(c, 230, 125, "#e8e8e8", night)

    c.rect(196, 102, 3, 3, "#141018")
    c.rect(196, 99, 3, 3, "#30d158" if True else "#c02020")

    if night:
        for lx in (30, 120, 230):
            c.glow(lx, 104, 30, "#ffe08a", 0.6, ry=18)
            c.rect(lx - 1, 101, 3, 3, "#fff2c0")
        c.glow(bx + 73, by + bh, 20, "#ffb347", 0.4, ry=10)
        c.glow(bx + bw // 2, by + 2, 50, "#ff4fd8", 0.35, ry=6)
        c.rect(bx + 40, by, 64, 4, "#14101a")
        c.text(bx + 43, by - 1, "THE BAR", "#ffd1f5", shadow="#ff2fb0")
        c.glow(fx + 21, fy + 18, 30, "#7a5cff", 0.25)
    else:
        c.rect(bx + 40, by, 64, 4, "#14101a")
        c.text(bx + 43, by - 1, "THE BAR", "#f0d060")
        for lx in (30, 120, 230):
            c.rect(lx - 1, 101, 3, 3, "#6a6a70")
    return c


if __name__ == "__main__":
  OUT = sys.argv[1]
  for name, night in [("4-topdown-day", False), ("5-topdown-night", True)]:
    cv = scene(night)
    ppm = f"{OUT}/{name}.ppm"
    cv.save_ppm(ppm)
    subprocess.run(["magick", ppm, "-filter", "point", "-resize", "400%", f"{OUT}/{name}.png"], check=True)
    print("wrote", name)
