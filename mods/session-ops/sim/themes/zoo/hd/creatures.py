OUTLINE = "#1c1420"

COMMON = {
    "e": "#1c1420",
    "h": "#ffffff",
    "w": "#f6f0e6",
    "W": "#cbbfb6",
    "p": "#ee8fa0",
    "c": "#ffd23a",
}


def mirror(half, center=False):
    rows = []
    for r in half:
        rows.append(r + (r[-2::-1] if center else r[::-1]))
    return rows


def spec(rows, pal, extra=None, outline=OUTLINE):
    width = max(len(r) for r in rows)
    grid = [list(r.ljust(width, ".")) for r in rows]
    for (x, y, ch) in extra or []:
        while y >= len(grid):
            grid.append(["."] * width)
        if x >= width:
            for g in grid:
                g.extend(["."] * (x - width + 1))
            width = x + 1
        grid[y][x] = ch
    p = dict(COMMON)
    p.update(pal)
    return {"grid": grid, "pal": p, "outline": outline}


LION = spec(mirror([
    "...mmmm",
    ".mmMmmm",
    "mmMyyyy",
    "mMyyyyy",
    "mmyehyy",
    "mMyyyyw",
    "mmyyywn",
    ".mMywww",
    "..mmmyy",
    "...CCCC",
    "...yyYy",
    "..yyyyy",
    "..yy.yy",
]), {"m": "#c4622a", "M": "#8a3c16", "y": "#e8a640", "Y": "#ffcf70", "n": "#6a2a1c", "w": "#fde6b0"},
    extra=[(14, 8, "M"), (14, 9, "M"), (13, 10, "y"), (14, 10, "y"), (13, 11, "y")])

TIGER = spec(mirror([
    ".OO....",
    "OpOOOOO",
    "OOOkOkO",
    "kOOOOOO",
    "OkOehOO",
    "kOOwwOw",
    ".Owwwwn",
    "..wwwww",
    "...OOOO",
    "...CCCC",
    "..OkOOk",
    "..OOkOO",
    "..ww.ww",
]), {"O": "#ee7a2a", "k": "#2a1a1a", "n": "#e0607a"},
    extra=[(14, 9, "O"), (15, 8, "k"), (15, 7, "O"), (14, 10, "O")])

MONKEY = spec(mirror([
    "...bbbb",
    ".bbbbbb",
    "ffbfffb",
    "fFbfefh",
    "ffbffff",
    ".bbffff",
    "..bbfnn",
    "...bbbb",
    "...CCCC",
    "..bbbff",
    "..bbbff",
    "...bb.b",
]), {"b": "#8a5432", "f": "#f2c494", "F": "#d8986a", "n": "#7a3e2a"},
    extra=[(14, 9, "b"), (15, 8, "b"), (15, 7, "b"), (14, 6, "b")])

PENGUIN = spec(mirror([
    "..kkk",
    ".kkkk",
    "kkehk",
    "kkkyy",
    "kkkkw",
    "Kkwww",
    "Kkwww",
    "KCCCC",
    "Kkwww",
    "Kkwww",
    ".kkww",
    ".yy..",
], center=False), {"k": "#26283a", "K": "#3a3e58", "y": "#ffa020"})

PANDA = spec(mirror([
    ".kk....",
    "kkkwwww",
    ".wwwwww",
    "wwkkwww",
    "wkehwww",
    "wkkwwwn",
    ".wwwwwn",
    "..wwwww",
    "..kCCCC",
    "kkkwwww",
    "kkkwwww",
    ".kk..kk",
]), {"k": "#22222c", "n": "#22222c"})

KOALA = spec(mirror([
    "ggg....",
    "gPPggg.",
    "gPPgggg",
    "ggggggg",
    ".ggehgk",
    ".gggggk",
    "..ggggk",
    "...gggg",
    "...CCCC",
    "..ggLLL",
    "..ggLLL",
    "..gg.gg",
]), {"g": "#9aa0ae", "P": "#e8e2ec", "k": "#2a2430", "L": "#cfd2dc"})

