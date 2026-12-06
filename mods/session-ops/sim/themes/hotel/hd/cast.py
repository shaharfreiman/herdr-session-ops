OUTLINE = "#1a1020"

COMMON = {
    "k": "#1a1020",
    "h": "#ffffff",
    "m": "#3a1830",
    "p": "#f4a0b8",
}

RC = {"A": "#ff4048", "a": "#a8182a"}
CMT = {"A": "#4aa2ff", "a": "#1c4ab0"}
TASK = {"A": "#ffb21e", "a": "#b0680e"}

GHOST = {"w": "#eef2fa", "W": "#bcc6e0", "D": "#8a94b8"}


def mirror(half, center=False):
    return [r + (r[-2::-1] if center else r[::-1]) for r in half]


def spec(rows, pal, extra=None, outline=OUTLINE):
    width = max(len(r) for r in rows)
    grid = [list(r.ljust(width, ".")) for r in rows]
    for (x, y, ch) in extra or []:
        grid[y][x] = ch
    p = dict(COMMON)
    p.update(pal)
    return {"grid": grid, "pal": p, "outline": outline}


SHEET = lambda: spec(mirror([
    "......ww",
    "....wwww",
    "...wwwhw",
    "..wwwwww",
    "..wwkkww",
    ".wwwkAww",
    ".wwwwwww",
    ".Wwwppww",
    ".Wwwwwwm",
    "WWwwwwww",
    "WWwwwwww",
    "DWWwwwww",
    "DW.DWWww",
    "D....W.W",
]), GHOST, extra=[(11, 0, "a"), (12, 0, "A"), (12, 1, "A"), (13, 1, "a")])

SKELETON = lambda: spec([
    "....kkkkkkk.....",
    "....kkkkkkk.....",
    "....AAAAAAA.....",
    "..kkkkkkkkkkk...",
    "...bbbbbbbbb....",
    "..bbbbbbbbbbb...",
    "..bkkkbbbkkkb...",
    "..bkAkbbbkAkb...",
    "..bbbbbkbbbbb...",
    "...bwbwbwbwb....",
    "....bbbbbbb.....",
    "..sssWAAAWsss...",
    ".ssssWwAwWssss..",
    ".ss.sWwwwWs.ss..",
], {"b": "#e8e2d0", "s": "#2a2440", "w": "#ffffff", "W": "#d8d4e8"})

MUMMY = lambda: spec(mirror([
    "....bbbb",
    "...bBbbb",
    "..bbbbBb",
    "..BbbbbB",
    "..bkAbbb",
    "..bbbbBk",
    "..BbbbbB",
    "...bBbbb",
    "..AAAAAA",
    ".bbbaAAb",
    "bbBbbbBb",
    "b.bbBbbb",
    "..bbbbbB",
    "..Bbb.bb",
]), {"b": "#e0d2a8", "B": "#a8956a"}, extra=[(10, 4, "k"), (11, 4, "k"), (10, 5, "B"), (11, 5, "b")])

PUMPKIN = lambda: spec(mirror([
    ".......g",
    "......gg",
    "...oOooo",
    "..oOoooo",
    ".oOoyyoo",
    ".oOyyyoo",
    ".oOoooOo",
    ".oOoyoyy",
    "..oOoooy",
    "...oOooo",
    "..aAAAAA",
    ".aAAAAAA",
    "aAAA.AAA",
    "aA....AA",
]), {"o": "#f08a24", "O": "#b85a14", "y": "#ffe86a", "g": "#4a8a32"})

FRANK = lambda: spec(mirror([
    "..kkkkkk",
    "..kkkkkk",
    ".nkgggkk",
    ".ngggggg",
    "..gkkggg",
    "..gkAggg",
    "..gggggg",
    "..Gggkkk",
    "...ggggg",
    ".AAAAkkk",
    "AAAAAkkk",
    "AAaAAkkk",
    "AA.kkkkk",
    "...kk.kk",
]), {"g": "#8ac27a", "G": "#5e9a52", "n": "#8a8a9a"})

LADY = lambda: spec([
    "......wwww......",
    "....wwwwwwww....",
    "...wwAAwwwwww...",
    "...wAaAWWWWwww..",
    "..wwwAWffffWww..",
    "..wwwWfkfkffWw..",
    "..wwwWffffffWw..",
    "..wwwWffpmfWww..",
    "..wwWWWffffWWww.",
    ".wwwWWWWWWWWWww.",
    ".wwwWWWWWWWWWWw.",
    ".WwWWWWWWWWWWWW.",
    "WW.WWWW.WWWW.WW.",
    "W....WW...WW..W.",
], {"w": "#d6e4f4", "W": "#a8bcd8", "f": "#f2f4ff"})

CANDLE = lambda: spec(mirror([
    ".......A",
    "......AA",
    "......Ay",
    ".......k",
    "....wwww",
    "...wwwww",
    "...wkkwW",
    "...whAwW",
    "...wwwwW",
    "...wwmmW",
    "...wwwwW",
    "..aaaaaa",
    ".aAAAAAA",
    "..aaaaaa",
], center=True), {"w": "#f4ecd4", "W": "#d4c69e", "y": "#fff6c0"})

LANTERN = lambda: spec(mirror([
    "......kk",
    ".....k..",
    "...kkkkk",
    "..kAAAAA",
    "..kAyyyy",
    "..kAykky",
    "..kAyAky",
    "..kAyyyy",
    "..kAymmy",
    "..kAyyyy",
    "..kAAAAA",
    "...kkkkk",
    "....W.W.",
    "...W...W",
]), {"y": "#ffe89a", "W": "#9aa6c8"})

