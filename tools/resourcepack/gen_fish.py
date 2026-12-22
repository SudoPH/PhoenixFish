"""Generate 32x32 pixel-art textures for all 32 PhoenixFish fish species.

Fish face left like vanilla fish items. Each species is built from a shared
parametric fish body (or a special silhouette: round puffer, manta ray, squid,
serpentine/whale shapes) with its own palette, fin style, pattern and extras.
Every sprite is normalized into a centered 26px box (81% of the 32px canvas,
same ratio as vanilla items) with a 1px dark outline and full transparency.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

from common import PREVIEW_DIR, TEXTURES_DIR, Canvas, ItemDef, checker_backdrop, rgba, save_texture
from gen_rods import normalize_frame, _font

SIZE = 32


def col(hex_color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    return rgba(hex_color, alpha)


def lerp_color(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(4))


# ---------------------------------------------------------------------------
# Palettes
# ---------------------------------------------------------------------------
BASE = {
    # id: (back, mid, light, belly, fin, fin_light, accent, accent2, outline)
    "sea_bass":      ("#4f7a4f", "#6f9a5e", "#9cc27a", "#e6e3c8", "#3f6a48", "#6f9a66", "#3a5c3c", "#d8d2a0", "#1c2a1c"),
    "anchovy":       ("#3f6a8a", "#6f9ab8", "#b8d8e8", "#eef4f4", "#4a7a9a", "#9ac0d8", "#2a4a66", "#f2f2f2", "#142230"),
    "sardine":       ("#2f5a78", "#7fa8c0", "#d0e4ee", "#f2f6f8", "#3a6a88", "#a8c8dc", "#1f3c54", "#33404a", "#12202c"),
    "pufferfish":    ("#b08a3e", "#d8b45a", "#f0d88a", "#f5edd0", "#a8782e", "#e0c070", "#6a4a1c", "#3a2a12", "#3a2810"),
    "wild_salmon":   ("#4a6a4a", "#7a8a5c", "#b0b07c", "#f0d8cc", "#5a5a44", "#9a8a66", "#c85a66", "#e8b0a8", "#22301c"),
    "mackerel":      ("#2a5a6a", "#4a8a7a", "#8ac0a8", "#e8eef0", "#2a4a5a", "#6a9a9a", "#142e38", "#d8e8e8", "#0e2028"),
    "herring":       ("#3a5a8a", "#8ab0d0", "#e0f0f8", "#ffffff", "#4a6a9a", "#b0d0e8", "#223a60", "#5a6a7a", "#142036"),
    "eel":           ("#3a4a2a", "#5a6a3a", "#8a9a5a", "#c8b878", "#2e3a20", "#6a7a48", "#1e2814", "#e8d080", "#141c0c"),
    "grouper":       ("#6a3a2e", "#9a5a3e", "#c88a5a", "#e8d0b0", "#5a2e22", "#b0704a", "#3e2018", "#f0c8a0", "#2a140e"),
    "bonito":        ("#234a72", "#3a6a9a", "#6a9ac0", "#eef0f2", "#254c74", "#5a88b0", "#142c48", "#e8d060", "#0e1c30"),
    "clownfish":     ("#d85a1e", "#f07a2a", "#ffa04a", "#ffd8a8", "#e06a24", "#ffb060", "#f8f8f8", "#1e1a1a", "#3a1408"),
    "tuna":          ("#1e3e6e", "#2e5a92", "#5a8ec0", "#e8eef2", "#1e3a64", "#4a78a8", "#14284a", "#e8c840", "#0a1628"),
    "pike":          ("#3e5e2e", "#5e7e3e", "#8aa85a", "#e0d8a8", "#34502a", "#7a9a52", "#1e3018", "#d8d070", "#14200e"),
    "catfish":       ("#4e463c", "#6e6252", "#948670", "#d8cdb8", "#3e362e", "#7e7260", "#2a241e", "#c8b890", "#1a1612"),
    "swordfish":     ("#1e3a5a", "#2e5680", "#5a8ab0", "#e0eaf0", "#1a3050", "#4a76a0", "#0e2038", "#d0e0ea", "#08182c"),
    "shark":         ("#4a5a68", "#6e7e8c", "#9aa8b4", "#eef2f4", "#3a4854", "#7e8c98", "#26323c", "#ffffff", "#18222a"),
    "bluefish":      ("#1e6a7a", "#2e94a4", "#6ac0c8", "#e8f0f2", "#1a5868", "#58a8b4", "#0e3a44", "#f0d050", "#082028"),
    "manta_ray":     ("#1e2a44", "#2e3e60", "#4a5e88", "#dde4ee", "#182238", "#3e5078", "#0e1424", "#8ab0d8", "#080c18"),
    "barracuda":     ("#3a5a5e", "#6a8a88", "#b0c4be", "#eef2ee", "#2e4a4e", "#88a8a2", "#1e3236", "#d8e0dc", "#101c1e"),
    "anglerfish":    ("#2e2434", "#4a3a50", "#6e5870", "#a890a0", "#241c2a", "#5a4660", "#f0e070", "#ffb830", "#120c16"),
    "sailfish":      ("#1e4a82", "#2e6ab0", "#5a9ad8", "#e8f0f8", "#1a3e70", "#4a88c8", "#142e56", "#f0c840", "#0a1c36"),
    "electric_eel":  ("#123e44", "#1e5c60", "#3a8a84", "#c8e8c0", "#0e3038", "#2e7a74", "#f0e040", "#fff8b0", "#06181c"),
    "sea_god":       ("#4a2a8a", "#6e3ec0", "#a070e8", "#e8d8ff", "#3a1e70", "#8a5ad8", "#f0c840", "#60e8f0", "#1a0c3a"),
    "kraken":        ("#3e1e5a", "#6a2e96", "#a050d0", "#d8b0f0", "#2e1446", "#8a44b8", "#f0c040", "#ff6060", "#160a24"),
    "giant_tuna":    ("#16305a", "#244a80", "#4a7ab0", "#e0e8f0", "#16305a", "#3a6698", "#0e2040", "#f0c838", "#061224"),
    "deep_sea_serpent": ("#163e3a", "#1e5e52", "#3a8e78", "#a8e0c0", "#0e302c", "#2e7a68", "#e8e050", "#80f0d0", "#061a18"),
    "golden_fish":   ("#b87a10", "#f0b828", "#ffe070", "#fff4b8", "#d89a18", "#ffd860", "#fffbe0", "#ff8c20", "#4a2c04"),
    "leviathan":     ("#4a3a90", "#6e5ac8", "#a89af0", "#e0d8ff", "#382c70", "#8a7ae0", "#68e0e8", "#f0d070", "#1c1440"),
    "void_whale":    ("#141224", "#24204a", "#3e3878", "#8a80c8", "#0e0c1c", "#2e2860", "#a070ff", "#f0e8ff", "#06050e"),
    "ancient_shark": ("#8a7040", "#b89a5e", "#d8c088", "#ece4c8", "#6e5a34", "#c0a86a", "#40d0c0", "#ffe070", "#2e2414"),
    "abyssal_dragonfish": ("#2a1e4a", "#46307a", "#7a5ab8", "#c8b0e8", "#1e1636", "#5e44a0", "#f060d0", "#60f0f0", "#0e0a1e"),
    "world_eater":   ("#1a1022", "#30183a", "#54285e", "#8a3a70", "#120a18", "#44204c", "#ff5050", "#c060ff", "#08040c"),
}

FISH_SPEC = {
    # shape, body half-height, tail style, dorsal style, pattern, extras
    "sea_bass": dict(shape="fish", H=6, profile="normal", tail="fork", dorsal="spiky", pattern="stripes_dark", stripes=4, extras=set()),
    "anchovy": dict(shape="fish", H=4, profile="slim", tail="fork", dorsal="small", pattern="lateral", extras=set()),
    "sardine": dict(shape="fish", H=4, profile="slim", tail="fork", dorsal="small", pattern="spots_row", extras=set()),
    "pufferfish": dict(shape="round", H=9, tail="fan", dorsal="small", pattern="spots_dark", extras={"spikes"}),
    "wild_salmon": dict(shape="fish", H=6, profile="normal", tail="fork", dorsal="small", pattern="salmon_stripe", extras=set()),
    "mackerel": dict(shape="fish", H=5, profile="slim", tail="fork", dorsal="small", pattern="tiger", extras=set()),
    "herring": dict(shape="fish", H=5, profile="slim", tail="fork", dorsal="small", pattern="belly_sheen", extras=set()),
    "eel": dict(shape="long", H=4, tail="point", dorsal="ridge", pattern="long_eel", extras=set()),
    "grouper": dict(shape="fish", H=8, profile="blunt", tail="fan", dorsal="spiky", pattern="blotches", extras={"big_mouth"}),
    "bonito": dict(shape="fish", H=6, profile="normal", tail="fork", dorsal="small", pattern="diag_stripes", extras={"finlets"}),
    "clownfish": dict(shape="fish", H=6, profile="normal", tail="fan", dorsal="small", pattern="bands", bands=3, extras=set()),
    "tuna": dict(shape="fish", H=7, profile="normal", tail="crescent", dorsal="small", pattern="lateral", extras={"finlets"}),
    "pike": dict(shape="fish", H=5, profile="slim", tail="fork", dorsal="small", pattern="spots_light", extras={"teeth", "long_head"}),
    "catfish": dict(shape="fish", H=6, profile="blunt", tail="fan", dorsal="small", pattern="whiskers_spot", extras={"whiskers"}),
    "swordfish": dict(shape="fish", H=5, profile="slim", tail="crescent", dorsal="tall", pattern="lateral", extras={"bill"}),
    "shark": dict(shape="fish", H=7, profile="normal", tail="crescent", dorsal="shark", pattern="shark_belly", extras={"teeth", "gills"}),
    "bluefish": dict(shape="fish", H=6, profile="normal", tail="fork", dorsal="spiky", pattern="lateral", extras=set()),
    "manta_ray": dict(shape="ray", H=10, tail="point", dorsal="none", pattern="ray", extras=set()),
    "barracuda": dict(shape="fish", H=4, profile="slim", tail="fork", dorsal="small", pattern="bars_dark", extras={"teeth", "long_head"}),
    "anglerfish": dict(shape="fish", H=8, profile="blunt", tail="fan", dorsal="small", pattern="plain", extras={"lure", "teeth", "angry_eye"}),
    "sailfish": dict(shape="fish", H=5, profile="slim", tail="crescent", dorsal="sail", pattern="bars_light", extras={"bill"}),
    "electric_eel": dict(shape="long", H=4, tail="point", dorsal="ridge", pattern="electric", extras={"sparks"}),
    "sea_god": dict(shape="fish", H=8, profile="normal", tail="lyre", dorsal="sail", pattern="divine", extras={"crown", "glow_eye", "sparkles"}),
    "kraken": dict(shape="squid", H=10, tail="none", dorsal="none", pattern="plain", extras=set()),
    "giant_tuna": dict(shape="fish", H=9, profile="fat", tail="crescent", dorsal="tall", pattern="tuna_big", extras={"finlets", "scar"}),
    "deep_sea_serpent": dict(shape="serpent", H=5, tail="point", dorsal="spines", pattern="serpent_scale", extras={"teeth", "glow_eye"}),
    "golden_fish": dict(shape="round", H=8, tail="lyre", dorsal="small", pattern="gold_sheen", extras={"sparkles"}),
    "leviathan": dict(shape="serpent", H=6, tail="lyre", dorsal="spines", pattern="leviathan_scale", extras={"horns", "glow_eye", "sparkles"}),
    "void_whale": dict(shape="whale", H=10, tail="fluke", dorsal="small", pattern="void_stars", extras={"glow_eye"}),
    "ancient_shark": dict(shape="fish", H=8, profile="normal", tail="crescent", dorsal="shark", pattern="ancient", extras={"teeth", "gills", "sparkles"}),
    "abyssal_dragonfish": dict(shape="serpent", H=5, tail="lyre", dorsal="spines", pattern="dragon_glow", extras={"horns", "whiskers", "teeth", "glow_eye"}),
    "world_eater": dict(shape="monster", H=10, tail="crescent", dorsal="spikes_big", pattern="world", extras={"maw"}),
}


def make_palette(fid: str) -> dict[str, tuple[int, int, int, int]]:
    back, mid, light, belly, fin, fin_light, accent, accent2, outline = BASE[fid]
    return {
        "back": col(back), "mid": col(mid), "light": col(light), "belly": col(belly),
        "fin": col(fin), "finl": col(fin_light), "acc": col(accent), "acc2": col(accent2),
        "outline": col(outline), "white": col("#ffffff"), "black": col("#141414"),
        "eye": col("#f8f8f8"), "pupil": col("#101014"), "red": col("#e04040"),
    }


class Painter:
    def __init__(self, size: int = SIZE):
        self.im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        self.px = self.im.load()
        self.mask = Image.new("L", (size, size), 0)
        self.mpx = self.mask.load()

    def put(self, x, y, color, body=True):
        if 0 <= x < SIZE and 0 <= y < SIZE:
            self.px[x, y] = color
            if body:
                self.mpx[x, y] = 255

    def body_pixel(self, x, y):
        return 0 <= x < SIZE and 0 <= y < SIZE and self.px[x, y][3] > 0 and self.mpx[x, y] > 0

    def draw(self):
        return ImageDraw.Draw(self.im)

    def poly(self, points, color, body=True):
        mask = Image.new("L", (SIZE, SIZE), 0)
        ImageDraw.Draw(mask).polygon(points, fill=255)
        self._apply_mask(mask, color, body)

    def ellipse(self, bbox, color, body=True):
        mask = Image.new("L", (SIZE, SIZE), 0)
        ImageDraw.Draw(mask).ellipse(bbox, fill=255)
        self._apply_mask(mask, color, body)

    def _apply_mask(self, mask, color, body):
        m = mask.load()
        for y in range(SIZE):
            for x in range(SIZE):
                if m[x, y] > 0:
                    if callable(color):
                        c = color(x, y)
                        if c is not None:
                            self.put(x, y, c, body)
                    else:
                        self.put(x, y, color, body)

    def line(self, points, color, width=1, body=True):
        mask = Image.new("L", (SIZE, SIZE), 0)
        d = ImageDraw.Draw(mask)
        d.line(points, fill=255, width=width, joint="curve")
        for p in points:
            r = max(0, width // 2)
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=255)
        self._apply_mask(mask, color, body)

    def put_mask_body(self, x, y, color):
        if 0 <= x < SIZE and 0 <= y < SIZE and self.mpx[x, y] > 0:
            self.px[x, y] = color

    def add_outline(self, color):
        src = self.im.copy().load()
        for y in range(SIZE):
            for x in range(SIZE):
                if src[x, y][3] > 0:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < SIZE and 0 <= ny < SIZE and src[nx, ny][3] > 0:
                        self.px[x, y] = color
                        break

    def image(self, outline_color):
        self.add_outline(outline_color)
        # scale silhouette into centered 26px box (81% like vanilla items)
        return normalize_frame(self.im, 26)


def profile_h(u: float, profile: str) -> float:
    anchors = {
        "normal": [(0, .22), (.08, .60), (.22, .92), (.45, 1.0), (.68, .90), (.86, .60), (1.0, .26)],
        "slim":   [(0, .18), (.08, .48), (.25, .84), (.50, 1.0), (.75, .84), (.90, .48), (1.0, .20)],
        "fat":    [(0, .32), (.10, .78), (.30, 1.0), (.55, 1.0), (.75, .88), (.90, .58), (1.0, .24)],
        "blunt":  [(0, .46), (.07, .84), (.24, 1.0), (.52, .92), (.76, .72), (.92, .46), (1.0, .24)],
    }[profile]
    for (u0, h0), (u1, h1) in zip(anchors, anchors[1:]):
        if u <= u1:
            t = (u - u0) / max(1e-6, u1 - u0)
            t = t * t * (3 - 2 * t)
            return h0 + (h1 - h0) * t
    return anchors[-1][1]


def draw_eye(p: Painter, pal, x, y, angry=False, glow=False, big=False):
    r = 1.5 if big else 1.2
    if glow:
        p.px[x, y] = pal["acc2"]
        p.px[x - 1, y] = pal["acc"]
        p.px[x + 1, y] = pal["acc"]
        p.px[x, y - 1] = pal["acc2"]
        p.px[x, y + 1] = pal["acc"]
        p.px[x, y] = pal["acc2"]
        p.px[x + 1, y] = pal["white"]
        return
    p.put(x, y, pal["eye"], False)
    p.put(x - 1, y, pal["eye"], False)
    p.put(x, y - 1, pal["eye"], False)
    p.put(x - 1, y - 1, pal["eye"], False)
    p.put(x - 1, y, pal["pupil"], False)
    p.put(x - 1, y - 1, pal["pupil"], False)
    p.put(x, y, pal["pupil"], False)
    if angry:
        p.put(x + 1, y - 2, pal["outline"], False)
        p.put(x, y - 2, pal["outline"], False)


def apply_pattern(p: Painter, pal, spec, x0, x1, cy, H):
    pat = spec.get("pattern", "plain")
    if pat == "stripes_dark":
        n = spec.get("stripes", 4)
        for i in range(n):
            sx = int(x0 + (x1 - x0) * (0.30 + 0.14 * i))
            for x in range(sx, min(sx + 2, x1)):
                for y in range(cy - H, cy + H + 1):
                    if p.body_pixel(x, y):
                        p.put_mask_body(x, y, pal["acc"])
    elif pat == "lateral":
        for x in range(x0 + 1, x1):
            p.put_mask_body(x, cy - 1, pal["acc2"])
        for x in range(x0 + 4, x1 - 2, 5):
            p.put_mask_body(x, cy - 2, pal["acc"])
    elif pat == "spots_row":
        for i, x in enumerate(range(x0 + 4, x1 - 2, 4)):
            p.put_mask_body(x, cy - H * 0.45 + (i % 2) * 2, pal["acc"])
    elif pat == "spots_dark":
        for x, y in ((11, 12), (15, 10), (18, 14), (13, 19), (17, 21), (20, 17)):
            for dx, dy in ((0, 0), (1, 0), (0, 1)):
                p.put_mask_body(x + dx, y + dy, pal["acc2"])
    elif pat == "salmon_stripe":
        for x in range(x0 + 2, x1 - 1):
            p.put_mask_body(x, cy, pal["acc"])
            p.put_mask_body(x, cy + 1, pal["acc"])
            p.put_mask_body(x, cy - 1, lerp_color(pal["mid"], pal["acc"], 0.5))
    elif pat == "tiger":
        for i in range(6):
            base_x = x0 + 5 + i * 3
            for d in range(4):
                x = base_x + d
                yy = cy - H + 1 + d * 2 - i % 2
                p.put_mask_body(x, yy, pal["acc"])
                p.put_mask_body(x, yy + 1, pal["acc"])
    elif pat == "diag_stripes":
        for i in range(5):
            bx = x0 + 5 + i * 3
            for d in range(4):
                x = bx - d
                y = cy - H + 1 + d * 2
                p.put_mask_body(x, y, pal["acc"])
                p.put_mask_body(x, y + 1, pal["acc"])
    elif pat == "belly_sheen":
        for x in range(x0 + 3, x1 - 2, 2):
            p.put_mask_body(x, cy + 2, pal["acc2"])
    elif pat == "blotches":
        for x, y in ((8, 14), (13, 11), (17, 16), (11, 19), (19, 20), (15, 22)):
            for dx, dy in ((0, 0), (1, 0), (2, 0), (1, 1), (0, 1), (1, -1)):
                p.put_mask_body(x + dx, y + dy, pal["acc"])
    elif pat == "bands":
        n = spec.get("bands", 3)
        for i in range(1, n + 1):
            sx = int(x0 + (x1 - x0) * i / (n + 1)) - 1
            for x in range(sx - 1, sx + 2):
                for y in range(cy - H - 2, cy + H + 2):
                    if p.body_pixel(x, y):
                        p.put_mask_body(x, y, pal["acc"])
        for i in range(1, n + 1):
            sx = int(x0 + (x1 - x0) * i / (n + 1)) - 1
            for x in (sx - 2, sx + 2):
                for y in range(cy - H, cy + H + 1):
                    if p.body_pixel(x, y):
                        p.put_mask_body(x, y, pal["acc2"])
    elif pat == "spots_light":
        for i, x in enumerate(range(x0 + 4, x1 - 2, 3)):
            for dy in (0, 1):
                p.put_mask_body(x, cy - H * 0.35 + (i % 2) * 2 + dy, pal["acc2"])
            p.put_mask_body(x + 1, cy + 2 + (i % 2), pal["light"])
    elif pat == "whiskers_spot":
        for x in range(x0 + 4, x1 - 2, 4):
            p.put_mask_body(x, cy + 1, pal["acc"])
    elif pat == "shark_belly":
        for x in range(x0 + 2, x1):
            for y in range(cy + 1, cy + H + 1):
                if p.body_pixel(x, y) and y >= cy + 1:
                    p.put_mask_body(x, y, pal["belly"] if y > cy + H * 0.45 else pal["light"])
    elif pat == "bars_dark":
        for i in range(6):
            sx = x0 + 5 + i * 3
            for y in range(cy - H, cy + H + 1):
                if p.body_pixel(sx, y) or p.body_pixel(sx + 1, y):
                    p.put_mask_body(sx, y, pal["acc"])
                    p.put_mask_body(sx + 1, y, pal["acc"])
    elif pat == "bars_light":
        for i in range(5):
            sx = x0 + 5 + i * 3
            for y in range(cy - H - 1, cy + H + 1):
                if p.body_pixel(sx, y):
                    p.put_mask_body(sx, y, pal["acc2"])
    elif pat == "electric":
        for x in range(x0 + 2, x1):
            yy = cy - 1 + (1 if (x // 2) % 2 == 0 else -1)
            p.put_mask_body(x, yy, pal["acc"])
            if x % 3 == 0:
                p.put_mask_body(x, yy + 1, pal["acc2"])
    elif pat == "serpent_scale":
        for x in range(x0 + 2, x1 - 1, 2):
            yy = cy - 1 + (x % 3 - 1)
            p.put_mask_body(x, yy, pal["acc"])
            p.put_mask_body(x, yy + 1, pal["acc2"])
    elif pat == "leviathan_scale":
        for x in range(x0 + 2, x1 - 1, 2):
            yy = cy - 2 + (x % 4 // 2)
            p.put_mask_body(x, yy, pal["acc2"])
            p.put_mask_body(x + 1, yy + 1, pal["light"])
    elif pat == "dragon_glow":
        for x in range(x0 + 2, x1):
            if x % 2 == 0:
                yy = cy + 1 + (x % 3 - 1)
                p.put_mask_body(x, yy, pal["acc"])
            if x % 5 == 0:
                p.put_mask_body(x, cy - 1, pal["acc2"])
    elif pat == "gold_sheen":
        for x in range(x0 + 2, x1 - 1, 3):
            p.put_mask_body(x, cy - H * 0.4, pal["acc"])
            p.put_mask_body(x + 1, cy - H * 0.4 + 1, pal["acc2"])
    elif pat == "divine":
        for x in range(x0 + 2, x1):
            if (x // 2) % 2 == 0:
                p.put_mask_body(x, cy, pal["acc"])
            p.put_mask_body(x, cy + 2, pal["acc2"]) if x % 3 == 0 else None
    elif pat == "tuna_big":
        for x in range(x0 + 3, x1 - 1, 2):
            p.put_mask_body(x, cy - H * 0.6, pal["acc"])
        for x in range(x0 + 5, x1 - 2, 4):
            p.put_mask_body(x, cy + 1, pal["acc2"])
    elif pat == "void_stars":
        for x, y in ((8, 12), (12, 16), (16, 11), (19, 17), (11, 20), (21, 14), (15, 21)):
            p.put_mask_body(x, y, pal["acc2"])
            p.put_mask_body(x + 1, y, pal["acc"])
    elif pat == "ancient":
        for x in range(x0 + 2, x1 - 1, 3):
            p.put_mask_body(x, cy, pal["acc"])
            p.put_mask_body(x, cy + 1, pal["acc2"])
    elif pat == "world":
        for x, y in ((7, 11), (12, 9), (16, 13), (9, 18), (19, 20), (13, 22), (21, 15)):
            p.put_mask_body(x, y, pal["acc"])
            p.put_mask_body(x + 1, y, pal["acc2"])
    elif pat == "long_eel":
        for x in range(4, 27):
            pass
    elif pat == "ray":
        for x, y in ((10, 12), (13, 15), (15, 19), (11, 16)):
            p.put_mask_body(x, y, pal["belly"])
            p.put_mask_body(x + 1, y, pal["belly"])


def draw_fish_shape(p: Painter, pal, spec, fid):
    H = spec["H"]
    x0, x1 = 2, 25
    cy = 16
    # body polygon from profile
    top_pts, bot_pts = [], []
    for x in range(x0, x1 + 1):
        u = (x - x0) / float(x1 - x0)
        h = max(1.2, profile_h(u, spec.get("profile", "normal")) * H)
        top_pts.append((x, cy - h))
        bot_pts.append((x, cy + h))
    body = top_pts + list(reversed(bot_pts))
    p.poly(body, pal["mid"])
    # shading: top lighter, bottom darker then belly
    top_shade = [(x, y) for x, y in top_pts]
    p.poly(top_pts + [(x1, cy - 0.5), (x0, cy - 0.5)], pal["light"])
    p.poly([(x0, cy + 0.5), (x1, cy + 0.5)] + list(reversed(bot_pts)), pal["belly"])
    for x in range(x0, x1 + 1):
        u = (x - x0) / float(x1 - x0)
        h = max(1.2, profile_h(u, spec.get("profile", "normal")) * H)
        yb = int(round(cy + h * 0.55))
        p.put_mask_body(x, yb, lerp_color(pal["mid"], pal["belly"], 0.55))
    apply_pattern(p, pal, spec, x0, x1, cy, H)

    # tail
    tail = spec.get("tail", "fork")
    tb = x1 - 1
    if tail == "fork":
        p.poly([(tb, cy - 2), (30, cy - H * 0.75), (28, cy - 1), (27, cy), (28, cy + 1), (30, cy + H * 0.75), (tb, cy + 2)], pal["fin"])
        p.poly([(tb + 1, cy - 1), (29, cy - H * 0.55), (28, cy - 1)], pal["finl"])
        p.poly([(tb + 1, cy + 1), (29, cy + H * 0.55), (28, cy + 1)], pal["finl"])
    elif tail == "fan":
        p.poly([(tb, cy - 2), (30, cy - H * 0.85), (31, cy - H * 0.35), (29, cy), (31, cy + H * 0.35), (30, cy + H * 0.85), (tb, cy + 2)], pal["fin"])
        for dy in (-H * 0.5, 0, H * 0.5):
            p.line([(tb + 1, cy), (30, int(cy + dy))], pal["finl"], 1, body=False)
    elif tail == "crescent":
        p.poly([(tb, cy - 2), (29, cy - H * 0.8), (31, cy - H * 0.55), (28, cy), (31, cy + H * 0.55), (29, cy + H * 0.8), (tb, cy + 2)], pal["fin"])
        p.poly([(28, cy - H * 0.45), (30, cy - H * 0.3), (27, cy), (30, cy + H * 0.3), (28, cy + H * 0.45), (26, cy)], pal["finl"])
    elif tail == "lyre":
        p.poly([(tb, cy - 2), (27, cy - H * 0.5), (31, cy - H * 1.0), (30, cy - H * 0.35), (27, cy), (30, cy + H * 0.35), (31, cy + H * 1.0), (27, cy + H * 0.5), (tb, cy + 2)], pal["fin"])
        p.line([(tb + 1, cy - 1), (30, int(cy - H * 0.9))], pal["finl"], 1, body=False)
        p.line([(tb + 1, cy + 1), (30, int(cy + H * 0.9))], pal["finl"], 1, body=False)
    elif tail == "fluke":
        p.poly([(tb, cy - 2), (28, cy - 3), (31, cy - H * 0.85), (30, cy), (31, cy + H * 0.85), (28, cy + 3), (tb, cy + 2)], pal["fin"])
    elif tail == "point":
        p.poly([(tb, cy - 2), (31, cy), (tb, cy + 2)], pal["fin"])

    # dorsal fin
    dorsal = spec.get("dorsal", "small")
    if dorsal == "small":
        p.poly([(x0 + 7, cy - H + 1), (x0 + 11, cy - H - 3), (x0 + 15, cy - H + 1)], pal["fin"])
        p.line([(x0 + 11, cy - H - 2), (x0 + 11, cy - H + 1)], pal["finl"], 1)
    elif dorsal == "spiky":
        p.poly([(x0 + 6, cy - H + 1), (x0 + 8, cy - H - 4), (x0 + 10, cy - H + 1), (x0 + 12, cy - H - 4), (x0 + 14, cy - H + 1), (x0 + 16, cy - H - 3), (x0 + 18, cy - H + 1)], pal["fin"])
    elif dorsal == "tall":
        p.poly([(x0 + 7, cy - H + 1), (x0 + 10, cy - H - 6), (x0 + 15, cy - H - 4), (x0 + 18, cy - H + 1)], pal["fin"])
        p.line([(x0 + 10, cy - H - 5), (x0 + 13, cy - H + 1)], pal["finl"], 1)
    elif dorsal == "sail":
        p.poly([(x0 + 5, cy - H + 1), (x0 + 7, cy - H - 6), (x0 + 11, cy - H - 8), (x0 + 16, cy - H - 6), (x0 + 19, cy - H + 1)], pal["fin"])
        for i in range(4):
            xx = x0 + 8 + i * 3
            p.line([(xx, cy - H), (xx + 1, cy - H - 5)], pal["finl"], 1, body=False)
    elif dorsal == "shark":
        p.poly([(x0 + 8, cy - H + 1), (x0 + 12, cy - H - 6), (x0 + 16, cy - H + 1)], pal["fin"])
        p.line([(x0 + 12, cy - H - 5), (x0 + 11, cy - H)], pal["finl"], 1)
        # second small dorsal
        p.poly([(x0 + 17, cy - H + 1), (x0 + 19, cy - H - 2), (x0 + 21, cy - H + 1)], pal["fin"])
    elif dorsal == "ridge":
        p.poly([(x0 + 8, cy - H + 2), (x0 + 12, cy - H + 2), (x0 + 12, cy - H + 3), (x0 + 8, cy - H + 3)], pal["fin"])
    elif dorsal == "spines":
        for i in range(5):
            sx = x0 + 8 + i * 3
            p.poly([(sx, cy - H + 1), (sx + 1, cy - H - 3), (sx + 2, cy - H + 1)], pal["fin"])
    elif dorsal == "spikes_big":
        for i in range(3):
            sx = x0 + 9 + i * 4
            p.poly([(sx - 1, cy - H + 1), (sx, cy - H - 6), (sx + 2, cy - H + 1)], pal["fin"])
            p.put(sx, cy - H - 5, pal["acc"], False)

    # anal / pelvic fin
    p.poly([(x0 + 10, cy + H - 1), (x0 + 14, cy + H + 3), (x0 + 17, cy + H - 1)], pal["fin"])
    # pectoral fin
    p.poly([(x0 + 8, cy + 1), (x0 + 13, cy + 4), (x0 + 14, cy + 1)], pal["fin"])
    p.line([(x0 + 9, cy + 2), (x0 + 13, cy + 3)], pal["finl"], 1, body=False)

    # mouth
    p.line([(x0 + 1, cy + 2), (x0 + 4, cy + 2)], pal["outline"], 1, body=False)
    extras = spec.get("extras", set())
    if "big_mouth" in extras:
        p.line([(x0 + 1, cy + 3), (x0 + 6, cy + 4)], pal["outline"], 2, body=False)
    if "teeth" in extras:
        for tx in (x0 + 1, x0 + 3):
            p.put(tx, cy + 2, pal["white"], False)
            p.put(tx, cy + 3, pal["white"], False)
    if "bill" in extras:
        p.poly([(x0 + 1, cy), (0, cy), (x0 - 2, cy - 0.5), (x0 + 1, cy + 1)], pal["light"])
        p.line([(x0, cy), (x0 - 1, cy)], pal["acc"], 1, body=False)
    if "whiskers" in extras:
        p.line([(x0 + 2, cy + 3), (x0 - 1, cy + 6), (x0 - 2, cy + 8)], pal["acc"], 1, body=False)
        p.line([(x0 + 3, cy + 3), (x0 + 1, cy + 7)], pal["acc"], 1, body=False)
    if "gills" in extras:
        for i in range(3):
            gx = x0 + 5 + i * 2
            p.line([(gx, cy - 1), (gx, cy + 3)], pal["outline"], 1, body=False)
    if "finlets" in extras:
        for i in range(3):
            fx = x1 - 5 + i * 2
            p.put(fx, cy - 2, pal["acc"], False)
            p.put(fx, cy + 2, pal["acc"], False)
    if "lure" in extras:
        p.line([(x0 + 8, cy - H - 3), (x0 + 6, cy - H - 6), (x0 + 3, cy - H - 6)], pal["acc"], 1, body=False)
        for dx, dy in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)):
            p.put(x0 + 2 + dx, cy - H - 6 + dy, pal["acc2"], False)
        p.put(x0 + 2, cy - H - 6, pal["white"], False)
    if "sparkles" in extras:
        for sx, sy in ((6, 5), (27, 7), (24, 26), (4, 24)):
            p.put(sx, sy, pal["acc2"], False)
            p.put(sx + 1, sy, pal["white"], False)
            p.put(sx, sy + 1, pal["acc"], False)
    if "sparks" in extras:
        for sx, sy in ((6, 6), (25, 5), (22, 27), (5, 25)):
            p.put(sx, sy, pal["acc2"], False)
            p.put(sx + 1, sy, pal["acc"], False)
    if "horns" in extras:
        p.poly([(x0 + 5, cy - H + 1), (x0 + 3, cy - H - 5), (x0 + 8, cy - H + 1)], pal["acc"])
        p.poly([(x0 + 7, cy - H + 1), (x0 + 8, cy - H - 4), (x0 + 11, cy - H + 1)], pal["acc2"])
    if "crown" in extras:
        cx0 = x0 + 7
        p.poly([(cx0, cy - H - 2), (cx0, cy - H - 6), (cx0 + 2, cy - H - 4), (cx0 + 4, cy - H - 7), (cx0 + 6, cy - H - 4), (cx0 + 8, cy - H - 6), (cx0 + 8, cy - H - 2)], pal["acc"])
        p.put(cx0 + 4, cy - H - 6, pal["acc2"], False)
    if "scar" in extras:
        for sx, sy in ((12, 12), (13, 13), (14, 14), (13, 12)):
            p.put_mask_body(sx, sy, pal["belly"])

    # eye
    ex, ey = x0 + 4, cy - max(1, int(H * 0.15))
    if "glow_eye" in extras:
        draw_eye(p, pal, ex, ey, glow=True)
    else:
        draw_eye(p, pal, ex, ey, angry=("angry_eye" in extras))


def draw_round(p: Painter, pal, spec, fid):
    H = spec["H"]
    cx, cy = 13, 16

    def circ_color(x, y):
        d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
        if d > H:
            return None
        if y < cy - H * 0.25:
            return pal["light"] if y < cy - H * 0.55 else pal["mid"]
        if y > cy + H * 0.3:
            return pal["belly"]
        return pal["mid"]

    # spikes around circle
    for i in range(12):
        ang = i * math.pi / 6
        if 2.2 < ang < 4.1 or 5.7 < ang < 6.5:
            continue
        bxp = cx + math.cos(ang) * (H - 0.5)
        byp = cy + math.sin(ang) * (H - 0.5)
        tx = cx + math.cos(ang) * (H + 3)
        ty = cy + math.sin(ang) * (H + 3)
        ang2 = ang + 0.22
        bx2 = cx + math.cos(ang2) * (H - 0.8)
        by2 = cy + math.sin(ang2) * (H - 0.8)
        p.poly([(int(bxp), int(byp)), (int(tx), int(ty)), (int(bx2), int(by2))], pal["finl"] if i % 2 else pal["fin"])
    p.ellipse([cx - H, cy - H, cx + H, cy + H], circ_color)
    apply_pattern(p, pal, spec, cx - H, cx + H, cy, H)
    # tail
    p.poly([(cx + H - 1, cy - 3), (31, cy - 5), (29, cy), (31, cy + 5), (cx + H - 1, cy + 3)], pal["fin"])
    p.poly([(cx + H, cy - 1), (30, cy - 2), (29, cy)], pal["finl"])
    p.poly([(cx + H, cy + 1), (30, cy + 2), (29, cy)], pal["finl"])
    # side fin
    p.poly([(cx + 1, cy + 2), (cx + 5, cy + 6), (cx + 6, cy + 2)], pal["fin"])
    # lips
    p.line([(cx - H + 1, cy + 2), (cx - H + 4, cy + 3)], pal["outline"], 1, body=False)
    p.line([(cx - H + 1, cy + 4), (cx - H + 4, cy + 4)], pal["outline"], 1, body=False)
    # eye (big)
    ex, ey = cx - 4, cy - 2
    for dx, dy, c in ((0, 0, "eye"), (-1, 0, "eye"), (0, -1, "eye"), (-1, -1, "eye")):
        p.put(ex + dx, ey + dy, pal[c], False)
    p.put(ex - 1, ey, pal["pupil"], False)
    p.put(ex - 1, ey - 1, pal["pupil"], False)
    p.put(ex, ey, pal["pupil"], False)
    p.put(ex - 2, ey - 1, pal["white"], False)
    if "sparkles" in spec.get("extras", set()):
        for sx, sy in ((5, 4), (27, 8), (26, 27), (4, 25)):
            p.put(sx, sy, pal["acc2"], False)
            p.put(sx + 1, sy, pal["white"], False)
            p.put(sx, sy + 1, pal["acc"], False)


def draw_long(p: Painter, pal, spec, fid):
    H = spec["H"]
    fid_curve = {
        "eel": [(-1, 22), (6, 24), (11, 20), (10, 14), (14, 10), (21, 9), (26, 12), (30, 9)],
        "electric_eel": [(-1, 24), (5, 25), (11, 21), (9, 15), (13, 9), (20, 7), (26, 10), (30, 6)],
        "deep_sea_serpent": [(1, 21), (6, 24), (11, 21), (13, 15), (18, 11), (24, 12), (27, 7), (30, 8)],
        "leviathan": [(1, 25), (6, 26), (11, 22), (11, 15), (16, 10), (22, 9), (26, 13), (30, 7)],
        "abyssal_dragonfish": [(1, 20), (6, 22), (11, 19), (12, 13), (17, 9), (22, 10), (26, 14), (30, 10)],
    }[fid]
    w = max(3, H)
    # body base then highlight/belly
    p.line(fid_curve, pal["mid"], width=w)
    top_pts = [(x, y - w // 2 + 1) for x, y in fid_curve]
    p.line(top_pts, pal["light"], width=max(1, w // 3))
    bot_pts = [(x, y + w // 2 - 1) for x, y in fid_curve]
    p.line(bot_pts, pal["belly"], width=max(1, w // 4))
    # pattern along curve (approx by segments)
    pat = spec.get("pattern")
    for i, (x, y) in enumerate(fid_curve):
        if i == 0:
            continue
        if pat == "electric":
            for t in range(6):
                px = int(x - (fid_curve[i - 1][0] - x) * t / 6)
                py = int(y - (fid_curve[i - 1][1] - y) * t / 6) + (1 if (px // 2) % 2 else -1)
                p.put_mask_body(px, py, pal["acc"])
        elif pat in ("serpent_scale", "leviathan_scale", "dragon_glow"):
            for t in range(4):
                px = int(x - (fid_curve[i - 1][0] - x) * t / 4)
                py = int(y - (fid_curve[i - 1][1] - y) * t / 4)
                if (px + py) % 3 == 0:
                    p.put_mask_body(px, py, pal["acc"])
                if (px - py) % 4 == 0:
                    p.put_mask_body(px, py + 1, pal["acc2"])
        elif pat == "long_eel":
            if (x + y) % 4 == 0:
                p.put_mask_body(x, y + 1, pal["acc"])
    # dorsal spines
    dorsal = spec.get("dorsal", "ridge")
    if dorsal == "spines":
        for i in (2, 4, 6):
            x, y = fid_curve[i]
            p.poly([(x - 1, y - w // 2), (x, y - w // 2 - 4), (x + 2, y - w // 2)], pal["fin"])
    # fins
    for (fx, fy) in (fid_curve[2], fid_curve[5]):
        p.poly([(fx, fy), (fx + 4, fy + w // 2 + 3), (fx + 5, fy + 1)], pal["fin"])
    # head shading / eye at start
    hx, hy = fid_curve[0]
    hx, hy = fid_curve[1]
    ex, ey = hx - 2, hy - 1
    if "glow_eye" in spec.get("extras", set()):
        draw_eye(p, pal, ex, ey, glow=True)
    else:
        draw_eye(p, pal, ex, ey)
    # mouth / teeth at left tip
    p.line([(1, hy + 1), (4, hy + 2)], pal["outline"], 1, body=False)
    if "teeth" in spec.get("extras", set()):
        for tx in (1, 3):
            p.put(tx, hy + 1, pal["white"], False)
            p.put(tx, hy + 2, pal["white"], False)
    if "horns" in spec.get("extras", set()):
        p.poly([(3, hy - w // 2), (1, hy - w // 2 - 5), (6, hy - w // 2 - 1)], pal["acc"])
        p.poly([(6, hy - w // 2), (7, hy - w // 2 - 4), (10, hy - w // 2)], pal["acc2"])
    if "whiskers" in spec.get("extras", set()):
        p.line([(3, hy + 2), (0, hy + 6)], pal["acc"], 1, body=False)
    if "sparkles" in spec.get("extras", set()):
        for sx, sy in ((5, 4), (26, 3), (25, 27), (3, 28)):
            p.put(sx, sy, pal["acc2"], False)
            p.put(sx + 1, sy, pal["white"], False)
    # tail flare
    tx, ty = fid_curve[-1]
    p.poly([(tx - 1, ty - 1), (31, ty - 6), (30, ty), (31, ty + 5), (tx - 1, ty + 2)], pal["fin"])


def draw_ray(p: Painter, pal, spec, fid):
    # diamond wings
    wing = [(2, 16), (10, 8), (17, 3), (22, 9), (25, 16), (22, 23), (17, 29), (10, 24)]
    p.poly(wing, pal["mid"])
    # lighter top wing edges
    p.poly([(2, 16), (10, 8), (17, 3), (22, 9), (25, 16)], pal["light"])
    p.poly([(17, 3), (22, 9), (25, 16), (19, 15), (14, 9)], pal["back"])
    # white belly patches
    for x, y in ((10, 13), (12, 14), (13, 16), (11, 18), (15, 12)):
        p.put_mask_body(x, y, pal["belly"])
        p.put_mask_body(x + 1, y, pal["belly"])
    # head lobes (cephalic fins)
    p.poly([(2, 16), (6, 12), (8, 14), (4, 17)], pal["fin"])
    p.poly([(2, 16), (6, 20), (8, 18), (4, 15)], pal["fin"])
    # eyes
    for ex, ey in ((8, 13), (8, 18)):
        p.put(ex, ey, pal["black"], False)
        p.put(ex + 1, ey, pal["acc2"], False)
    # long tail
    p.line([(24, 16), (28, 15), (31, 17)], pal["fin"], 2, body=False)
    p.line([(24, 16), (28, 15), (31, 17)], pal["outline"], 1, body=False)
    # wing tips accent
    p.put(17, 4, pal["acc2"], False)


def draw_whale(p: Painter, pal, spec, fid):
    H = spec["H"]
    x0, x1 = 1, 23
    cy = 16
    top, bot = [], []
    for x in range(x0, x1 + 1):
        u = (x - x0) / float(x1 - x0)
        h = max(1.5, profile_h(u, "blunt") * H)
        top.append((x, cy - h))
        bot.append((x, cy + h))
    p.poly(top + list(reversed(bot)), pal["mid"])
    p.poly(top + [(x1, cy), (x0, cy)], pal["light"])
    p.poly([(x0, cy)] + list(reversed(bot)), pal["belly"] if False else pal["back"])
    # belly grooves
    for x in range(x0 + 3, x1 - 2, 2):
        p.put_mask_body(x, cy + H * 0.55, pal["light"])
    apply_pattern(p, pal, spec, x0, x1, cy, H)
    # fluke tail
    p.poly([(x1 - 1, cy - 2), (27, cy - 3), (31, cy - 8), (30, cy), (31, cy + 8), (27, cy + 3), (x1 - 1, cy + 2)], pal["fin"])
    p.poly([(27, cy), (31, cy - 6), (30, cy)], pal["finl"])
    p.poly([(27, cy), (31, cy + 6), (30, cy)], pal["finl"])
    # small dorsal
    p.poly([(15, cy - H + 1), (18, cy - H - 3), (21, cy - H + 1)], pal["fin"])
    # pectoral flipper
    p.poly([(8, cy + 3), (13, cy + 8), (15, cy + 3)], pal["fin"])
    # mouth line
    p.line([(2, cy + 3), (8, cy + 4)], pal["outline"], 1, body=False)
    draw_eye(p, pal, 5, cy - 1, glow=("glow_eye" in spec.get("extras", set())))
    # blow hole star sparkle
    p.put(6, cy - H - 1, pal["acc2"], False)
    p.put(5, cy - H - 2, pal["acc"], False)


def draw_squid(p: Painter, pal, spec, fid):
    # mantle
    p.poly([(17, 7), (26, 5), (30, 12), (29, 21), (22, 24), (16, 19), (15, 12)], pal["mid"])
    p.poly([(17, 7), (26, 5), (29, 10), (19, 11)], pal["light"])
    p.poly([(22, 24), (29, 21), (27, 17), (18, 20)], pal["back"])
    # fins at mantle tip
    p.poly([(26, 5), (31, 4), (30, 9)], pal["fin"])
    p.poly([(29, 21), (31, 26), (26, 24)], pal["fin"])
    # head
    p.ellipse([8, 11, 19, 23], pal["mid"])
    p.ellipse([9, 12, 18, 19], pal["light"])
    # eyes big
    for ex, ey in ((11, 15), (11, 20)):
        for dx in range(2):
            for dy in range(2):
                p.put(ex + dx, ey + dy, pal["acc2"], False)
        p.put(ex, ey, pal["black"], False)
        p.put(ex, ey + 1, pal["black"], False)
        p.put(ex + 1, ey, pal["white"] if ex == 11 and ey == 15 else pal["acc"], False)
    # tentacles
    for i, (ty, dx) in enumerate(((15, 0), (18, 1), (21, 2), (24, 3), (13, 2))):
        pts = [(9, ty), (6, ty + dx - 1), (3, ty + (i % 2) * 2 - 1), (1, ty + dx + (i % 2) * 2)]
        p.line(pts, pal["mid"] if i % 2 == 0 else pal["back"], 2)
        p.line(pts, pal["acc"], 1)
        for px, py in pts[1:]:
            p.put(px, py - 1, pal["light"] if i % 2 == 0 else pal["acc2"], False)
    # sucker dots
    for px, py in ((7, 16), (6, 19), (5, 22), (4, 15), (3, 20)):
        p.put(px, py, pal["acc2"], False)


def draw_serpent(p: Painter, pal, spec, fid):
    draw_long(p, pal, spec, fid)


def draw_monster(p: Painter, pal, spec, fid):
    # huge monstrous head facing left with massive maw
    H = spec["H"]
    x0, x1 = 1, 23
    cy = 16
    top, bot = [], []
    for x in range(x0, x1 + 1):
        u = (x - x0) / float(x1 - x0)
        h = max(2.0, profile_h(u, "fat") * H)
        top.append((x, cy - h))
        bot.append((x, cy + h))
    p.poly(top + list(reversed(bot)), pal["mid"])
    p.poly(top + [(x1, cy), (x0, cy)], pal["light"])
    p.poly([(x0, cy)] + list(reversed(bot)), pal["back"])
    apply_pattern(p, pal, spec, x0, x1, cy, H)
    # dorsal spikes
    for sx in (11, 15, 19):
        p.poly([(sx, cy - H + 1), (sx + 1, cy - H - 6), (sx + 3, cy - H + 1)], pal["fin"])
        p.put(sx + 1, cy - H - 5, pal["acc"], False)
    # maw (giant open mouth)
    p.poly([(2, 17), (13, 16), (15, 20), (10, 25), (3, 24)], pal["red"])
    p.poly([(3, 18), (11, 18), (12, 20), (8, 23), (4, 22)], pal["outline"])
    # teeth top & bottom
    for tx in range(3, 13, 2):
        p.poly([(tx, 17), (tx + 1, 20), (tx + 2, 17)], pal["white"])
    for tx in range(4, 13, 2):
        p.poly([(tx, 24), (tx + 1, 21), (tx + 2, 24)], pal["white"])
    # tail
    p.poly([(x1 - 1, cy - 2), (29, cy - H * 0.8), (31, cy - H * 0.5), (28, cy), (31, cy + H * 0.5), (29, cy + H * 0.8), (x1 - 1, cy + 2)], pal["fin"])
    # eye glow
    draw_eye(p, pal, 8, 10, glow=True)
    p.put(10, 8, pal["acc2"], False)
    # horns
    p.poly([(5, cy - H + 1), (3, cy - H - 6), (8, cy - H + 1)], pal["fin"])
    p.poly([(9, cy - H + 1), (11, cy - H - 5), (13, cy - H + 1)], pal["fin"])


def render_fish(fid: str) -> Image.Image:
    pal = make_palette(fid)
    spec = FISH_SPEC[fid]
    p = Painter()
    shape = spec["shape"]
    if shape == "fish":
        draw_fish_shape(p, pal, spec, fid)
    elif shape == "round":
        draw_round(p, pal, spec, fid)
    elif shape == "long":
        draw_long(p, pal, spec, fid)
    elif shape == "serpent":
        draw_serpent(p, pal, spec, fid)
    elif shape == "ray":
        draw_ray(p, pal, spec, fid)
    elif shape == "whale":
        draw_whale(p, pal, spec, fid)
    elif shape == "squid":
        draw_squid(p, pal, spec, fid)
    elif shape == "monster":
        draw_monster(p, pal, spec, fid)
    else:
        raise ValueError(shape)
    return p.image(pal["outline"])


def generate_fish(items: list[ItemDef]) -> list[Path]:
    written: list[Path] = []
    for item in items:
        if item.kind != "fish":
            continue
        if item.id not in FISH_SPEC:
            raise KeyError(f"No art spec for fish '{item.id}'")
        written.append(save_texture(render_fish(item.id), item.id))
    return written


def make_fish_preview(items: list[ItemDef], output: Path | None = None) -> Path:
    fish = [it for it in items if it.kind == "fish"]
    cols = 6
    rows = (len(fish) + cols - 1) // cols
    tile_w, tile_h = 148, 140
    sheet = checker_backdrop(cols * tile_w, rows * tile_h, cell=8)
    draw = ImageDraw.Draw(sheet)
    name_font = _font(11)
    small_font = _font(9)
    for index, item in enumerate(fish):
        cx = (index % cols) * tile_w
        cy = (index // cols) * tile_h
        sprite = render_fish(item.id)
        # solid dark preview tile so transparency/outline are easy to judge
        draw.rectangle([cx + 6, cy + 6, cx + tile_w - 6, cy + tile_h - 6], fill=(34, 38, 46, 255))
        big = sprite.resize((96, 96), Image.NEAREST)
        sheet.alpha_composite(big, (cx + (tile_w - 96) // 2, cy + 12))
        draw.text((cx + 12, cy + 112), item.display_name or item.id, fill=(236, 240, 248, 255), font=name_font)
        draw.text((cx + 12, cy + 125), f"{item.id}  CMD {item.custom_model_data}", fill=(158, 168, 186, 255), font=small_font)
    output = output or (PREVIEW_DIR / "fish.png")
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output, "PNG")
    return output


if __name__ == "__main__":
    from common import load_items

    items = load_items()
    paths = generate_fish(items)
    preview = make_fish_preview(items)
    print(f"fish: wrote {len(paths)} textures, preview -> {preview}")