WOLF = spec([
    ".g...g........",
    ".gg.gg........",
    ".gggggg.......",
    "gghgehgg......",
    "ggggggLLL.....",
    ".gggggLLn.....",
    "..ggggLL......",
    "..CCCCgggggg..",
    "..gLLggggggggg",
    "..gLLgggggggGG",
    "..gg.gg.gg.gg.",
    "..gg.gg.gg.gg.",
], {"g": "#7d8494", "G": "#5a6070", "L": "#d6d8e0", "n": "#1c1420", "h": "#1c1420", "e": "#ffd24a"})

CROC = spec([
    "...gg.gg..........",
    "..geegeeg.........",
    ".ggggggggggg.g.g..",
    "nggggggggggggggggg",
    "wwwwwwwgGggggggggG",
    "yyyyyyyyCCyyyyGggg",
    "..g.g....gg..gg...",
], {"g": "#4f9a46", "G": "#3a7434", "y": "#c8d68a", "n": "#2a4a26", "w": "#ffffff", "e": "#ffe24a"})

ELEPHANT = spec([
    "..gggg............",
    ".gggggEEEE........",
    "ghegggEPPEggggg...",
    "gggggEPPPEgggggg..",
    "gggggEPPPEggggggg.",
    "gwggCEEEEEggggggg.",
    "g.wgCCgggggggggggG",
    "g..ggggggggggggggG",
    "gg..ggggggggggggg.",
    ".g..ggg..ggg.ggg..",
    "....ggg..ggg.ggg..",
    "....WWW..WWW.WWW..",
], {"g": "#9a9cb4", "G": "#7e809a", "E": "#7e809a", "P": "#e8a0b4", "w": "#ffffff", "W": "#c8c8d8"})

OWL = spec(mirror([
    "b.....",
    "bb....",
    "bbbbbb",
    "bwwwbb",
    "wyekwb",
    "wyyywb",
    "bwwwbn",
    "bBBBBB",
    "BCCCCC",
    "BBLLLL",
    "BBLsLs",
    ".BLLLL",
    "..y..y",
]), {"b": "#9a6a3e", "B": "#6e4a2a", "w": "#efe2c6", "y": "#ffb21a", "k": "#ffffff", "n": "#ffb21a", "L": "#d8b688", "s": "#9a6a3e", "e": "#1c1420"})

GOAT = spec([
    "..W.W.........",
    "..WWW.........",
    ".wwwwww.......",
    "wwehwwwW......",
    "wwwwww........",
    ".pwwww........",
    "..wwCCwwwwwww.",
    "...wwwwwwwwwww",
    "..ywwwwwwwwwwW",
    "..y.wwwwwwwwww",
    "....ww.ww.ww.w",
    "....kk.kk.kk.k",
], {"w": "#efe9de", "W": "#b8a68a", "y": "#d8cdb8", "k": "#4a3a30"})

FLAMINGO = spec([
    "...pppp.....",
    "..ppphp.....",
    "..pppppkk...",
    "..pp...kw...",
    "...pp.......",
    "....pp......",
    "....pp......",
    "...CCC......",
    "..ppPPPPpp..",
    ".pppPPPPPPpp",
    "..ppppppppp.",
    "....pppppp..",
    "......l.....",
    ".....ll.....",
], {"p": "#f48aa8", "P": "#d9607e", "k": "#1c1420", "w": "#f6f0e6", "l": "#e0607a", "h": "#1c1420"})

FOX = spec(mirror([
    "o......",
    "oo...oo",
    "ookooko",
    "ooooooo",
    "oeoowoo",
]), {"o": "#e8742a", "k": "#3a1e14"})

ZEBRA = spec([
    "..k.............",
    ".wwk............",
    "wewwk...........",
    "wwwkwk..........",
    "nnwwkwk.........",
    "nn.wwkwCCkwwkwwk",
    "...wwkwwkwwkwwkwk",
    "...wwkwwkwwkwwkwk",
    "....wkwwkwwkwwk.k",
    "....w.k....k.w..",
    "....w.k....k.w..",
    "....k.k....k.k..",
], {"w": "#f4f0ea", "k": "#22222c", "n": "#4a4a56"})

