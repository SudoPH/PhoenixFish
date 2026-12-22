"""Generate the optional pixel-art minigame UI glyphs for the resource pack.

The fishing minigame action bar currently uses vanilla/Unicode characters
(🎣 ▰ ▱ 🐠 🐟 🧵 ▮ · │). This module renders pixel-art replacements and appends
them to the vanilla default font through `assets/minecraft/font/default.json`
so the pack stays 100% optional: without the resource pack the plugin's
action bar works exactly as before, with the pack those exact characters are
drawn as crisp pixel icons (bars still get tinted green/orange/red by the
plugin's ActionBar colors).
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
COLS, ROWS = 3, 3

# Grid order (row-major) matches the bitmap sheet: 3x3 cells.
GLYPHS = [
    "\U0001F3A3",  # 🎣 rod icon (multicolor)
    "\u25B0",      # ▰ bar full (white, tinted by action bar color)
    "\u25B1",      # ▱ bar empty (white/dim, tinted)
    "\U0001F420",  # 🐠 hooked fish / player is on the fish (multicolor)
    "\U0001F41F",  # 🐟 fish (multicolor)
    "\U0001F9F5",  # 🧵 line spool (multicolor)
    "\u25AE",      # ▮ rod position marker (white, tinted)
    "\u00B7",      # · empty area dot (white, tinted)
    "\u2502",      # │ divider (white, tinted dark gray)
]

W = (255, 255, 255, 255)
W_SOFT = (255, 255, 255, 150)
T = (0, 0, 0, 0)


def cell_rod() -> Image.Image:
    im = Image.new("RGBA", (CELL, CELL), T)
    px = im.load()
    for i in range(9):
        x = 3 + i
        y = 13 - i
        px[x, y] = (110, 72, 38, 255)
        px[x + 1, y] = (176, 124, 68, 255)
        px[x, y - 1] = (64, 40, 20, 255)
    for i in (1, 2):
        x = 2 + i
        y = 14 - i
        px[x, y] = (232, 196, 112, 255)
        px[x + 1, y] = (176, 132, 64, 255)
    for y in range(5, 11):
        px[12, y] = (214, 220, 228, 255)
    px[12, 11] = (238, 82, 68, 255)
    px[13, 11] = (170, 44, 38, 255)
    px[12, 12] = (255, 255, 255, 255)
    px[11, 13] = (244, 248, 252, 255)
    px[12, 13] = (214, 220, 228, 255)
    return im


def cell_bar_full() -> Image.Image:
    im = Image.new("RGBA", (CELL, CELL), T)
    px = im.load()
    for y in range(5, 11):
        for x in range(1, 15):
            if x in (1, 14) and y in (5, 10):
                continue
            px[x, y] = W
    return im


def cell_bar_empty() -> Image.Image:
    im = Image.new("RGBA", (CELL, CELL), T)
    px = im.load()
    for x in range(2, 14):
        px[x, 5] = W_SOFT
        px[x, 10] = W_SOFT
    for y in range(6, 10):
        px[1, y] = W_SOFT
        px[14, y] = W_SOFT
        px[2, y] = (255, 255, 255, 60)
        px[13, y] = (255, 255, 255, 60)
    return im


def cell_fish(hooked: bool = False) -> Image.Image:
    im = Image.new("RGBA", (CELL, CELL), T)
    px = im.load()
    body = {
        7: [(5, 9), (10, 8)],
        8: [(3, 8), (11, 8)],
        9: [(2, 12), (11, 8)],
        10: [(2, 11), (10, 8)],
        11: [(3, 9), (9, 8)],
        12: [(5, 8), (8, 8)],
    }
    def fill(x0, x1, c, yy):
        for x in range(x0, x1 + 1):
            px[x, yy] = c
    for yy, spans in body.items():
        (x0, x1), (b0, b1) = spans
        fill(x0, x1, (110, 170, 210, 255), yy)
        if yy >= 10:
            fill(b0, b1, (224, 240, 248, 255), yy)
    for x in range(4, 10):
        px[x, 7] = (44, 86, 128, 255)
    # tail
    for x, y, c in (
        (12, 8, (72, 130, 176, 255)), (12, 11, (72, 130, 176, 255)),
        (13, 7, (50, 102, 150, 255)), (13, 8, (72, 130, 176, 255)),
        (13, 9, (50, 102, 150, 255)), (13, 10, (72, 130, 176, 255)),
        (13, 11, (50, 102, 150, 255)), (14, 6, (50, 102, 150, 255)),
        (14, 7, (72, 130, 176, 255)), (14, 11, (72, 130, 176, 255)),
        (14, 12, (50, 102, 150, 255)), (7, 6, (72, 130, 176, 255)),
        (8, 6, (110, 170, 210, 255)), (6, 12, (72, 130, 176, 255)),
        (4, 8, (255, 255, 255, 255)), (4, 9, (20, 24, 32, 255)),
    ):
        px[x, y] = c
    if hooked:
        for x, y, c in (
            (12, 4, (255, 232, 130, 255)), (13, 4, (255, 206, 74, 255)),
            (14, 5, (255, 232, 130, 255)), (14, 6, (255, 206, 74, 255)),
            (13, 7, (255, 255, 255, 255)), (2, 5, (255, 232, 130, 255)),
            (3, 4, (255, 255, 255, 255)), (2, 6, (255, 206, 74, 255)),
            (9, 3, (255, 246, 196, 255)), (10, 2, (255, 206, 74, 255)),
        ):
            px[x, y] = c
    return im


def cell_spool() -> Image.Image:
    im = Image.new("RGBA", (CELL, CELL), T)
    px = im.load()
    for y in range(3, 13):
        for x in range(5, 11):
            px[x, y] = (214, 220, 228, 255) if y % 2 else (170, 180, 194, 255)
    for x in range(3, 13):
        px[x, 2] = (156, 108, 60, 255)
        px[x, 3] = (110, 72, 38, 255)
        px[x, 12] = (110, 72, 38, 255)
        px[x, 13] = (156, 108, 60, 255)
    for y in range(4, 12):
        px[3, y] = (204, 148, 78, 255)
        px[12, y] = (204, 148, 78, 255)
    px[11, 13] = (214, 220, 228, 255)
    px[12, 14] = (214, 220, 228, 255)
    px[11, 14] = (244, 248, 252, 255)
    px[6, 5] = (255, 255, 255, 255)
    px[6, 6] = (255, 255, 255, 255)
    return im


def cell_marker() -> Image.Image:
    im = Image.new("RGBA", (CELL, CELL), T)
    px = im.load()
    for y in range(2, 14):
        for x in range(6, 10):
            if y in (2, 13) and x in (6, 9):
                continue
            px[x, y] = W
    return im


def cell_dot() -> Image.Image:
    im = Image.new("RGBA", (CELL, CELL), T)
    px = im.load()
    for y in range(7, 9):
        for x in range(7, 9):
            px[x, y] = W
    return im


def cell_divider() -> Image.Image:
    im = Image.new("RGBA", (CELL, CELL), T)
    px = im.load()
    for y in range(2, 14):
        px[7, y] = W
        px[8, y] = W_SOFT
    return im


def build_sheet() -> Image.Image:
    cells = [
        cell_rod(), cell_bar_full(), cell_bar_empty(),
        cell_fish(True), cell_fish(False), cell_spool(),
        cell_marker(), cell_dot(), cell_divider(),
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
                    "".join(GLYPHS[0:3]),
                    "".join(GLYPHS[3:6]),
                    "".join(GLYPHS[6:9]),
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
    names = ["rod", "bar_full", "bar_empty", "fish_hooked", "fish", "spool", "marker", "dot", "divider"]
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
