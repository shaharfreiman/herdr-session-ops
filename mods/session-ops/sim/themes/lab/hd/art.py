import math

import numpy as np

OUT = "#14101c"
ITEM = (18, 16)
STAFF = (12, 21)
RED, BLUE, AMBER = "#e0303c", "#3a7af0", "#f0a020"


def hx(h):
    if not isinstance(h, str):
        return tuple(int(v) for v in h)
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in hx(c))


COMMON = {"e": "#14101c", "h": "#ffffff", "w": "#f4f2ff", "k": "#14101c", "m": "#5a1a2a", "q": "#f08a9a"}


def mirror(half):
    return [r + r[::-1] for r in half]


def spec(rows, pal, extra=()):
    width = max(len(r) for r in rows)
    grid = [list(r.ljust(width, ".")) for r in rows]
    for x, y, ch in extra:
        grid[y][x] = ch
    p = dict(COMMON)
    p.update(pal)
    return {"grid": grid, "pal": p}


def render(sp, accent=None, outline=OUT):
    g = sp["grid"]
    h, w = len(g), len(g[0])
    pal = dict(sp["pal"])
    if accent:
        pal["C"] = accent
        pal["D"] = shade(accent, 0.62)
    a = np.zeros((h + 2, w + 2), bool)
    c = np.zeros((h + 2, w + 2, 3))
    for y in range(h):
        for x in range(w):
            ch = g[y][x]
            if ch != ".":
                a[y + 1, x + 1] = True
                c[y + 1, x + 1] = hx(pal[ch])
    return outlined(a, c, outline)


