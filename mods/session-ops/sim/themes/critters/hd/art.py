import math
import os

import numpy as np

OUTLINE = "#1c1420"
TINT = np.array([0.9, 0.9, 0.98])
RED, BLUE, AMBER = "#d8343c", "#2f6fe0", "#f0a020"
ITEM = (18, 16)
STAFF = (12, 21)


def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(c, f):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v * f))) for v in hx(c))


def mirror(half):
    return [r + r[::-1] for r in half]


def grid_of(rows, extra=(), eyes=(), eye_h=2, width=None):
    w = width or max(len(r) for r in rows)
    g = [list(r.ljust(w, ".")) for r in rows]
    for (x, y) in eyes:
        for xx, yy in ((x, y), (w - 2 - x, y)):
            for dy in range(eye_h):
                g[yy + dy][xx] = "e"
                g[yy + dy][xx + 1] = "e"
            g[yy][xx] = "h"
    for (x, y, ch) in extra:
        g[y][x] = ch
    return g


def render(g, pal, size, accent=None, outline=OUTLINE, tint=True):
    p = {"e": "#1c1420", "h": "#ffffff", "C": accent or "#888888", "K": shade(accent or "#888888", 0.7), "n": "#2a1a1a", "p": "#f08a9a"}
    p.update(pal)
    if accent:
        p["C"], p["K"] = accent, shade(accent, 0.7)
    W, H = size
    gh, gw = len(g), len(g[0])
    ox = (W - gw) // 2
    oy = H - 1 - gh
    a = np.zeros((H, W), bool)
    c = np.zeros((H, W, 3))
    for y in range(gh):
        for x in range(gw):
            ch = g[y][x]
            if ch != ".":
                a[oy + y, ox + x] = True
                c[oy + y, ox + x] = hx(p[ch])
    out = a.copy()
    ol = hx(outline)
    for y in range(H):
        for x in range(W):
            if a[y, x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < W and 0 <= yy < H and a[yy, xx]:
                    out[y, x] = True
                    c[y, x] = ol
                    break
    if tint:
        c = c * TINT
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = np.clip(c, 0, 255)
    rgba[..., 3] = out * 255
    return rgba


FOX = dict(rows=mirror([
    ".o......",
    ".oO.....",
    ".oIO....",
    ".oIOoooo",
    "..oooooo",
    ".ooooooo",
    ".ooooooo",
    "..owwwww",
    "...wwwwn",
    "..CCCCCC",
    "..ooKCoo",
    "..oowwww",
    "..oowwww",
    "...dd...",
]), eyes=[(3, 5)], extra=[(14, 9, "o"), (15, 8, "o"), (15, 7, "o"), (14, 7, "o"), (15, 6, "w"), (14, 6, "w"), (14, 10, "o"), (10, 10, "o"), (9, 10, "C"), (6, 10, "C"), (5, 10, "o")],
    pal={"o": "#ec7a30", "O": "#b8521a", "w": "#fbe6c4", "I": "#f2a0a0", "d": "#6a3a20"})

MOSS = dict(rows=mirror([
    "....gggG",
    "..glgggg",
    ".ggGglgg",
    ".gGggggG",
    "SSSSSSSS",
    ".ttttttt",
    ".ttttttt",
    ".ttttttt",
    "..ttttpt",
    "..CCCCCC",
    ".ttLLLLL",
    ".tLLLLLL",
    "..LLLLLL",
    "..tt....",
]), eyes=[(3, 5)], extra=[(7, 8, "m"), (8, 8, "m")],
    pal={"g": "#4a8a3a", "G": "#2e6a2a", "l": "#8ac860", "S": "#c8a060", "t": "#8ad0a8", "L": "#f0e08a", "m": "#2a4a2a"})

HEDGE = dict(rows=mirror([
    "...k.k.k",
    "..kKkKkK",
    ".kKkkkkk",
    "kKkkkkkk",
    "kkkkkwww",
    "kKkkwwww",
    "kkkwwwww",
    "kKkwwwww",
    ".kkwwpwn",
    "..CCCCCC",
    ".kkkwwww",
    "..kkwwww",
    "...ww...",
]), eyes=[(5, 5)],
    pal={"k": "#7a5232", "K": "#c89a68", "w": "#f6dcb4", "n": "#3a2018"})

PEBBLE = dict(rows=mirror([
    "......Xx",
    ".R...XxY",
    ".RR.rrrr",
    ".Rrrrrrr",
    ".rrrrrrr",
    "rrrrrrrr",
    "rrrrrrrr",
    "rrrrrrqq",
    ".rrrqqqn",
    "..CCCCCC",
    "..rrRrrr",
    "..rrrrrr",
    "..RRrrrr",
    "..rr....",
]), eyes=[(3, 5)],
    pal={"r": "#9a9cac", "R": "#6a6c80", "q": "#d0d2dc", "x": "#b070f0", "X": "#7a40c0", "Y": "#e8c8ff"})

OWL = dict(rows=mirror([
    ".B......",
    ".BB.....",
    ".bbbbbbb",
    "bbfffbbb",
    "bfffffbb",
    "bfffffby",
    "bbfffbby",
    "bbbbbbbb",
    ".CCCCCCC",
    "bbLsLsLL",
    "bbLLLLLL",
    ".bLsLsLL",
    "..bbbbbb",
    "...yy...",
]), eyes=[(3, 4)],
    pal={"b": "#9a6a3e", "B": "#6e4a2a", "f": "#f2e4c8", "y": "#ffb21a", "L": "#d8b688", "s": "#9a6a3e"})

ACORN = dict(rows=mirror([
    ".......s",
    "....aAaa",
    "..aAaAaA",
    ".aAaAaAa",
    "AAAAAAAA",
    ".nnnnnnn",
    ".nnnnnnn",
    ".nnnnnnn",
    ".npnnnnn",
    "..CCCCCC",
    "..nnNNNN",
    "...nnnnn",
    "....nnnn",
    "...nn...",
]), eyes=[(3, 5)], extra=[(7, 8, "m"), (8, 8, "m")],
    pal={"s": "#5a3a20", "a": "#8a5a2e", "A": "#6a4020", "n": "#e0a860", "N": "#f0c888", "m": "#7a3a20"})

FLUFF = dict(rows=mirror([
    "...wwwWw",
    ".wwWwwww",
    "wwwwwggg",
    "wWwwgggg",
    "Gwwggggg",
    "wwwggggg",
    "wwwggggg",
    "Wwwwgggg",
    ".wwwwggg",
    "..CCCCCC",
    "wwwwwwww",
    "wWwwwwww",
    ".wwwWwww",
    "...gg...",
]), eyes=[(5, 5)], extra=[(7, 8, "q"), (8, 8, "q")],
    pal={"w": "#f4f0ea", "W": "#c8c0d0", "g": "#5a5468", "G": "#3a3448", "q": "#f08a9a"})

LOP = dict(rows=mirror([
    "...ll...",
    "..lil...",
    "..lil...",
    "..lil...",
    "..llllll",
    ".lllllll",
    ".lllllll",
    ".lllllll",
    ".lp" "llwww",
    "..CCCCCC",
    "..llwwww",
    "..llwwww",
    "...lllll",
    "..ww....",
]), eyes=[(3, 6)], extra=[(7, 8, "n"), (8, 8, "n")],
    pal={"l": "#b8a0e0", "L": "#8a70b8", "i": "#f4a8c0", "w": "#f4ecf8", "n": "#d0608a"})

NEWT = dict(rows=mirror([
    "r.......",
    "rr.kkkkk",
    ".rkkkkkk",
    "rrkkkkkk",
    ".rkkkkkk",
    "rrkkkkkk",
    "..kkkkkk",
    "..kkkkkk",
    "...CCCCC",
    "..kkLLLL",
    "..kkLLLL",
    "...kkLLL",
    "..kk.kkk",
    "..kk....",
]), eyes=[(3, 3)], extra=[(7, 6, "m"), (8, 6, "m"), (6, 5, "m"), (9, 5, "m")],
    pal={"k": "#f4a0b8", "K": "#d07890", "r": "#e8507a", "L": "#ffe0ea", "m": "#8a3050"})

PIP = dict(rows=mirror([
    "......Y.",
    "....yyyy",
    "...yyyyy",
    "..yyyyyy",
    "..yyyyyy",
    ".yyyyyyy",
    ".yyyyyyb",
    "Yyyyyyyy",
    "YYyCCCCC",
    "Yyyyyyww",
    ".yyyywww",
    "..yyyyyy",
    "....b...",
]), eyes=[(4, 4)],
    pal={"y": "#f8d040", "Y": "#d09a20", "b": "#f07a2a", "w": "#fff4c0"})

FROG = dict(rows=mirror([
    "..ggg...",
    ".gwwwg..",
    ".gwwwggg",
    "gggggggg",
    "gggggggg",
    "gGgggggg",
    ".gmmmmmm",
    ".gggLLLL",
    "..CCCCCC",
    ".ggLLLLL",
    "gggLLLLL",
    "ggg.LLLL",
    "GGg..ggg",
]), eyes=[(2, 1)],
    pal={"g": "#5ab04a", "G": "#3a7a34", "w": "#ffffff", "L": "#d8f0a0", "m": "#2a5a2a"})

BAT = dict(rows=mirror([
    "..N.....",
    ".NnN.nnn",
    "..nnnnnn",
    "v.nnnnnn",
    "vvnnnnnn",
    "vvnnnnnn",
    "vVvnwwww",
    "vVvnwwwn",
    "vv.CCCCC",
    "v..nwwww",
    "...nwwww",
    "...nnnnn",
    "...NN...",
]), eyes=[(4, 4)],
    pal={"n": "#d8a070", "N": "#a87040", "v": "#7a5ab0", "V": "#5a3a90", "w": "#fbecd8"})

BEETLE = dict(rows=mirror([
    "..k.....",
    "...k....",
    "...kkkkk",
    "..kkkkkk",
    "..kkkkkk",
    "...CCCCC",
    ".bbbbbbb",
    "bBbbbbbK",
    "bBbbbbbK",
    "bbbbbbbK",
    ".bbbbbbK",
    "..bbbbbK",
    ".k.k..k.",
]), eyes=[(4, 3)],
    pal={"k": "#4a4a6a", "b": "#3a6ab0", "B": "#8ab8f0", "K": "#1c2a4a", "e": "#1c1420", "h": "#ffe070"})

BANDIT = dict(rows=mirror([
    ".G......",
    ".gG.....",
    ".ggggggg",
    ".gwwwggg",
    "gkkkkkkg",
    "gkkkkkwg",
    ".gwwwwww",
    "..wwwwwn",
    "..CCCCCC",
    "..ggwwww",
    "..gggwww",
    "..gggggg",
    "..kk....",
]), eyes=[(3, 4)], extra=[(15, 8, "g"), (15, 9, "k"), (15, 10, "g"), (14, 11, "k"), (15, 7, "g")],
    pal={"g": "#8a8a9a", "G": "#5a5a6a", "w": "#f0f0f4", "k": "#2a2a34", "e": "#2a2a34", "h": "#fff4c0"})

MOLE = dict(rows=mirror([
    "...yyyyy",
    "..yyyyyy",
    ".YYYYYYY",
    "..mmmmmm",
    ".mmmmmmm",
    ".mmmmmmm",
    ".mmmmmpp",
    "..mmmmmm",
    "..CCCCCC",
    ".wmmmmmm",
    "ww.mmmmm",
    "...mmmmm",
    "...mm...",
]), eyes=[(4, 4)], eye_h=1, extra=[(5, 1, "Y"), (6, 0, "Y")],
    pal={"y": "#ffd040", "Y": "#c89020", "m": "#6a5a6a", "w": "#f4e0d0", "p": "#f08a9a"})

SKIN = {"s": "#f2c29a", "S": "#d89a72", "q": "#f09a8a", "m": "#a84a3a"}
SKIN2 = {"s": "#c8865a", "S": "#a0663e", "q": "#c06a5a", "m": "#7a3a2a"}

FACE = [
    ".assssssa.",
    ".sesssses.",
    ".shsssshs.",
    ".sqssssqs.",
    "..ssmmss..",
    "...ssss...",
]


def person(hatrows, body, pal, skin=SKIN, face=None, extra=()):
    rows = hatrows + (face or FACE) + body
    p = dict(skin)
    p.update({"k": "#2c2026", "B": "#5a3a22"})
    p.update(pal)
    g = grid_of(rows, extra=extra)
    for y, r in enumerate(g):
        for x, ch in enumerate(r):
            if ch == "h" and y < 10:
                g[y][x] = "s"
    g[3][2], g[3][7] = "e", "e"
    g[4][2], g[4][7] = "e", "e"
    g[3][2] = "h"
    g[3][7] = "h"
    return dict(grid=g, pal=p)


HEALER = person(["..aaaaaa..", ".aaaaaaaa."], [
    "..TTTTTT..",
    ".TTTrTTTT.",
    "TTTrrrTTTT",
    "TT.TrTT.TT",
    "TT.TTTT.TT",
    "ss.TTTT.ss",
    "..PPPPPP..",
    "..PPPPPP..",
    "..PP..PP..",
    "..PP..PP..",
    ".kkk..kkk.",
], {"a": "#2a6a6a", "T": "#f4f6f6", "r": "#e04a5a", "P": "#5ac0a8"}, extra=[(1, 0, "w"), (4, 0, "w"), (5, 0, "w"), (8, 0, "w"), (4, 1, "R"), (5, 1, "R")])
HEALER["pal"].update({"w": "#f4f6f6", "R": "#e04a5a"})

SCOUT = person(["..GGGGGG..", "GGGGGGGGGG"], [
    "..VwwwwV..",
    ".VVwwwwVV.",
    "VVVwwwwVVV",
    "VV.VVVV.VV",
    "VV.VVVV.VV",
    "ss.BBBB.ss",
    "..PPPPPP..",
    "..PPPPPP..",
    "..ss..ss..",
    "..ss..ss..",
    ".kkk..kkk.",
], {"a": "#6a4026", "G": "#3a8a4a", "V": "#e8742a", "w": "#f4f0e8", "P": "#7a5a3a"}, extra=[(8, 1, "g"), (9, 1, "g")])
SCOUT["pal"]["g"] = "#2a6a38"

COURIER = person([".LLLLLLLL.", "LoOLLLoOLL"], [
    "..rrrrrr..",
    ".JrrJJJJJ.",
    "JJJJJJJJJJ",
    "JJ.JJJJ.JJ",
    "JJ.JJJJ.JJ",
    "ss.JBBJ.ss",
    "..PPPPPP..",
    "..PPPPPP..",
    "..PP..PP..",
    "..PP..PP..",
    ".kkk..kkk.",
], {"a": "#4a3020", "L": "#7a4a28", "o": "#9ae0ff", "O": "#e0f8ff", "r": "#d83a3a", "J": "#a8683a", "P": "#3a3a50"})

BOT = dict(grid=grid_of([
    "....r.....",
    "....g.....",
    "..wwwwww..",
    ".wwwwwwww.",
    ".wVVVVVVw.",
    ".wVcVVcVw.",
    ".wVVVVVVw.",
    "..wwwwww..",
    "...gggg...",
    ".wwwwwwww.",
    "gwwwRRwwwg",
    "gwwRRRRwwg",
    "gwwwRRwwwg",
    "gwwwwwwwwg",
    ".wwwwwwww.",
    "..gggggg..",
    ".GGGGGGGG.",
    ".GkGkkGkG.",
    "..GGGGGG..",
]), pal={"r": "#ff4a4a", "g": "#8a96a8", "G": "#4a5468", "k": "#2a2a34", "w": "#eef4f8", "V": "#1a2a3a", "c": "#7affd8", "R": "#e04a5a"})


def variant(base, pal):
    d = dict(base)
    d["pal"] = {**base["pal"], **pal}
    return d


ITEMS = {
    "rc": [FOX, MOSS, HEDGE, PEBBLE, OWL, ACORN],
    "cmt": [FLUFF, LOP, NEWT, PIP, FROG, BAT],
    "task": [BEETLE, BANDIT, MOLE],
    "walker": [
        variant(FOX, {"o": "#9a6a40", "O": "#6a4428", "C": "#9a6a40", "K": "#9a6a40"}),
        variant(LOP, {"l": "#a8a8b4", "L": "#7a7a88", "C": "#a8a8b4", "K": "#a8a8b4"}),
        variant(PIP, {"y": "#5a9ae8", "Y": "#3a6ab0", "C": "#5a9ae8", "K": "#5a9ae8", "w": "#e8f4ff"}),
    ],
}
ACCENT = {"rc": RED, "cmt": BLUE, "task": AMBER, "walker": None}


def creature_rgba(d, accent):
    g = grid_of(d["rows"], extra=d.get("extra", ()), eyes=d.get("eyes", ()), eye_h=d.get("eye_h", 2), width=16)
    pal = dict(d["pal"])
    return render(g, pal, ITEM, accent)


def canvas(w, h):
    return np.zeros((h, w, 4), np.uint8)


def crect(cv, x0, y0, x1, y1, c):
    r, g, b = hx(c)
    cv[max(0, y0):y1, max(0, x0):x1] = (r, g, b, 255)


def cput(cv, x, y, c):
    h, w = cv.shape[:2]
    if 0 <= x < w and 0 <= y < h:
        cv[y, x] = (*hx(c), 255)


def auto_outline(cv, c=OUTLINE):
    a = cv[..., 3] > 0
    h, w = a.shape
    out = cv.copy()
    for y in range(h):
        for x in range(w):
            if a[y, x]:
                continue
            if any(0 <= x + dx < w and 0 <= y + dy < h and a[y + dy, x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out[y, x] = (*hx(c), 255)
    return out


def tinted(cv):
    out = cv.copy().astype(float)
    out[..., :3] *= TINT
    return np.clip(out, 0, 255).astype(np.uint8)


def ferry():
    cv = canvas(72, 24)
    for x in range(1, 71):
        bow = max(0, x - 58)
        top = 12 - bow // 4
        bot = 20 - (bow * bow) // 24 - (1 if x < 3 else 0)
        crect(cv, x, top, x + 1, bot, "#24345e")
        crect(cv, x, top, x + 1, top + 2, "#f4f0e8")
        crect(cv, x, top + 2, x + 1, top + 3, "#d83a3a")
        cput(cv, x, bot - 1, "#1a2448")
    for px in range(8, 58, 8):
        crect(cv, px, 16, px + 3, 18, "#ffe08a")
        cput(cv, px, 16, "#fff4c0")
    crect(cv, 1, 10, 64, 12, "#c89a68")
    crect(cv, 1, 10, 64, 11, "#e0b480")
    crect(cv, 2, 1, 40, 9, "#f4ecd8")
    crect(cv, 2, 1, 40, 2, "#ffffff")
    crect(cv, 2, 8, 40, 10, "#c8b898")
    crect(cv, 42, 0, 58, 10, "#e8e8f0")
    crect(cv, 42, 0, 58, 2, "#d83a3a")
    for wx in (44, 49, 54):
        crect(cv, wx, 3, wx + 3, 7, "#7ac8f0")
        cput(cv, wx, 3, "#dff4ff")
    crect(cv, 44, 8, 56, 10, "#c8c8d8")
    for x in range(58, 66, 2):
        crect(cv, x, 8, x + 1, 10, "#e8e8f0")
    crect(cv, 58, 8, 66, 9, "#e8e8f0")
    crect(cv, 63, 0, 64, 9, "#5a5468")
    crect(cv, 64, 0, 69, 3, "#f0c040")
    cv = auto_outline(cv)
    crect(cv, 41, 0, 42, 10, OUTLINE)
    cv[22:24, :, 3] = 0
    for x in list(range(0, 8)) + list(range(58, 70)):
        if x % 3:
            cv[22, x] = (*hx("#e8f4f8"), 255)
    return tinted(cv)


def balloon():
    cv = canvas(28, 40)
    cx, cy = 13.5, 13.0
    gores = ["#e84a4a", "#f4ecd8", "#e84a4a", "#f4ecd8", "#e84a4a", "#f4ecd8", "#e84a4a"]
    for y in range(0, 28):
        for x in range(0, 28):
            dx, dy = (x + 0.5 - cx) / 13, (y + 0.5 - cy) / 13
            if y > 18:
                dx = (x + 0.5 - cx) / (13 - (y - 18) * 1.2)
            if dx * dx + dy * dy <= 1:
                idx = int((dx + 1) / 2 * 7)
                c = gores[max(0, min(6, idx))]
                if dx < -0.4 or dy > 0.6:
                    c = shade(c, 0.8)
                if dx > -0.5 and dx < -0.1 and dy < -0.4:
                    c = "#ffffff" if c == "#f4ecd8" else "#ff8a7a"
                cput(cv, x, y, c)
    crect(cv, 9, 25, 19, 27, "#c8a060")
    for y in range(27, 33):
        cput(cv, 9 + (y - 27) // 3, y, "#5a3a22")
        cput(cv, 18 - (y - 27) // 3, y, "#5a3a22")
    crect(cv, 12, 28, 16, 30, "#ffb030")
    cput(cv, 13, 28, "#fff0a0")
    crect(cv, 8, 33, 20, 39, "#b88848")
    for x in range(8, 20, 2):
        for y in range(33, 39):
            if (x + y) % 4 == 0:
                cput(cv, x, y, "#8a6030")
    crect(cv, 8, 33, 20, 34, "#d8a868")
    crect(cv, 11, 31, 17, 34, "#e8d8a8")
    cput(cv, 13, 32, "#d83a3a")
    cv = auto_outline(cv)
    return tinted(cv)


def basket():
    cv = canvas(22, 20)
    for x in range(1, 21):
        for y in range(12, 19):
            c = "#c8985a" if (x + y) % 3 else "#9a6a38"
            cput(cv, x, y, c)
        cput(cv, x, 12, "#e0b878")
    for x in (1, 2, 19, 20):
        for y in range(5, 12):
            cput(cv, x, y, "#c8985a" if x in (2, 19) else "#9a6a38")
    for x in range(3, 19):
        y = int(round(5 - 4 * math.sin(math.pi * (x - 2) / 17)))
        cput(cv, x, y, "#a87838")
    crect(cv, 8, 14, 14, 17, "#f4ecd8")
    cput(cv, 10, 15, "#e04a5a")
    cput(cv, 11, 15, "#e04a5a")
    cv = auto_outline(cv)
    return tinted(cv)


SMALL = {
    "capsule": (10, 10, [
        "........",
        "..tttt..",
        ".tTtttt.",
        ".tttttt.",
        ".kkkkkk.",
        ".wwwwww.",
        ".wwgwww.",
        "..wwww..",
    ], {"t": "#3ac0b0", "T": "#a8fff0", "k": "#1c1420", "w": "#f4f0e8", "g": "#ffe060"}),
    "binoculars": (10, 6, [
        "kk..kk..",
        "bbkkbb..",
        "bbbbbb..",
        "gg..gg..",
    ], {"k": "#3a3446", "b": "#5a5468", "g": "#9ae0ff"}),
    "wrench": (10, 10, [
        "......g.",
        ".....gg.",
        "....ggg.",
        "...ggg..",
        "..ggg...",
        ".rgg....",
        "rr......",
        "r.......",
    ], {"g": "#b8c0cc", "r": "#d83a3a"}),
    "bell": (12, 8, [
        "....yy....",
        "...yYyy...",
        "..yYyyyy..",
        "..yyyyyy..",
        ".kkkkkkkk.",
        "kkkkkkkkkk",
    ], {"y": "#f0c040", "Y": "#fff0a0", "k": "#8a5a2a"}),
    "drink": (6, 8, [
        ".cc.",
        ".gg.",
        "gppg",
        "gPpg",
        "gppg",
        "gggg",
    ], {"c": "#a87838", "g": "#d8f0f0", "p": "#f06a9a", "P": "#ffb0d0"}),
}


def small_rgba(name):
    w, h, rows, pal = SMALL[name]
    g = grid_of(rows)
    return render(g, pal, (w, h))


def svg_write(rgba, path):
    h, w = rgba.shape[:2]
    rects = []
    for y in range(h):
        x = 0
        while x < w:
            if rgba[y, x, 3] == 0:
                x += 1
                continue
            c = tuple(int(v) for v in rgba[y, x, :3])
            run = 1
            while x + run < w and rgba[y, x + run, 3] and tuple(int(v) for v in rgba[y, x + run, :3]) == c:
                run += 1
            rects.append(f'<rect x="{x}" y="{y}" width="{run}" height="1" fill="#{c[0]:02x}{c[1]:02x}{c[2]:02x}"/>')
            x += run
    with open(path, "w") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" shape-rendering="crispEdges">{"".join(rects)}</svg>')


def all_sprites():
    out = {}
    for k, lst in ITEMS.items():
        for i, d in enumerate(lst):
            out[f"{k}_{i}"] = creature_rgba(d, ACCENT[k])
    out["bartender"] = render(HEALER["grid"], HEALER["pal"], STAFF)
    out["promoter"] = render(SCOUT["grid"], SCOUT["pal"], STAFF)
    out["driver"] = render(COURIER["grid"], COURIER["pal"], STAFF)
    out["chef"] = render(BOT["grid"], BOT["pal"], STAFF)
    out["bus"] = ferry()
    out["taxi"] = balloon()
    out["crate"] = basket()
    for n in SMALL:
        out[n] = small_rgba(n)
    return out


def write_all(d):
    os.makedirs(d, exist_ok=True)
    for name, rgba in all_sprites().items():
        svg_write(rgba, os.path.join(d, f"{name}.svg"))