BEAR = spec(mirror([
    ".bb....",
    "bBbbbbb",
    ".bbbbbb",
    "bbebbbb",
    "bbbbbLL",
    ".bbbLLn",
    "..bbbLL",
    "..bCCCC",
    "bbbbbbb",
    "bbbbbLL",
    "bbbbLLL",
    ".bbb.bb",
]), {"b": "#7a4c2e", "B": "#4e2e1c", "L": "#c49a6c", "n": "#1c1420"})

ANIMALS = {
    "lion": LION, "tiger": TIGER, "monkey": MONKEY, "penguin": PENGUIN, "panda": PANDA,
    "koala": KOALA, "wolf": WOLF, "croc": CROC, "elephant": ELEPHANT, "owl": OWL,
    "goat": GOAT, "flamingo": FLAMINGO, "zebra": ZEBRA, "bear": BEAR,
}

SKIN = {"s": "#f2c29a", "S": "#d89a72"}
SKIN2 = {"s": "#c8865a", "S": "#a0663e"}


def person(hat, shirt, pants, skin=SKIN, extra=None, hatrows=None, pal=None, face=None):
    rows = hatrows or ["..HHHHHH..", "HHHHHHHHHH"]
    rows = rows + (face or [
        ".assssssa.",
        ".sesssses.",
        ".ssssssss.",
        ".sqssssqs.",
        "..ssmmss..",
        "...ssss...",
    ]) + [
        "..TTTTTT..",
        ".TTTTTTTT.",
        "TTTTTTTTTT",
        "TT.TTTT.TT",
        "TT.TTTT.TT",
        "ss.TBBT.ss",
        "..PPPPPP..",
        "..PPPPPP..",
        "..PP..PP..",
        "..PP..PP..",
        ".kkk..kkk.",
    ]
    p = dict(skin)
    p.update({"H": hat, "T": shirt, "P": pants, "B": "#5a3a22", "k": "#2c2026", "q": "#f09a8a", "m": "#a84a3a", "a": "#6a4026"})
    p.update(pal or {})
    return spec(rows, p, extra)


KEEPER = person("#d8b47a", "#b3a064", "#6e5638", hatrows=["..rrrrrr..", "HHHHHHHHHH"], pal={"r": "#a07a44"})
VET1 = person("#2a9a8e", "#36b2a2", "#2a8c80", hatrows=["..CCCCCC..", ".CCCCCCCC."], pal={"C": "#228a7e", "a": "#8a5a2a"},
              extra=[(3, 8, "w"), (6, 8, "w"), (2, 9, "W"), (7, 9, "W"), (3, 10, "W"), (6, 10, "W"), (4, 11, "W"), (5, 11, "W")])
VET2 = person("#2a9a8e", "#36b2a2", "#2a8c80", skin=SKIN2, hatrows=["..aaaaaa..", "aaaaaaaaaa"], pal={"a": "#3a2418", "q": "#c06a5a"},
              extra=[(0, 2, "a"), (9, 2, "a"), (0, 3, "a"), (9, 3, "a"), (0, 4, "a"), (9, 4, "a"), (3, 8, "w"), (6, 8, "w"), (2, 9, "W"), (7, 9, "W")])
RANGER = spec([
    "..GGGGGG..",
    "GGGGGGGGGG",
    ".assssssa.",
    "sXKXXXXKXs",
    "sXXXXXXXXs",
    "T.ssmmss.T",
    "T..ssss..T",
    "TTTTTTTTTT",
    ".TTTTTTTT.",
    "..TTTTTT..",
    "..TTTTTT..",
    "..TBBBBT..",
    "..PPPPPP..",
    "..PPPPPP..",
    "..PP..PP..",
    "..PP..PP..",
    ".kkk..kkk.",
], {"G": "#4e6a2e", "a": "#6a4026", "s": "#f2c29a", "X": "#2a2a34", "K": "#9ad8ff", "T": "#5f7d36", "m": "#a84a3a", "B": "#5a3a22", "P": "#4a4030", "k": "#2c2026"},
    extra=[(4, 1, "G")])
DRIVER = person("#c83c3c", "#3c5ca8", "#2e4680", hatrows=["..RRRRRR..", "..RRRRRRRR"], pal={"R": "#c83c3c", "a": "#4a3020"})