def outlined(a, c, outline=OUT):
    h, w = a.shape
    oa, oc = a.copy(), c.copy()
    ol = hx(outline)
    for y in range(h):
        for x in range(w):
            if a[y, x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and a[yy, xx]:
                    oa[y, x] = True
                    oc[y, x] = ol
                    break
    return oa, oc


def to_rgba(a, c):
    out = np.zeros(a.shape + (4,), np.uint8)
    out[..., :3] = np.clip(c, 0, 255)
    out[..., 3] = a * 255
    return out


def fit(rgba, size):
    W, H = size
    h, w = rgba.shape[:2]
    out = np.zeros((H, W, 4), np.uint8)
    x0 = (W - w) // 2
    y0 = H - h
    sx0, sy0 = max(0, -x0), max(0, -y0)
    out[max(0, y0):max(0, y0) + h - sy0, max(0, x0):max(0, x0) + w - sx0] = rgba[sy0:, sx0:sx0 + min(w - sx0, W - max(0, x0))]
    return out


def grade(rgba, tint=(0.94, 0.94, 1.02)):
    out = rgba.copy()
    out[..., :3] = np.clip(out[..., :3] * np.array(tint), 0, 255)
    return out


class Spr:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.a = np.zeros((h, w), bool)
        self.c = np.zeros((h, w, 3))

    def put(self, x, y, col):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = True
            self.c[y, x] = hx(col)

    def clear(self, x, y):
        x, y = int(x), int(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = False

    def rect(self, x0, y0, x1, y1, col):
        for y in range(int(y0), int(y1)):
            for x in range(int(x0), int(x1)):
                self.put(x, y, col)

    def ellipse(self, cx, cy, rx, ry, col):
        for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
            for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
                if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1:
                    self.put(x, y, col)

    def ring(self, cx, cy, r0, r1, colf):
        for y in range(self.h):
            for x in range(self.w):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if r0 <= d <= r1:
                    col = colf(x, y, d)
                    if col:
                        self.put(x, y, col)

    def rgba(self, outline=OUT, border=True):
        if not border:
            return to_rgba(self.a, self.c)
        a, c = outlined(self.a, self.c, outline)
        return to_rgba(a, c)


SKIN = "#f2c29a"
SKIN2 = "#b97a52"

ALIENS = [
    spec([
        "..........yy....",
        "..........k.....",
        ".....LLLLLk.....",
        "...LLgggggLLL...",
        "..LggwwwwwwggL..",
        ".Lggwwwwwwwwggg.",
        ".ggwwwwkkhwwwgg.",
        "gggwwwwkkkwwwggg",
        "gggwwwwwkwwwwggg",
        "ggggwwwwwwwwgggg",
        "gggggggmmmgggggG",
        "GCCCCCCCCCCCCCCG",
        ".GgggggDggggggG.",
        "..GGG..GG..GGG..",
    ], {"L": "#a6f070", "g": "#5ec448", "G": "#2f8a3a", "y": "#fff06a"}),
    spec([
        ".hw..........wh.",
        "wkkw........wkkw",
        ".ww..........ww.",
        "..P..........P..",
        "..PP.LLLLLL.PP..",
        "...PLppppppLP...",
        "...Lpppppppppp..",
        "..Lpphpppphppp..",
        "..pppkppppkpppP.",
        "..ppppppmmppppP.",
        "..pppppppppppPP.",
        "..CCCCCDCCCCCCC.",
        ".pP.pP.pP.pP.pP.",
        "P..P..P..P..P..P",
    ], {"L": "#d8a2ff", "p": "#a066e0", "P": "#6a3aa8"}),
    spec([
        "OO............OO",
        "OoO..........OoO",
        ".OO..w.ww.w..OO.",
        "..O.wkwkkwkw.O..",
        "..O.LwLwwLwL.O..",
        "...OLoooooooOO..",
        "...LoooooooooO..",
        "..LooooooooooOO.",
        "..ooommmmmmooOO.",
        "..oooowwwwoooOO.",
        "..CCCCCCCCCCCDO.",
        "...OoooooooooO..",
        "..O.O.O..O.O.O..",
        ".O..O.O..O.O..O.",
    ], {"o": "#f08a3a", "O": "#b0501e", "L": "#ffc070"}),
    spec([
        "....LLLLLLLL....",
        "..LLttttttttLL..",
        ".LtthttttttttTL.",
        ".tthtttttttttTT.",
        "Lttttwkttwkttttl",
        "tttttkkttkkttttT",
        "ttttttttttttttTT",
        "tttttttmmtttttTT",
        "CCCCCCCCCCCCCCCD",
        ".t.T.t.T.t.T.t..",
        ".t.T.t.T.t.T.t..",
        "..t.T..t..T.t...",
        "..t..T.t.T..t...",
        "...t...t...t....",
    ], {"L": "#b8fff0", "t": "#4ad8c8", "T": "#24908a", "l": "#24908a"}),
    spec([
        "..k..........k..",
        "..kk........kk..",
        "...kffffffffk...",
        "..fFffffffffFf..",
        ".fFfwwwffwwwfFf.",
        ".ffwwkkffwkkwff.",
        "fFfwkhkffkhkwfFf",
        "ffffwwwffwwwffff",
        "fFfffffqqfffffFf",
        "ffffffmmmmffffff",
        ".fFffffmmffffFf.",
        ".ffCCCCCCCCCCDf.",
        "..fFffffffffFf..",
        "...ff......ff...",
    ], {"f": "#f070b8", "F": "#c04888", "k": "#f6e6b0"}),
    spec([
        ".a............a.",
        "..a..........a..",
        "...aYYYYYYYYa...",
        "..YyyyyyyyyyyY..",
        ".YyGGGGyyGGGGyY.",
        ".YGgggkGGgggkGY.",
        ".YGghgkGGghgkGY.",
        "wwYGGGGyyGGGGYww",
        "wWYyyyyyyyyyyYWw",
        "wWYyyymmmmyyyYWw",
        ".wCCCCCCCCCCCDw.",
        "..YyYyYyYyYyYY..",
        "..kk.Yy..Yy.kk..",
        ".kk..k....k..kk.",
    ], {"Y": "#b08a10", "y": "#f6d040", "G": "#3a3a4a", "g": "#7ae0ff", "a": "#3a3a4a", "w": "#d0f0ff", "W": "#9ac8e0"}),
]

TASKS = [
    spec([
        "KKKKK......KKKKK",
        "..kk........kk..",
        "...kAAAAAAAAk...",
        "..AaaaaaaaaaaA..",
        ".AaGGGGGGGGGGaA.",
        ".AaGgkggggkgGaA.",
        ".AaGggggggggGaA.",
        ".AaGgggmmgggGaA.",
        ".AaGGGGGGGGGGaA.",
        "..AaaaaaaaaaaA..",
        "...AAAAAAAAAA...",
        "....k......k....",
        "...rr......rr...",
    ], {"A": "#a06a10", "a": AMBER, "G": "#2a2a38", "g": "#ffd27a", "r": "#ff6a3a", "K": "#8a8a9a"}),
    spec([
        "......r.........",
        "......k.........",
        "...AAAAAAAA.....",
        "..AaaaaaaaaA....",
        "..AaGGGGGGaA....",
        "..AaGgkgkGaA....",
        "..AaGGmmGGaA....",
        "..AAAAAAAAAA....",
        ".s.MMMMMMMM.s...",
        ".sMMaaaaaaMMs...",
        ".s.MaRRgGaM.s...",
        "...MaaaaaaM.....",
        "...MM....MM.....",
        "..kkk....kkk....",
    ], {"A": "#8a8a9a", "a": "#c8c8d8", "G": "#2a2a38", "g": "#ffd27a", "M": "#a06a10", "s": "#8a8a9a", "R": "#ff4a3a", "r": "#ffd040"}),
    spec([
        "....cccccccc....",
        "...cAAAAAAAAc...",
        "...AwwwwwwwwA...",
        "...AwkkwkkkwA...",
        "...AwwwwwwwwA...",
        "...AwkkkwkkwA...",
        "...AwwwwwwwwA...",
        "...AwGkwwGkwA...",
        "...AwwwmmwwwA...",
        "...AAAAAAAAAA...",
        "....aaaaaaaa....",
        ".....aAAAAa.....",
        "......rrrr......",
        ".......rr.......",
    ], {"A": "#a06a10", "a": AMBER, "c": "#c8c8d8", "w": "#fff4d8", "G": "#2a2a38", "r": "#ff8a3a"}),
]


def person(top, face, body, pal):
    rows = top + face + body
    p = {"s": SKIN, "S": "#d89a72", "k": "#2a2030", "P": "#3a3e58"}
    p.update(pal)
    return spec(rows, p)


FACE = [
    ".ssssssss.",
    ".sesssses.",
    ".ssssssss.",
    ".sqssssqs.",
    "..ssmmss..",
    "...ssss...",
]

SCIENTIST = person(
    ["...bbbb...", "..aaaaaa..", ".aGGaaGGa."],
    [".ssssssss.", ".sesssses.", ".sqssssqs.", "..ssmmss..", "...ssss..."],
    [
        "..WWttWW..",
        ".WWWttWWW.",
        "WWWWttWWWW",
        "WW.WttW.WW",
        "WW.WWWW.WW",
        "ss.WWWW.ss",
        "..PPPPPP..",
        "..PP..PP..",
        "..PP..PP..",
        ".kkk..kkk.",
    ],
    {"b": "#4a2a3a", "a": "#6a3a4a", "G": "#c070ff", "W": "#f2f4fa", "t": "#2ab8b0", "P": "#3a3e58"},
)
SCIENTIST["grid"] = SCIENTIST["grid"][:19]

CLONE = person(
    ["...ssss...", "..ssssss.."],
    [".ssssssss.", ".sesssses.", ".sesssses.", ".ssssssss.", "..ssmmss..", "...ssss..."],
    [
        "..WWWWWW..",
        ".WWcnncWW.",
        "WWWWccWWWW",
        "WW.WWWW.WW",
        "WW.cccc.WW",
        "ss.WWWW.ss",
        "..WWWWWW..",
        "..WW..WW..",
        "..WW..WW..",
        ".ccc..ccc.",
    ],
    {"s": "#b8ecb0", "S": "#88c080", "W": "#e8f4f4", "c": "#2ad0e0", "n": "#14101c", "q": "#e8a0b0", "e": "#1a3a2a"},
)
CLONE["grid"] = CLONE["grid"][:19]

SCOUT = spec([
    "..OOOOOO..",
    ".OOOOOOOO.",
    "OvvvvvvvvO",
    "OvsessesvO",
    "OvhsssssvO",
    "OvssmmssvO",
    "OOvvvvvvOO",
    ".OOOOOOOO.",
    "OOOYYYYOOO",
    "OOOOOOOOOO",
    "OO.OOOO.OO",
    "OO.YYYY.OO",
    "kk.OOOO.kk",
    "..OOOOOO..",
    "..OO..OO..",
    "..OO..OO..",
    "..OO..OO..",
    ".kkk..kkk.",
], {"O": "#f07a28", "Y": "#ffe04a", "v": "#9ad8ff", "s": SKIN, "k": "#2a2030", "h": "#e0f6ff"})

PILOT = person(
    ["..BBBBBB..", ".BBGGBGGB.", "BBBggBggBB"],
    [".BsssssssB", ".BesssessB", ".ssssssss.", "..ssmmss..", "...ssss..."],
    [
        "..RRRRRR..",
        ".JJRRJJJJ.",
        "JJJJRJJJJJ",
        "JJ.JJYJ.JJ",
        "JJ.JJJJ.JJ",
        "ss.JJJJ.ss",
        "..PPPPPP..",
        "..PP..PP..",
        "..PP..PP..",
        ".kkk..kkk.",
    ],
    {"B": "#6a4024", "G": "#3a3a4a", "g": "#9ae8ff", "R": "#e0303c", "J": "#8a5a32", "Y": "#ffd040", "s": SKIN2, "S": "#8a5a3a"},
)
PILOT["grid"] = [r[:10] for r in PILOT["grid"][:19]]


def walker(hair, shirt, pants, skin=SKIN):
    return spec([
        "...hhhhhh...",
        "..hhhhhhhh..",
        "..hssssssh..",
        "..sesssses..",
        "..ssssssss..",
        "..sqssmmqs..",
        "...ssssss...",
        "..TTTTTTTT..",
        ".TTTTTTTTTT.",
        ".sTTTTTTTTs.",
        "...PPPPPP...",
        "...PP..PP...",
        "..kkk..kkk..",
    ], {"h": hair, "s": skin, "T": shirt, "P": pants})


WALKERS = [
    walker("#3a2418", "#5aa0d0", "#3a3e58"),
    walker("#e0b050", "#c05a8a", "#2a3a4a"),
    walker("#202028", "#6ab06a", "#4a3a2a", SKIN2),
]


def svg_text(rgba):
    h, w = rgba.shape[:2]
    rects = []
    for y in range(h):
        x = 0
        while x < w:
            if rgba[y, x, 3] == 0:
                x += 1
                continue
            col = tuple(int(v) for v in rgba[y, x, :3])
            run = 1
            while x + run < w and rgba[y, x + run, 3] and tuple(int(v) for v in rgba[y, x + run, :3]) == col:
                run += 1
            rects.append(f'<rect x="{x}" y="{y}" width="{run}" height="1" fill="#{col[0]:02x}{col[1]:02x}{col[2]:02x}"/>')
            x += run
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" shape-rendering="crispEdges">' + "".join(rects) + "</svg>\n"


def item_sprite(sp, accent):
    a, c = render(sp, accent)
    return grade(fit(to_rgba(a, c), ITEM))


def staff_sprite(sp):
    a, c = render(sp)
    return grade(fit(to_rgba(a, c), STAFF))


def saucer():
    s = Spr(36, 18)
    s.ellipse(18, 6.5, 7, 6, "#7ad8ff")
    s.ellipse(16.5, 5, 3.5, 3, "#c8f4ff")
    s.put(14, 3, "#ffffff")
    s.put(15, 3, "#ffffff")
    s.rect(11, 9, 25, 10, "#3a8ab0")
    s.ellipse(18, 12, 17, 4.2, "#b8c0d0")
    s.ellipse(18, 11.2, 16, 2.6, "#e2e8f2")
    for x in range(2, 34):
        y = 12
        if s.a[y, x]:
            s.put(x, y, "#ffd040" if (x // 2) % 2 else "#14101c")
            s.put(x, y + 1, "#f0b020" if (x // 2) % 2 else "#2a2030")
    s.ellipse(18, 15, 9, 2, "#6a7088")
    for lx in (8, 14, 22, 28):
        s.put(lx, 15, "#ffe9a0")
    s.rect(4, 11, 7, 12, "#ff4a3a")
    s.rect(29, 11, 32, 12, "#4aff8a")
    return s.rgba()


def gate(active=True):
    s = Spr(52, 50)
    frame, frame_hi, frame_lo = "#5a6278", "#8a94ae", "#363c50"
    s.rect(0, 0, 52, 11, frame_lo)
    s.rect(1, 1, 51, 10, frame)
    s.rect(1, 1, 51, 2, frame_hi)
    s.rect(2, 2, 34, 10, "#f2dcaa" if active else "#5a5448")
    s.rect(2, 9, 34, 10, "#c8a870" if active else "#4a4438")
    for i, col in enumerate(("#ff4a3a", "#ffd040", "#4aff8a")):
        s.rect(37 + i * 5, 4, 40 + i * 5, 7, col if active else "#2a2a34")
    cx, cy = 26, 30
    s.rect(4, 11, 10, 46, frame)
    s.rect(4, 11, 5, 46, frame_hi)
    s.rect(42, 11, 48, 46, frame)
    s.rect(47, 11, 48, 46, frame_lo)

    def ringcol(x, y, d):
        ang = math.atan2(y - cy, x - cx)
        if d > 17.5:
            return frame_lo
        seg = int((ang + math.pi) / (math.pi / 6)) % 2
        if d > 15:
            return frame_hi if y < cy else frame
        return ("#ffb347" if seg else "#ff7a2a") if active else "#4a4a58"

    s.ring(cx, cy, 13, 18.5, ringcol)
    for y in range(s.h):
        for x in range(s.w):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if d < 13:
                if active:
                    t = d / 13
                    ang = math.atan2(y - cy, x - cx) + d * 0.35
                    swirl = (math.sin(ang * 3) + 1) / 2
                    base = np.array([60, 20, 120]) * (1 - t) + np.array([150, 90, 255]) * t
                    col = base + swirl * np.array([90, 70, 0])
                    if d < 3:
                        col = np.array([255, 240, 255])
                    s.put(x, y, tuple(int(min(255, v)) for v in col))
                else:
                    s.put(x, y, "#161420" if (x + y) % 3 else "#1e1a2a")
    s.rect(2, 44, 50, 50, frame_lo)
    s.rect(3, 44, 49, 46, frame_hi)
    s.rect(14, 46, 38, 49, "#9a6aff" if active else "#3a3448")
    for x in range(4, 48, 4):
        s.put(x, 48, "#ffd040" if active else "#4a4438")
    return s.rgba()


def crate():
    s = Spr(22, 20)
    rim, rim_hi = "#5ad8ff", "#d8f8ff"
    for y in range(20):
        for x in range(22):
            d = ((x + 0.5 - 11) / 10.6) ** 2 + ((y + 0.5 - 10) / 9.6) ** 2
            if 0.8 <= d <= 1.0:
                s.put(x, y, rim)
    for x, y in ((4, 4), (5, 3), (6, 2), (7, 2), (3, 5), (3, 6)):
        s.put(x, y, rim_hi)
    s.rect(7, 17, 15, 20, "#3a4a5a")
    s.rect(8, 18, 14, 19, "#7af0ff")
    return s.rgba(border=False)


def prop_capture():
    s = Spr(10, 10)
    s.rect(1, 5, 7, 7, "#6a7088")
    s.rect(1, 5, 7, 6, "#9aa2b8")
    s.rect(2, 7, 4, 9, "#3a3e50")
    s.ellipse(7.5, 4, 2.4, 2.4, "#5ad8ff")
    s.put(7, 3, "#e0ffff")
    return s.rgba()


def prop_scanner():
    s = Spr(10, 10)
    s.rect(2, 1, 8, 9, "#4a5068")
    s.rect(3, 2, 7, 6, "#7aff9a")
    s.put(4, 3, "#e0ffe8")
    s.rect(4, 7, 6, 8, "#ff4a3a")
    return s.rgba()


def prop_calibrator():
    s = Spr(10, 10)
    s.rect(4, 4, 6, 10, "#c8ccd8")
    s.rect(2, 1, 4, 5, "#c8ccd8")
    s.rect(6, 1, 8, 5, "#c8ccd8")
    s.put(2, 1, "#ffd040")
    s.put(7, 1, "#ffd040")
    return s.rgba()


def prop_polish():
    s = Spr(10, 10)
    s.rect(3, 3, 7, 10, "#3a8ae0")
    s.rect(3, 3, 4, 10, "#7ab8ff")
    s.rect(4, 1, 6, 3, "#e8e8f0")
    s.rect(6, 1, 9, 2, "#e8e8f0")
    s.put(9, 0, "#c8f0ff")
    return s.rgba()


def bell():
    s = Spr(12, 8)
    s.ellipse(6, 4.5, 4, 4, "#ff3a3a")
    s.rect(1, 6, 11, 8, "#4a5068")
    s.put(4, 2, "#ffd0d0")
    s.put(5, 2, "#ffffff")
    return s.rgba()


def vial():
    s = Spr(6, 8)
    s.rect(2, 0, 4, 2, "#c8ccd8")
    s.rect(1, 2, 5, 8, "#3aff8a")
    s.rect(1, 2, 2, 8, "#b0ffd0")
    return s.rgba()
