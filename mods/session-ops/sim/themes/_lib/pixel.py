import math
import random

W, H = 256, 144


def hexrgb(h):
    if isinstance(h, tuple):
        return h
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self, w=W, h=H, bg="#000000"):
        self.w, self.h = w, h
        self.px = [[hexrgb(bg)] * w for _ in range(h)]

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = hexrgb(c) if isinstance(c, str) else c

    def get(self, x, y):
        return self.px[y][x] if 0 <= x < self.w and 0 <= y < self.h else (0, 0, 0)

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, c)

    def dither(self, x, y, w, h, a, b, level=0.5):
        bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, b if bayer[yy % 4][xx % 4] / 16 < level else a)

    def vgrad(self, x, y, w, h, top, bottom, dithered=True):
        for i in range(h):
            t = i / max(1, h - 1)
            if dithered:
                steps = 4
                band = t * steps
                lo = int(band)
                frac = band - lo
                ca = mix(hexrgb(top), hexrgb(bottom), lo / steps)
                cb = mix(hexrgb(top), hexrgb(bottom), min(1, (lo + 1) / steps))
                bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
                for xx in range(x, x + w):
                    self.set(xx, y + i, cb if bayer[(y + i) % 4][xx % 4] / 16 < frac else ca)
            else:
                self.rect(x, y + i, w, 1, mix(hexrgb(top), hexrgb(bottom), t))

    def glow(self, cx, cy, r, color, strength=0.6, ry=None):
        ry = ry or r
        col = hexrgb(color)
        bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            for xx in range(int(cx - r), int(cx + r) + 1):
                d = math.hypot((xx - cx) / r, (yy - cy) / ry)
                if d >= 1:
                    continue
                t = (1 - d) ** 1.6 * strength
                t = round(t * 4) / 4 if bayer[yy % 4][xx % 4] / 16 < (t * 4) % 1 else math.floor(t * 4) / 4
                if t > 0:
                    self.set(xx, yy, mix(self.get(xx, yy), col, t))

    def cone(self, cx, top, bottom, half_top, half_bottom, color, strength=0.35):
        col = hexrgb(color)
        bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
        for yy in range(top, bottom):
            f = (yy - top) / max(1, bottom - top)
            half = half_top + (half_bottom - half_top) * f
            for xx in range(int(cx - half), int(cx + half) + 1):
                edge = 1 - abs(xx - cx) / max(1, half)
                t = strength * edge * (1 - f * 0.5)
                if bayer[yy % 4][xx % 4] / 16 < t * 2.2:
                    self.set(xx, yy, mix(self.get(xx, yy), col, min(0.6, t * 1.4)))

    def shade(self, x, y, w, h, color, t):
        col = hexrgb(color)
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, mix(self.get(xx, yy), col, t))

    def bitmap(self, x, y, rows, palette, flip=False):
        for j, row in enumerate(rows):
            if flip:
                row = row[::-1]
            for i, ch in enumerate(row):
                if ch in palette:
                    self.set(x + i, y + j, palette[ch])

    def text(self, x, y, s, color, shadow=None):
        cx = x
        for ch in s.upper():
            g = FONT.get(ch)
            if g is None:
                cx += 4
                continue
            for j, row in enumerate(g):
                for i, bit in enumerate(row):
                    if bit == "#":
                        if shadow:
                            self.set(cx + i + 1, y + j + 1, shadow)
                        self.set(cx + i, y + j, color)
            cx += len(g[0]) + 1
        return cx

    def save_ppm(self, path):
        with open(path, "wb") as f:
            f.write(f"P6 {self.w} {self.h} 255\n".encode())
            for row in self.px:
                f.write(bytes(v for c in row for v in c))