RAVEN = lambda: spec([
    "......kkkk......",
    ".....kkkkkk.....",
    ".....kAkkkkyy...",
    ".....kkkkkkyyy..",
    "......kkkkk.....",
    "....kkkkkkkk....",
    "...kKkkkkkkKk...",
    "..kKKkkkkkkKKk..",
    ".kKKkkkkkkkkKKk.",
    "kKK.kkkkkkkk.KKk",
    "....kkAAAAkk....",
    ".....kkkkkk.....",
    "......y..y......",
    ".....yy..yy.....",
], {"k": "#2a2238", "K": "#4a4062", "y": "#ffb21e"}, outline="#0e0a14")

SKIN = {"s": "#f2c8a4", "S": "#d89e7a"}


def guest(hair, coat, pants, skin=SKIN, hat=None, extra=None, pal=None):
    rows = (hat or [".....HHHHH......", "....HHHHHHH....."]) + [
        "....ssssss......",
        "....sksskS......",
        "....ssssss......",
        ".....smmS.......",
        "...TTTTTTTT.....",
        "..TTTTTTTTTT....",
        "..sTTTTTTTTs....",
        "....TTTTTT......",
        "....PP..PP......",
        "....PP..PP......",
        "...kkk..kkk.....",
    ]
    p = dict(skin)
    p.update({"H": hair, "T": coat, "P": pants})
    p.update(pal or {})
    return spec(rows, p, extra)


WALKERS = [
    lambda: guest("#6a3a22", "#7a5a9a", "#3a3450"),
    lambda: guest("#d8b468", "#4a7a5a", "#2a2a34", hat=["....kkkkkk......", "...kkkkkkkk....."], pal={"k": "#2a2030"}),
    lambda: guest("#2a1a14", "#b86a3a", "#4a3a2a", skin={"s": "#c48a5e", "S": "#a06a42"}),
]

ITEMS = [SHEET, SKELETON, MUMMY, PUMPKIN, FRANK, LADY]
TASKS = [CANDLE, LANTERN, RAVEN]


VAMPIRE = spec([
    "...kkkk...",
    "..kkkkkk..",
    ".kkkkkkkk.",
    ".kkkppkkk.",
    ".kpppppkk.",
    ".prkppkrp.",
    ".pppppppp.",
    "..pwmmwp..",
    "...pppp...",
    "RRkkwwkkRR",
    "RkkkwrwkkR",
    "kkkkwwwkkk",
    "kkRkwwwkRk",
    "kkRkkgkkRk",
    "kkRkkkkkRk",
    "kRRkkkkkRR",
    "kRR.kk.RRk",
    "...kk.kk..",
    "..kkk.kkk.",
], {"k": "#1e1a2a", "p": "#e4e2f0", "r": "#e02030", "R": "#a01428", "w": "#f4f2fa", "g": "#d4aa3a", "m": "#5a1020"},
    extra=[(4, 3, "p"), (5, 3, "p"), (2, 5, "p"), (7, 5, "p")])

WITCH = spec([
    "......kk..",
    ".....kkk..",
    "....kkkk..",
    "...kkAkk..",
    "kkkkkkkkkk",
    ".hhgggggh.",
    ".hgkggkgh.",
    ".hggggggh.",
    ".hgggnggh.",
    "..hgmmgh..",
    "..vvvvvv..",
    ".vvvvvvvv.",
    "vvvvvvvvvv",
    "gv.vvvv.vg",
    "..vvVvvv..",
    "..vvvvVv..",
    ".vvVvvvvv.",
    "vvvvvVvvvv",
    ".kk....kk.",
], {"k": "#2a2036", "A": "#c88aff", "h": "#c84a2a", "g": "#9ad07a", "n": "#6a9a4a", "v": "#6a3a9a", "V": "#4a2670", "m": "#4a1a2a"})

BELLHOP = spec([
    "...RRRR...",
    "..RRgRRR..",
    "..kkkkkk..",
    ".kssssssk.",
    ".sksssks..",
    ".ssssssss.",
    ".ssssSsss.",
    "..ssmmss..",
    "...ssss...",
    "..RRRRRR..",
    ".RRgRRgRR.",
    "RRRRRRRRRR",
    "RR.RgRR.RR",
    "ss.RRRR.ss",
    "..RgRRgR..",
    "..kkkkkk..",
    "..kk..kk..",
    "..kk..kk..",
    ".kkk..kkk.",
], {"R": "#c42a3a", "g": "#f0c040", "k": "#2a2032", "s": "#f2c8a4", "S": "#d89e7a", "m": "#a84a3a"},
    extra=[(1, 4, "s"), (8, 4, "s")])

UNDERTAKER = spec([
    "..kkkkkk..",
    "..kkkkkk..",
    "..kkkkkk..",
    "..aaaaaa..",
    "kkkkkkkkkk",
    ".bbbbbbbb.",
    ".bkkbbkkb.",
    ".bbbbbbbb.",
    ".bbbBBbbb.",
    "..bbmmbb..",
    "..kkwwkk..",
    ".kkkwwkkk.",
    "kkkkwwkkkk",
    "kk.kwwkk.k",
    "bb.kkkkk.b",
    "...kkkkk..",
    "...kk.kk..",
    "...kk.kk..",
    "..kkk.kkk.",
], {"k": "#1e1a26", "a": "#6a4a8a", "b": "#b8bcc8", "B": "#8a8e9c", "w": "#e8e8f0", "m": "#4a3a4a"})
