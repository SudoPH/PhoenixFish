"""Generate the optional pixel-art minigame UI glyphs for the resource pack.

The fishing minigame action bar currently uses vanilla/Unicode characters
(🎣 ▰ ▱ 🐠 🐟 🧵 ▮ · │). This module renders pixel-art replacements and appends
them to the vanilla default font through `assets/minecraft/font/default.json`
so the pack stays 100% optional: without the resource pack the plugin's
action bar works exactly as before, with the pack those exact characters are
drawn as crisp pixel icons (bars still get tinted green/orange/red by the
plugin's ActionBar colors).

Glyph sheet layout (3×3 cells, row-major, matching the font JSON):
    row 1: 🎣 rod           ▰ progress/tension filled   ▱ progress/tension empty
    row 2: 🐠 hooked fish   🐟 fish                     🧵 line spool
    row 3: ▮ rod marker    · empty area dot           │ divider
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

from common import MINECRAFT_DIR, PHOENIXFISH_DIR, PREVIEW_DIR

# Font bitmap providers resolve `file` under assets/<namespace>/textures/,
# so `phoenixfish:font/minigame.png` must live in textures/font/.
TEXTURE_FONT_DIR = PHOENIXFISH_DIR / "textures" / "font"
SHEET_PATH = TEXTURE_FONT_DIR / "minigame.png"
FONT_JSON_PATH = PHOENIXFISH_DIR / "font" / "minigame.json"
DEFAULT_FONT_PATH = MINECRAFT_DIR / "font" / "default.json"

CELL = 16
COLS, ROWS = 5, 5

# Grid order (row-major) matches the bitmap sheet: 5x5 cells.
GLYPHS = [
    "\U0001F3A3",  # 🎣 rod icon (multicolor)
    "\u25B0",      # ▰ bar full (white, tinted by action bar color)
    "\u25B1",      # ▱ bar empty (white/dim, tinted)
    "\U0001F420",  # 🐠 hooked fish (multicolor, warm gold)
    "\U0001F41F",  # 🐟 fish (multicolor, cool blue)
    "\U0001F9F5",  # 🧵 line spool (multicolor)
    "\u25AE",      # ▮ rod position marker (white, tinted)
    "\u00B7",      # · empty area dot (white, tinted)
    "\u2502",      # │ divider (white, tinted dark gray)
    "\u00BB",      # » chevron right (GUI separator / next)
    "\u00AB",      # « chevron left (GUI separator / previous)
    "\u2714",      # ✔ heavy check (done / unlocked)
    "\u2716",      # ✖ heavy cross (locked / cancelled)
    "\u2713",      # ✓ thin check (progress)
    "\u2726",      # ✦ four-point sparkle (accent)
    "\u2605",      # ★ star (points / rarity)
    "\u2022",      # • bullet (list item)
    "\u2192",      # → arrow right (navigation)
    "\u2265",      # ≥ at least (thresholds)
    "\u25BA",      # ► pointer (selection)
    "\u00D7",      # × times (multipliers)
    "\u25C6",      # ◆ filled diamond (rarity)
    "\u25C7",      # ◇ hollow diamond (rarity)
    "\u2727",      # ✧ hollow sparkle (accent)
    "\u26A1",      # ⚡ lightning (stamina / speed)
]


def rgba(hex_color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


# ─── palettes ────────────────────────────────────────────────────────────────
T = (0, 0, 0, 0)

# Tintable glyphs: RGB is white so Minecraft's ActionBar color tints them;
# alpha controls the pearl/glass shading.
W255 = (255, 255, 255, 255)
W220 = (255, 255, 255, 220)
W190 = (255, 255, 255, 190)
W150 = (255, 255, 255, 150)
W110 = (255, 255, 255, 110)
W70 = (255, 255, 255, 70)
W45 = (255, 255, 255, 45)
W22 = (255, 255, 255, 22)

# Shared wood / metal
K = rgba("#2a1a10")        # deep outline
D = rgba("#5a361c")        # dark wood
M = rgba("#9a622f")        # mid wood
L = rgba("#d39a50")        # light wood
H = rgba("#ffe2a2")        # wood highlight
G = rgba("#e0a52e")        # brass/gold
g = rgba("#fff0a8")        # gold shine
R = rgba("#ee5244")        # red
r = rgba("#a82c26")        # dark red
W = rgba("#ffffff")        # crisp white
w = rgba("#e8eef6")        # off white
Sr = rgba("#d6e2ec")       # silver line
sr = rgba("#94a6b6")       # silver shadow

# Cool blue fish
FO = rgba("#16324e")       # blue outline
FC = rgba("#2a70b4")       # deep blue
FB = rgba("#4a9ede")       # body blue
Fb = rgba("#82ccf4")       # light blue
Fp = rgba("#d6f2ff")       # pale belly
FT = rgba("#32b8b2")       # teal fin
Ft = rgba("#7ee2da")       # light teal fin
FE = rgba("#141c28")       # eye black

# Warm hooked fish
HO = rgba("#4a2210")       # warm outline
HC = rgba("#c85a1e")       # deep orange
HB = rgba("#f49a2c")       # golden body
Hb = rgba("#ffd05e")       # light gold
Hp = rgba("#fff0bc")       # cream belly
HT = rgba("#e84a34")       # red-orange fin
Ht = rgba("#ff8a52")       # light orange fin
HE = rgba("#2a160a")       # eye black

# Spool thread
Th = rgba("#fbf6e6")       # thread highlight
Tm = rgba("#ddd4ba")       # thread mid
Ts = rgba("#ada386")       # thread shadow
Td = rgba("#7c725b")       # thread dark edge


# ─── drawing helpers ─────────────────────────────────────────────────────────
def _img() -> tuple[Image.Image, object]:
    im = Image.new("RGBA", (CELL, CELL), T)
    return im, im.load()


def _put(px, x: int, y: int, color) -> None:
    if 0 <= x < CELL and 0 <= y < CELL and color[3] > 0:
        px[x, y] = color


def _paint_mask(im: Image.Image, mask: set[tuple[int, int]], color_at) -> None:
    """Fill a set of pixels by a callback, then add a 1px outline around it."""
    px = im.load()
    for x, y in mask:
        if 0 <= x < CELL and 0 <= y < CELL:
            px[x, y] = color_at(x, y)
    for x in range(CELL):
        for y in range(CELL):
            if (x, y) in mask:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (x + dx, y + dy) in mask:
                    px[x, y] = color_at(x, y, outline=True)
                    break


def _sparkle(px, cx: int, cy: int, core, arm) -> None:
    """Small 4-point pixel sparkle (center + 4 arms)."""
    _put(px, cx, cy, core)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        _put(px, cx + dx, cy + dy, arm)


def _add_halo(px, color, diagonal: bool = False) -> None:
    """Soft glow halo around already-drawn pixels (transparent pixels within
    one pixel of the silhouette). Keeps the 1px cell border clean."""
    sources = {(x, y) for y in range(CELL) for x in range(CELL) if px[x, y][3] > 0}
    if not sources:
        return
    offsets = ((1, 0), (-1, 0), (0, 1), (0, -1))
    if diagonal:
        offsets += ((1, 1), (-1, -1), (1, -1), (-1, 1))
    halo = set()
    for sx, sy in sources:
        for dx, dy in offsets:
            x, y = sx + dx, sy + dy
            if 0 < x < CELL - 1 and 0 < y < CELL - 1 and (x, y) not in sources and (x, y) not in halo:
                halo.add((x, y))
    for x, y in halo:
        px[x, y] = color


# ─── glyphs ───────────────────────────────────────────────────────────────────
def cell_rod() -> Image.Image:
    im, px = _img()

    # Fishing line (silver curve from the rod tip down to the bobber)
    for x, y, c in (
        (13, 3, Sr), (13, 4, sr), (14, 4, Sr), (14, 5, Sr), (14, 6, sr),
        (14, 7, Sr), (14, 8, Sr), (14, 9, sr),
    ):
        _put(px, x, y, c)

    # Bobber (red / white / red) + hook under it
    for x, y, c in (
        (13, 10, R), (14, 10, r),
        (13, 11, W), (14, 11, w),
        (13, 12, r), (14, 12, R),
        (14, 13, Sr), (13, 13, sr), (13, 14, sr), (14, 14, sr),
    ):
        _put(px, x, y, c)

    # Water droplets / ripple glints around the bobber (effect layer)
    for x, y, c in (
        (12, 11, (150, 230, 255, 190)), (11, 12, (130, 215, 255, 140)),
        (12, 13, (170, 240, 255, 160)), (11, 14, (120, 205, 250, 90)),
    ):
        _put(px, x, y, c)

    # Rod shaft: diagonal 3px band (outline, dark, mid, light, highlight)
    for i in range(10):
        x = 2 + i
        y = 13 - i
        top = H if i in (1, 4, 7) else L
        _put(px, x - 1, y + 1, K)
        _put(px, x, y, top)
        _put(px, x + 1, y, M)
        _put(px, x, y + 1, D)
    # Rod tip
    _put(px, 12, 3, H)
    _put(px, 13, 2, H)
    _put(px, 12, 4, L)
    _put(px, 11, 4, H)
    # Sparkle at the tip
    _sparkle(px, 12, 2, W, H)

    # Handle wrap (leather grip with brass bands)
    for x, y, c in (
        (1, 14, K), (2, 14, D), (3, 14, D),
        (1, 13, K), (2, 13, D), (3, 13, M),
        (2, 12, K), (3, 12, D), (4, 12, D),
        (3, 11, K), (4, 11, D),
        (1, 12, K), (2, 11, K),
    ):
        _put(px, x, y, c)
    for x, y, c in ((2, 13, G), (3, 13, g), (3, 12, G), (4, 12, G)):
        _put(px, x, y, c)

    # Reel (brass circle with shine, hanging below the shaft)
    for x, y, c in (
        (5, 10, K), (6, 10, K),
        (5, 11, G), (6, 11, g), (7, 11, G),
        (5, 12, G), (6, 12, g), (7, 12, D),
    ):
        _put(px, x, y, c)
    _put(px, 6, 11, W)
    return im


def cell_bar_full() -> Image.Image:
    im, px = _img()
    # Capsule silhouette, rows 4..11
    spans = {4: (3, 12), 5: (2, 13), 6: (1, 14), 7: (1, 14),
             8: (1, 14), 9: (1, 14), 10: (2, 13), 11: (3, 12)}
    for y, (x0, x1) in spans.items():
        for x in range(x0, x1 + 1):
            if y <= 9:
                color = W255
            elif y == 10:
                color = W220
            else:
                color = W190
            px[x, y] = color
    # Top glossy inner highlight line (soft)
    for x in range(4, 12):
        px[x, 5] = W255
    # Subtle glass cutout along the bottom third
    for x in range(3, 13):
        px[x, 10] = W190
    return im


def cell_bar_empty() -> Image.Image:
    im, px = _img()
    spans = {4: (3, 12), 5: (2, 13), 6: (1, 14), 7: (1, 14),
             8: (1, 14), 9: (1, 14), 10: (2, 13), 11: (3, 12)}
    for y, (x0, x1) in spans.items():
        for x in range(x0, x1 + 1):
            px[x, y] = W190  # glass outline
    # Hollow interior: faint glass tint
    for y, (x0, x1) in spans.items():
        if y in (4, 11):
            continue
        for x in range(x0 + 1, x1):
            if 0 <= x < CELL:
                px[x, y] = W45 if y in (5, 10) else W22
    # Tiny center notch to suggest a track
    for x in range(6, 10):
        px[x, 7] = W70
        px[x, 8] = W70
    return im


def cell_fish(hooked: bool = False) -> Image.Image:
    im, px = _img()
    if hooked:
        out, deep, mid, light, belly, fin, fin_l, eye = HO, HC, HB, Hb, Hp, HT, Ht, HE
    else:
        out, deep, mid, light, belly, fin, fin_l, eye = FO, FC, FB, Fb, Fp, FT, Ft, FE

    mask: set[tuple[int, int]] = set()
    body = {
        5: (5, 9), 6: (4, 10), 7: (3, 11), 8: (2, 11),
        9: (2, 11), 10: (3, 11), 11: (4, 10), 12: (5, 9),
    }
    # Dorsal fin
    for x, y in ((6, 4), (7, 4), (8, 4), (6, 3), (7, 3), (8, 3), (5, 4), (9, 4)):
        mask.add((x, y))
    # Forked tail (attached at x11..12)
    tail_mask: set[tuple[int, int]] = set()
    tail = {
        4: (13, 14), 5: (12, 14), 6: (12, 13), 7: (12, 13), 8: (12, 13),
        9: (12, 13), 10: (12, 13), 11: (12, 14), 12: (13, 14),
    }
    for y, (x0, x1) in tail.items():
        for x in range(x0, x1 + 1):
            tail_mask.add((x, y))
    for y, (x0, x1) in body.items():
        for x in range(x0, x1 + 1):
            mask.add((x, y))
    mask |= tail_mask

    def color_at(x: int, y: int, outline: bool = False):
        if outline:
            return out
        if (x, y) in tail_mask:
            if y <= 5 or y >= 11:
                return mid
            return deep if (x + y) % 2 == 0 else light
        if y <= 4:
            return fin if (x + y) % 2 == 0 else fin_l
        if y == 5:
            return deep
        if y == 6:
            return mid
        if y == 7:
            return mid if x >= 8 else light
        if y == 8:
            return light if x >= 6 else mid
        if y == 9:
            return belly if x <= 8 else light
        if y >= 10:
            return belly
        return mid

    _paint_mask(im, mask, color_at)

    # Glow halo around the fish (warm gold for hooked, cool cyan for normal)
    _add_halo(px, (255, 208, 100, 52) if hooked else (130, 222, 255, 40), diagonal=False)

    # Pectoral fin accent
    for x, y, c in ((7, 9, fin), (8, 10, fin), (7, 10, fin_l), (8, 9, fin_l)):
        _put(px, x, y, c)
    # Gill arc
    for x, y in ((6, 7), (6, 8), (6, 9), (7, 10)):
        if px[x, y] != out:
            px[x, y] = deep
    # Eye (2x2 with glint)
    for x, y, c in ((4, 7, W), (5, 7, eye), (4, 8, eye), (5, 8, eye), (3, 8, W)):
        _put(px, x, y, c)

    if hooked:
        # Open mouth
        _put(px, 1, 9, out)
        _put(px, 1, 10, out)
        # Bigger sparkles and splash droplets (excited "caught!" effect)
        _sparkle(px, 12, 2, W, Hb)
        _sparkle(px, 2, 4, W, Hb)
        for x, y, c in (
            (1, 6, W), (1, 7, Hb), (2, 12, W), (1, 11, Hb),
            (13, 13, W), (12, 14, Hb), (9, 2, W),
            (4, 14, (160, 232, 255, 220)), (10, 14, (160, 232, 255, 160)),
        ):
            _put(px, x, y, c)
    else:
        _sparkle(px, 12, 1, W, FT)
        for x, y, c in (
            (1, 5, W), (1, 6, Fp), (2, 7, W),
            (11, 14, Fp), (13, 14, W),
        ):
            _put(px, x, y, c)
    return im


def cell_spool() -> Image.Image:
    im, px = _img()

    # Wooden spool caps (top and bottom)
    for y in (2, 3):
        for x in range(3, 13):
            c = K if x in (3, 12) else (H if y == 2 else L)
            px[x, y] = c
    for y in (12, 13):
        for x in range(3, 13):
            c = K if x in (3, 12) else (L if y == 12 else D)
            px[x, y] = c
    # Cap rim shadows + soft round corners
    for x, y in ((3, 2), (12, 2), (3, 13), (12, 13)):
        px[x, y] = T
    for x in range(4, 12):
        px[x, 4] = D if x not in (4, 11) else K
    # Wood grain highlight
    _put(px, 5, 2, H)
    _put(px, 6, 2, W)
    _put(px, 11, 2, g)

    # Thread body (rows 5..11) with diagonal wound-thread pattern
    for y in range(5, 12):
        for x in range(4, 12):
            if x == 4 or x == 11:
                c = Td
            else:
                diag = (x + y) % 4
                c = (Th, Tm, Tm, Ts)[diag]
            px[x, y] = c
    for y in range(5, 12):
        px[5, y] = Th if y % 2 == 0 else Tm

    # Red accent thread wrap (visual pop through the middle)
    for x in range(4, 12):
        px[x, 8] = r if x in (4, 5, 10, 11) else (R if x in (6, 7, 8, 9) else Ht)
    for x, c in ((6, W), (7, Ht), (8, Ht), (9, R)):
        px[x, 8] = c

    # Loose silver thread tail with a sparkle at the end
    for x, y, c in (
        (11, 13, Tm), (12, 13, Th), (13, 14, W), (14, 14, Tm), (14, 13, Sr),
    ):
        _put(px, x, y, c)
    _sparkle(px, 13, 12, W, Th)
    return im


def cell_marker() -> Image.Image:
    im, px = _img()
    # Tapered glowing rod-position capsule (tintable white) + neon halo
    spans = {2: (7, 8), 3: (6, 9), 4: (5, 10), 5: (5, 10), 6: (5, 10),
             7: (5, 10), 8: (5, 10), 9: (5, 10), 10: (5, 10), 11: (5, 10),
             12: (6, 9), 13: (7, 8)}
    shape: set[tuple[int, int]] = set()
    for y, (x0, x1) in spans.items():
        for x in range(x0, x1 + 1):
            shape.add((x, y))
    # Outer soft glow (tinted by the plugin's marker color)
    for y in range(0, CELL):
        for x in range(0, CELL):
            if (0 in (x, y) or x == CELL - 1 or y == CELL - 1) and (x, y) not in shape:
                continue
            if (x, y) in shape:
                continue
            d = min(max(abs(x - sx), abs(y - sy)) for sx, sy in shape)
            if d == 1:
                px[x, y] = W110
            elif d == 2:
                px[x, y] = W45
    for y, (x0, x1) in spans.items():
        for x in range(x0, x1 + 1):
            if x == x1 and y not in (2, 13):
                px[x, y] = W190
            elif y == 13:
                px[x, y] = W190
            else:
                px[x, y] = W255
    # Glossy inner highlight (upper-left) + glass notch
    for x, y in ((6, 5), (6, 6), (6, 7), (7, 4), (7, 5)):
        px[x, y] = W255
    for x, y in ((8, 4), (8, 5), (8, 6), (8, 7)):
        px[x, y] = W220
    return im


def cell_dot() -> Image.Image:
    im, px = _img()
    # Tiny rounded diamond ripple dot (tintable white, plugin paints it dim)
    for x, y in ((7, 7), (8, 7), (7, 8), (8, 8)):
        px[x, y] = W220
    for x, y in ((7, 6), (8, 6), (6, 7), (6, 8), (9, 7), (9, 8), (7, 9), (8, 9)):
        px[x, y] = W70
    return im


def cell_divider() -> Image.Image:
    im, px = _img()
    # Braided fishing-line divider with a small diamond knot and soft glow
    for y in list(range(2, 6)) + list(range(10, 14)):
        px[7, y] = W255
        px[8, y] = W150
    for x, y, c in (
        (7, 6, W190), (8, 6, W150),
        (6, 7, W190), (7, 7, W255), (8, 7, W255), (9, 7, W150),
        (6, 8, W190), (7, 8, W255), (8, 8, W255), (9, 8, W150),
        (7, 9, W190), (8, 9, W150),
    ):
        px[x, y] = c
    # Soft glow around the diamond knot
    for x, y in ((5, 7), (10, 7), (5, 8), (10, 8), (6, 6), (9, 6), (6, 9), (9, 9),
                 (7, 5), (8, 5), (7, 10), (8, 10)):
        if px[x, y][3] == 0:
            px[x, y] = W70
    return im


# ─── PhoenixFish GUI symbol glyphs (tintable white pixel art) ────────────────
# ASCII maps: '.' transparent, 'W' full white, 'w' 220 alpha, 'v' 165 alpha.
_SYMBOL_MAPS: dict[str, list[str]] = {
    "chevron": [
        "................",
        "................",
        "................",
        "................",
        "...WW....WW.....",
        "...WWw...WWw....",
        "....WWw...WWw...",
        ".....WWw...WWw..",
        "......WWw...WWw.",
        ".....WWw...WWw..",
        "....WWw...WWw...",
        "...WWw...WWw....",
        "...WW....WW.....",
        "................",
        "................",
        "................",
    ],
    "check": [
        "................",
        "................",
        "................",
        "................",
        ".............WW.",
        "............WWw.",
        "...........WWw..",
        "..........WWw...",
        ".........WWw....",
        "..WW....WWw.....",
        "..WWw..WWw......",
        "...WWWWW........",
        "....WWw.........",
        ".....W..........",
        "................",
        "................",
    ],
    "cross": [
        "................",
        "................",
        "................",
        "...WW......WW...",
        "...WWw....WWw...",
        "....WWw..WWw....",
        ".....WWWWWW.....",
        "......WWWW......",
        "......WWWW......",
        ".....WWWWWW.....",
        "....WWw..WWw....",
        "...WWw....WWw...",
        "...WW......WW...",
        "................",
        "................",
        "................",
    ],
    "check_thin": [
        "................",
        "................",
        "................",
        "................",
        "............WW..",
        "...........WWw..",
        "..........WWw...",
        ".........WWw....",
        "........WWw.....",
        "..WW...WWw......",
        "..WWw.WWw.......",
        "...WWWWW........",
        "....WWw.........",
        ".....W..........",
        "................",
        "................",
    ],
    "sparkle": [
        "................",
        ".......WW.......",
        ".......WW.......",
        "......WWWW......",
        "......WWWW......",
        ".....WWWWWW.....",
        ".WWWWWWWWWWWWWW.",
        ".WWWWWWWWWWWWWW.",
        ".....WWWWWW.....",
        "......WWWW......",
        "......WWWW......",
        ".......WW.......",
        ".......WW.......",
        "................",
        "................",
        "................",
    ],
    "star": [
        "................",
        ".......WW.......",
        ".......WW.......",
        "......WWWW......",
        "......WWWW......",
        ".WWWWWWWWWWWWWW.",
        "..WWWWWWWWWWWW..",
        "...WWWWWWWWWW...",
        "....WWWWWWWW....",
        "....WWWWWWWW....",
        "...WWWWWWWWWW...",
        "...WWWW..WWWW...",
        "..WWW......WWW..",
        "..WW........WW..",
        "................",
        "................",
    ],
    "bullet": [
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "......WWWW......",
        ".....WWWWWW.....",
        ".....WWWWWW.....",
        "......WWWW......",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "arrow_right": [
        "................",
        "................",
        "................",
        "................",
        "..........WW....",
        "...........WW...",
        "............WW..",
        ".WWWWWWWWWWWWWW.",
        ".WWWWWWWWWWWWWW.",
        "............WW..",
        "...........WW...",
        "..........WW....",
        "................",
        "................",
        "................",
        "................",
    ],
    "ge": [
        "................",
        "................",
        "..WWWWWWWWWWW...",
        "............WW..",
        "...........WW...",
        "..........WW....",
        ".........WW.....",
        "..........WW....",
        "...........WW...",
        "............WW..",
        "................",
        "..WWWWWWWWWWWW..",
        "..WWWWWWWWWWWW..",
        "................",
        "................",
        "................",
    ],
    "pointer": [
        "................",
        "................",
        "................",
        "....WW..........",
        "....WWWW........",
        "....WWWWWW......",
        "....WWWWWWWW....",
        "....WWWWWWWWWW..",
        "....WWWWWWWWWW..",
        "....WWWWWWWW....",
        "....WWWWWW......",
        "....WWWW........",
        "....WW..........",
        "................",
        "................",
        "................",
    ],
    "times": [
        "................",
        "................",
        "................",
        "....WW....WW....",
        "....WWw...WWw...",
        ".....WWw.WWw....",
        "......WWWWW.....",
        ".......WWW......",
        ".......WWW......",
        "......WWWWW.....",
        ".....WWw.WWw....",
        "....WWw...WWw...",
        "....WW....WW....",
        "................",
        "................",
        "................",
    ],
    "diamond": [
        "................",
        "................",
        ".......WW.......",
        "......WWWW......",
        ".....WWWWWW.....",
        "....WWWWWWWW....",
        "...WWWWWWWWWW...",
        "..WWWWWWWWWWWW..",
        "..WWWWWWWWWWWW..",
        "...WWWWWWWWWW...",
        "....WWWWWWWW....",
        ".....WWWWWW.....",
        "......WWWW......",
        ".......WW.......",
        "................",
        "................",
    ],
    "diamond_hollow": [
        "................",
        "................",
        ".......WW.......",
        "......W..W......",
        ".....W....W.....",
        "....W......W....",
        "...W........W...",
        "..W..........W..",
        "..W..........W..",
        "...W........W...",
        "....W......W....",
        ".....W....W.....",
        "......W..W......",
        ".......WW.......",
        "................",
        "................",
    ],
    "sparkle_hollow": [
        "................",
        ".......WW.......",
        "......W..W......",
        "......W..W......",
        ".....W....W.....",
        "....W......W....",
        ".WWW........WWW.",
        ".W.............W",
        ".WWW........WWW.",
        "....W......W....",
        ".....W....W.....",
        "......W..W......",
        "......W..W......",
        ".......WW.......",
        "................",
        "................",
    ],
    "lightning": [
        "................",
        "........WWWW....",
        ".......WWWW.....",
        "......WWWW......",
        ".....WWWW.......",
        "....WWWWWWWW....",
        ".......WWWW.....",
        "......WWWW......",
        ".....WWWW.......",
        "....WWWW........",
        "...WWW..........",
        "..WW............",
        "................",
        "................",
        "................",
        "................",
    ],
}


def _from_rows(rows: list[str]) -> Image.Image:
    palette = {".": T, "W": W255, "w": W220, "v": W150}
    if len(rows) != CELL or any(len(r) != CELL for r in rows):
        raise ValueError("glyph rows must be 16x16")
    im, px = _img()
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            color = palette.get(ch)
            if color is not None and color[3] > 0:
                px[x, y] = color
    return im


def cell_symbol(name: str) -> Image.Image:
    if name == "chevron_left":
        return _from_rows(_SYMBOL_MAPS["chevron"]).transpose(Image.FLIP_LEFT_RIGHT)
    return _from_rows(_SYMBOL_MAPS[name])


def build_sheet() -> Image.Image:
    cells = [
        cell_rod(), cell_bar_full(), cell_bar_empty(),
        cell_fish(True), cell_fish(False), cell_spool(),
        cell_marker(), cell_dot(), cell_divider(),
        cell_symbol("chevron"), cell_symbol("chevron_left"), cell_symbol("check"),
        cell_symbol("cross"), cell_symbol("check_thin"), cell_symbol("sparkle"),
        cell_symbol("star"), cell_symbol("bullet"), cell_symbol("arrow_right"),
        cell_symbol("ge"), cell_symbol("pointer"), cell_symbol("times"),
        cell_symbol("diamond"), cell_symbol("diamond_hollow"),
        cell_symbol("sparkle_hollow"), cell_symbol("lightning"),
    ]
    sheet = Image.new("RGBA", (COLS * CELL, ROWS * CELL), T)
    for i, cell in enumerate(cells):
        sheet.alpha_composite(cell, ((i % COLS) * CELL, (i // COLS) * CELL))
    return sheet


def generate_ui() -> list[Path]:
    TEXTURE_FONT_DIR.mkdir(parents=True, exist_ok=True)
    FONT_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet = build_sheet()
    sheet.save(SHEET_PATH, "PNG", optimize=True)

    font = {
        "providers": [
            {
                "type": "bitmap",
                "file": "phoenixfish:font/minigame.png",
                "ascent": 7,
                "height": 8,
                "chars": [
                    "".join(GLYPHS[i:i + COLS]) for i in range(0, len(GLYPHS), COLS)
                ],
            }
        ]
    }
    FONT_JSON_PATH.write_text(json.dumps(font, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Remove the obsolete pre-fix location (assets/phoenixfish/font/minigame.png).
    stale = PHOENIXFISH_DIR / "font" / "minigame.png"
    if stale.exists():
        stale.unlink()

    # Append our glyph provider before the vanilla default font providers so the
    # exact action-bar characters resolve to our pixel glyphs when this pack is
    # active, while all other characters keep falling back to vanilla.
    default_font = {
        "providers": [
            font["providers"][0],
            {"type": "reference", "id": "minecraft:include/space"},
            {"type": "reference", "id": "minecraft:include/default", "filter": {"uniform": False}},
            {"type": "reference", "id": "minecraft:include/unifont"},
        ]
    }
    DEFAULT_FONT_PATH.parent.mkdir(parents=True, exist_ok=True)
    DEFAULT_FONT_PATH.write_text(json.dumps(default_font, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return [SHEET_PATH, FONT_JSON_PATH, DEFAULT_FONT_PATH]


def make_ui_preview() -> Path:
    sheet = build_sheet()
    scale = 6
    pad = 12
    cell_px = CELL * scale
    w = COLS * (cell_px + pad) + pad
    h = ROWS * (cell_px + pad) + pad + 12
    bg = Image.new("RGBA", (w, h), (30, 34, 42, 255))
    names = [
        "rod", "bar_full", "bar_empty", "fish_hooked", "fish",
        "spool", "marker", "dot", "divider", "chevron_r", "chevron_l",
        "check", "cross", "check_thin", "sparkle", "star", "bullet",
        "arrow", "ge", "pointer", "times", "diamond", "diamond_open",
        "sparkle_open", "lightning",
    ]
    # Simulated action-bar row at the bottom so the tinted glyphs can be judged
    # with the colors the plugin actually applies.
    d = ImageDraw.Draw(bg)
    for i, name in enumerate(names):
        cx = pad + (i % COLS) * (cell_px + pad)
        cy = pad + (i // COLS) * (cell_px + pad)
        frame = Image.new("RGBA", (CELL, CELL), (48, 54, 66, 255))
        frame.alpha_composite(sheet.crop(((i % COLS) * CELL, (i // COLS) * CELL, (i % COLS + 1) * CELL, (i // COLS + 1) * CELL)))
        bg.alpha_composite(frame.resize((cell_px, cell_px), Image.NEAREST), (cx, cy))
        d.text((cx + 2, cy + cell_px - 10), name, fill=(200, 210, 226, 255))
    out = PREVIEW_DIR / "minigame_ui.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    bg.save(out, "PNG")
    return out


if __name__ == "__main__":
    print("minigame font files:", generate_ui())
    print("preview:", make_ui_preview())