FONT = {
    "A": ["###", "#.#", "###", "#.#", "#.#"], "B": ["##.", "#.#", "##.", "#.#", "##."], "C": ["###", "#..", "#..", "#..", "###"],
    "D": ["##.", "#.#", "#.#", "#.#", "##."], "E": ["###", "#..", "##.", "#..", "###"], "F": ["###", "#..", "##.", "#..", "#.."],
    "G": ["###", "#..", "#.#", "#.#", "###"], "H": ["#.#", "#.#", "###", "#.#", "#.#"], "I": ["###", ".#.", ".#.", ".#.", "###"],
    "K": ["#.#", "#.#", "##.", "#.#", "#.#"], "L": ["#..", "#..", "#..", "#..", "###"], "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
    "N": ["#..#", "##.#", "#.##", "#..#", "#..#"], "O": ["###", "#.#", "#.#", "#.#", "###"], "P": ["###", "#.#", "###", "#..", "#.."],
    "R": ["###", "#.#", "##.", "#.#", "#.#"], "S": ["###", "#..", "###", "..#", "###"], "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "U": ["#.#", "#.#", "#.#", "#.#", "###"], "V": ["#.#", "#.#", "#.#", "#.#", ".#."], "W": ["#...#", "#...#", "#.#.#", "##.##", "#...#"],
    "Y": ["#.#", "#.#", ".#.", ".#.", ".#."], "X": ["#.#", "#.#", ".#.", "#.#", "#.#"], "Z": ["###", "..#", ".#.", "#..", "###"],
    "!": ["#", "#", "#", ".", "#"], "#": [".#.#.", "#####", ".#.#.", "#####", ".#.#."], ":": [".", "#", ".", "#", "."],
    "0": ["###", "#.#", "#.#", "#.#", "###"], "1": [".#.", "##.", ".#.", ".#.", "###"], "2": ["###", "..#", "###", "#..", "###"],
    "3": ["###", "..#", ".##", "..#", "###"], "4": ["#.#", "#.#", "###", "..#", "..#"], "5": ["###", "#..", "###", "..#", "###"],
    "6": ["###", "#..", "###", "#.#", "###"], "7": ["###", "..#", ".#.", ".#.", ".#."], "8": ["###", "#.#", "###", "#.#", "###"],
    "9": ["###", "#.#", "###", "..#", "###"], "-": ["...", "...", "###", "...", "..."], ".": [".", ".", ".", ".", "#"],
    "'": ["#", "#", ".", ".", "."], "?": ["###", "..#", ".##", "...", ".#."], "/": ["..#", "..#", ".#.", "#..", "#.."],
}


PERSON_STAND = [
    "....OOOO....",
    "...OhhhhO...",
    "..OhhhhhhO..",
    "..OhsssshO..",
    "..Ossessso..",
    "..OsssssSO..",
    "...OsssSO...",
    "....OssO....",
    "..OOccccOO..",
    ".OccccccccO.",
    ".OcCccccCcO.",
    "OscCccccCcsO",
    "OsOCccccCOsO",
    "OsOccccccOsO",
    ".OOccccccOO.",
    "...OppppO...",
    "...OpOOpO...",
    "...OpO.OpO..",
    "...OpO.OpO..",
    "...OpO.OpO..",
    "..OOkO.OkOO.",
    "..OkkO.OkkO.",
]

PERSON_SEATED_BACK = [
    "....OOOO....",
    "...OhhhhO...",
    "..OhhhhhhO..",
    "..OhhhhhhO..",
    "..OhhhhhsO..",
    "...OhhhhO...",
    "....OssO....",
    "..OOccccOO..",
    ".OccccccccO.",
    ".OcCccccCcO.",
    "OccCccccCccO",
    "OccCccccCccO",
    "OccccccccccO",
    ".OccccccccO.",
]

BARTENDER = [
    "....OOOO....",
    "...OhhhhO...",
    "..OhhhhhhO..",
    "..OhsssshO..",
    "..Ossessso..",
    "..OsssssSO..",
    "...OsMMSO...",
    "....OssO....",
    "..OOwwwwOO..",
    ".OwwwbbwwwO.",
    ".OwwbaabwwO.",
    "OswwaaaawwsO",
    "OsOwaaaawOsO",
    "OsOwaaaawOsO",
    ".OOaaaaaaOO.",
]

SKINS = ["#f1c7a0", "#d9a57c", "#a8714e", "#7a4a2e", "#f5d6b8"]
HAIRS = ["#2a1c14", "#6b3b1f", "#c9a24a", "#9a2f22", "#3a3a48", "#e8e2d0"]
CLOTHES = ["#3f6fb5", "#b54a3f", "#3f9a6a", "#8a4fb0", "#c98a2e", "#2f7f8f", "#c94f86"]


def person_palette(seed, clothes=None, outline="#14101a"):
    r = random.Random(seed)
    skin = r.choice(SKINS)
    c = clothes or r.choice(CLOTHES)
    return {
        "O": outline, "h": r.choice(HAIRS), "s": skin, "S": mix(hexrgb(skin), (0, 0, 0), 0.25),
        "e": "#1a1420", "c": c, "C": mix(hexrgb(c), (0, 0, 0), 0.3), "p": r.choice(["#2b2f45", "#3b3020", "#1f2a2a", "#4a4a5a"]),
        "k": "#1a1418", "M": "#7a4030",
    }