FOX_HEAD = spec(mirror([
    ".o.....",
    "oko....",
    "okoo...",
    "ooooooo",
    "oooehoo",
    "wwooooo",
    ".wwwwwn",
    "..wwwww",
    "...CCCC",
    "..ooooo",
    "..ooooo",
]), {"o": "#ee7a2a", "k": "#3a1e14", "n": "#1c1420"})

FOX = spec(mirror([
    ".o.....",
    "oko....",
    "okoo...",
    "ooooooo",
    "oooehoo",
    "wwooooo",
    ".wwwwwn",
    "..wwwww",
    "...CCCC",
    "..owwww",
    "..owwww",
    "..kk.kk",
]), {"o": "#ee7a2a", "k": "#3a1e14", "n": "#1c1420"},
    extra=[(14, 10, "o"), (15, 9, "o"), (15, 8, "o"), (16, 7, "w"), (15, 7, "o"), (16, 8, "o")])


def visitor(hair, shirt, pants, skin="#f2c29a", extra=None, pal=None):
    p = {"a": hair, "s": skin, "T": shirt, "P": pants, "k": "#2c2026", "q": "#f09a8a"}
    p.update(pal or {})
    return spec([
        "..aaaa..",
        ".aaaaaa.",
        ".assssa.",
        ".seshes.",
        ".sqssqs.",
        "..TTTT..",
        ".TTTTTT.",
        "sTTTTTTs",
        ".TTTTTT.",
        "..PPPP..",
        "..P..P..",
        "..k..k..",
    ], p, extra)


VISITORS = [
    visitor("#5a3420", "#e05a5a", "#3a4a7a", extra=[(9, 6, "c"), (10, 6, "c"), (9, 7, "c"), (10, 7, "k")], pal={"c": "#2a2a34"}),
    visitor("#f0c040", "#5ab0e0", "#e8e0d0", extra=[(9, 0, "b"), (10, 0, "b"), (9, 1, "b"), (10, 1, "b"), (9, 2, "l"), (9, 3, "l"), (9, 4, "l"), (9, 5, "l"), (8, 6, "l")], pal={"b": "#ff5a8a", "l": "#ffffff"}),
    visitor("#2a1a14", "#6ac06a", "#6a5236", skin="#c8865a", extra=[(0, 1, "H"), (7, 1, "H"), (8, 1, "H")], pal={"H": "#e8d8a0", "a": "#e8d8a0"}),
]

PROPS = {
    "net": ([
        ".....oooo...",
        "....o.w.wo..",
        "...o.w.w.wo.",
        "...ow.w.w.o.",
        "...o.w.w.wo.",
        "....ow.w.o..",
        "....ooooo...",
        "...hh.......",
        "..hh........",
        ".hh.........",
        "hh..........",
        "h...........",
    ], {"o": "#6a4226", "w": "#e8e0d0", "h": "#a8703e"}),
    "bucket": ([
        ".kkkkkk.",
        "k......k",
        "kbbbbbbk",
        "kmwwwwmk",
        ".kmmmmk.",
        ".kmmmmk.",
        ".kmMMmk.",
        "..kkkk..",
    ], {"k": "#1c1420", "b": "#5a8ac8", "w": "#9ac8f0", "m": "#9aa4b4", "M": "#c8d0dc"}),
    "binoculars": ([
        ".kk..kk...",
        "kmmkkmmk..",
        "kmmkkmmk..",
        "kmmkkmmk..",
        "kbbkkbbk..",
        ".kk..kk...",
    ], {"k": "#1c1420", "m": "#3a3a48", "b": "#8ad0ff"}),
    "bell": ([
        "....kk......",
        "...khhk.....",
        "...kyyk..y..",
        "..kyYyyk...y",
        "..kyYyyk..y.",
        ".kyYyyyyk...",
        ".kkkkkkkk.y.",
        "....kk.....y",
    ], {"k": "#1c1420", "y": "#f0c040", "Y": "#fff0a0", "h": "#8a5a32"}),
    "drink": ([
        "..g...",
        ".ogo..",
        ".ooo..",
        "oOoo.o",
        "kooook",
        "krrrrk",
        ".krrk.",
        "..kk..",
    ], {"k": "#1c1420", "o": "#f08a2a", "O": "#ffc070", "g": "#5ab04a", "r": "#c83c3c"}),
}
