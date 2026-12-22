"""Generate the 32x32 pixel-art textures for all PhoenixFish fishing rods.

Every rod shares one readable silhouette (curved glowing shaft, winged guard,
wrapped grip with a pommel orb, crystal finial, line + bobber) and gets its
tier identity from a hand-tuned palette. Enhanced variants add a radiant aura,
a white-hot core and extra star sparkles.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from common import (
    Canvas,
    ItemDef,
    PREVIEW_DIR,
    TEXTURES_DIR,
    TEXTURE_SIZE,
    checker_backdrop,
    item_name,
    rgba,
    save_texture,
)

# ---------------------------------------------------------------------------
# Palettes
# ---------------------------------------------------------------------------
# Keys:
#   O outline      S shaft shadow   h shaft light   H shaft bright
#   C core / accent light          w white-hot    A accent dark   B accent mid
#   Q grip outline X grip dark      Y grip mid      Z grip light
#   L line         R bobber         E bobber shadow K hook
#   G enhanced aura (semi-transparent)
COMMON = {
    "L": "#d6dce6",
    "R": "#ee5244",
    "E": "#a8322c",
    "K": "#f2f6fb",
}

TIERS: dict[str, dict[str, str]] = {
    "hardwood": {
        "O": "#302014", "S": "#6b4526", "h": "#b98048", "H": "#d49a5e", "w": "#fff0cc",
        "A": "#7a5228", "B": "#c8964e", "C": "#f2cf8a",
        "Q": "#261810", "X": "#402a18", "Y": "#5e3e22", "Z": "#8e6038", "G": "#f0c478",
        "G_alpha": "54",
    },
    "iron": {
        "O": "#22262c", "S": "#5a626e", "h": "#aab4c0", "H": "#d6dee8", "w": "#f6fbff",
        "A": "#34566e", "B": "#6a9ec4", "C": "#b4dcf4",
        "Q": "#1a1e24", "X": "#30363f", "Y": "#4c545f", "Z": "#6e7885", "G": "#8ccef5",
        "G_alpha": "54",
    },
    "gold": {
        "O": "#4a2c08", "S": "#80540c", "h": "#e0a628", "H": "#f8cc50", "w": "#fff4c4",
        "A": "#781c18", "B": "#c8362e", "C": "#fa7868",
        "Q": "#28120a", "X": "#481e10", "Y": "#6e2e18", "Z": "#964420", "G": "#ffd468",
        "G_alpha": "58",
    },
    "diamond": {
        "O": "#123c4e", "S": "#1f7e9c", "h": "#50c4de", "H": "#92e4f4", "w": "#f0ffff",
        "A": "#58801a", "B": "#a8d63c", "C": "#e2f88c",
        "Q": "#0e222c", "X": "#1c3e50", "Y": "#2e627c", "Z": "#46849e", "G": "#8cf0fa",
        "G_alpha": "58",
    },
    "netherite": {
        "O": "#1c1014", "S": "#3c2e36", "h": "#6c5660", "H": "#8e7680", "w": "#ffd9b0",
        "A": "#701e16", "B": "#ce4c28", "C": "#ffaa60",
        "Q": "#120c10", "X": "#241a20", "Y": "#38282e", "Z": "#4e3a42", "G": "#ff783c",
        "G_alpha": "54",
    },
    "ocean": {
        "O": "#08263c", "S": "#0a4c68", "h": "#1a90ac", "H": "#48c2d8", "w": "#e8ffff",
        "A": "#7e5618", "B": "#dcae44", "C": "#ffe896",
        "Q": "#081c2c", "X": "#103448", "Y": "#1c4c64", "Z": "#2a6a86", "G": "#6ee6f5",
        "G_alpha": "58",
    },
    "legendary": {
        "O": "#3e2606", "S": "#86580c", "h": "#eab02c", "H": "#ffd65c", "w": "#fff6cc",
        "A": "#6c1844", "B": "#ba3478", "C": "#f68cc4",
        "Q": "#240c1c", "X": "#421630", "Y": "#622446", "Z": "#84325e", "G": "#ffdc82",
        "G_alpha": "62",
    },
    "cosmic": {
        "O": "#1a0c32", "S": "#341862", "h": "#7a40c8", "H": "#a662f2", "w": "#fcf4ff",
        "A": "#42227c", "B": "#ffce4a", "C": "#fff6c4",
        "Q": "#120a20", "X": "#281844", "Y": "#42286a", "Z": "#603e94", "G": "#b060ff",
        "G_alpha": "64",
    },
    "copper": {
        "O": "#3e1e0c", "S": "#7a3a18", "h": "#c86c2e", "H": "#e8904a", "w": "#ffe4cc",
        "A": "#165e54", "B": "#3ea48e", "C": "#9ce6ce",
        "Q": "#22120a", "X": "#3e2212", "Y": "#5a321c", "Z": "#7c4626", "G": "#78dcbe",
        "G_alpha": "54",
    },
    "quartz": {
        "O": "#5a4c40", "S": "#96887a", "h": "#d8cec0", "H": "#f4eee4", "w": "#ffffff",
        "A": "#7c4e46", "B": "#d69684", "C": "#ffd6c8",
        "Q": "#342a22", "X": "#56483c", "Y": "#7c6a5a", "Z": "#a49280", "G": "#fff0e6",
        "G_alpha": "54",
    },
    "amethyst": {
        "O": "#26103e", "S": "#4e2480", "h": "#8c50d4", "H": "#b47ef4", "w": "#faf0ff",
        "A": "#4e426e", "B": "#968ac4", "C": "#dcd4fa",
        "Q": "#1a0c2a", "X": "#341a52", "Y": "#4e2a76", "Z": "#6c3e9a", "G": "#ce96ff",
        "G_alpha": "60",
    },
    "coral": {
        "O": "#5e2018", "S": "#a83c28", "h": "#f07450", "H": "#ff9c7c", "w": "#fff0e4",
        "A": "#186a64", "B": "#48b0a0", "C": "#a8eedc",
        "Q": "#341812", "X": "#5c2a20", "Y": "#823e30", "Z": "#aa5644", "G": "#ffaa8c",
        "G_alpha": "58",
    },
    "echo": {
        "O": "#06282c", "S": "#0a4a4c", "h": "#169e8a", "H": "#3ad0ae", "w": "#d8fff0",
        "A": "#085444", "B": "#22b07c", "C": "#8cffd4",
        "Q": "#041c20", "X": "#0a3034", "Y": "#104a48", "Z": "#186660", "G": "#50ffaa",
        "G_alpha": "60",
    },
}

# Rod item id -> (tier key, enhanced)
ROD_SPECS: dict[str, tuple[str, bool]] = {
    "hardwood_rod": ("hardwood", False),
    "iron_rod": ("iron", False),
    "gold_rod": ("gold", False),
    "diamond_rod": ("diamond", False),
    "netherite_rod": ("netherite", False),
    "ocean_rod": ("ocean", False),
    "legendary_rod": ("legendary", False),
    "cosmic_rod": ("cosmic", False),
    "enhanced_hardwood_rod": ("hardwood", True),
    "enhanced_iron_rod": ("iron", True),
    "enhanced_gold_rod": ("gold", True),
    "enhanced_diamond_rod": ("diamond", True),
    "enhanced_netherite_rod": ("netherite", True),
    "enhanced_ocean_rod": ("ocean", True),
    "enhanced_legendary_rod": ("legendary", True),
    "enhanced_cosmic_rod": ("cosmic", True),
    "copper_rod": ("copper", False),
    "quartz_rod": ("quartz", False),
    "amethyst_rod": ("amethyst", False),
    "coral_rod": ("coral", False),
    "echo_rod": ("echo", False),
}


def palette_for(tier: str) -> dict[str, tuple[int, int, int, int]]:
    raw = dict(COMMON)
    raw.update(TIERS[tier])
    palette: dict[str, tuple[int, int, int, int]] = {}
    for key, value in raw.items():
        if key == "G_alpha":
            continue
        if key == "G":
            palette[key] = rgba(value, int(raw["G_alpha"]))
        else:
            palette[key] = rgba(value)
    return palette


ANIMATION_FRAMES = 8
CORE_KEYS = ("1", "2", "3", "4", "5", "6")
TWINKLE_KEYS = ("j", "k", "l", "m")
TWINKLE_POSITIONS = [
    (25, 0), (21, 0), (17, 4), (13, 7), (9, 11), (6, 10), (2, 15), (31, 10),
]

# Per-tier animation style + base frametime (ticks per frame). Enhanced rods
# reuse the tier style with a hotter core, a breathing aura and faster playback.
TIER_ANIMATIONS: dict[str, tuple[str, int]] = {
    "hardwood": ("pulse", 3),     # warm, calm breathing glow
    "iron": ("wave", 2),          # single steel-blue glint travelling up
    "gold": ("shimmer", 2),       # fast golden double sweep
    "diamond": ("rainbow", 2),    # prismatic colour cycle along the shaft
    "netherite": ("ember", 2),    # flickering lava embers
    "ocean": ("flow", 2),         # flowing tide wave
    "legendary": ("twinwave", 2), # two golden/ruby glints chasing each other
    "cosmic": ("starfield", 2),   # twinkling starfield along the shaft
    "copper": ("ripple", 3),      # verdigris rings expanding from the grip
    "quartz": ("pulse", 3),       # soft rose-quartz sheen
    "amethyst": ("shimmer", 2),   # violet crystal sweep
    "coral": ("flow", 2),         # warm coral/lagoon wave
    "echo": ("ripple", 2),        # mint echo ripples
}


def build_canvas(enhanced: bool, cast: bool) -> Canvas:
    canvas = Canvas(TEXTURE_SIZE)

    # The designs below are authored on a 32x32 grid spanning the full canvas.
    # Instead of raster-shrinking afterwards with PIL (which drops 1px features
    # like the fishing line on some tiers), map every coordinate at draw time
    # into a centered 26x26 box (3px transparent margin, same 81% coverage as
    # vanilla items and our previous normalized look).
    def mapper(x: int, y: int) -> tuple[int, int]:
        return 3 + (x * 26) // 32, 3 + (y * 26) // 32

    def put(x: int, y: int, key: str) -> None:
        mx, my = mapper(x, y)
        canvas.put(mx, my, key)

    def get(x: int, y: int) -> str:
        mx, my = mapper(x, y)
        return canvas.get(mx, my)

    # --- curved shaft with a glowing core line (core painted as 'C'; animated
    #     segment keys are assigned after all decorations are drawn)
    shaft = [(10, 20), (13, 16), (17, 12), (21, 9), (25, 6), (28, 4)]
    written = canvas.stroke(shaft, ("H", "h", "C", "S", "O"), mapper=mapper)
    core_cells = written[2]

    # rune breaks in the core every few pixels
    for x, y in ((14, 15), (19, 11), (24, 7)):
        if get(x, y) in ("C", "w"):
            put(x, y, "A")

    # --- winged guard (perpendicular crossguard with swept tips)
    wing_a = [(9, 19), (8, 18), (7, 17), (6, 16), (5, 15), (4, 14)]
    wing_b = [(11, 21), (12, 22), (13, 23), (14, 24), (15, 25)]
    for x, y in wing_a:
        put(x, y, "C")
        put(x - 1, y, "B")
        put(x, y - 1, "B")
    for x, y in wing_b:
        put(x, y, "C")
        put(x + 1, y, "B")
        put(x, y + 1, "B")
    for x, y in wing_a:
        for ox, oy in ((0, 1), (-1, 1)):
            if get(x + ox, y + oy) == ".":
                put(x + ox, y + oy, "O")
    for x, y in wing_b:
        for ox, oy in ((1, 0), (0, 1), (1, 1)):
            if get(x + ox, y + oy) == ".":
                put(x + ox, y + oy, "O")
    # curled wing tips
    put(3, 13, "C")
    put(2, 12, "B")
    put(3, 12, "O")
    put(16, 26, "C")
    put(17, 27, "B")
    put(16, 27, "O")

    # --- wrapped grip
    handle = [(5, 26), (7, 24), (9, 22)]
    canvas.stroke(handle, ("Z", "Z", "Y", "Y", "X", "X", "Q", "O"), mapper=mapper)
    # accent binding ring (cross-section pixels of the grip)
    for y in range(20, 29):
        for x in range(0, 14):
            if get(x, y) in ("Z", "Y", "X", "Q", "O") and x + y in (28, 29):
                put(x, y, "B" if x + y == 28 else "A")

    # --- pommel orb
    orb = [
        (1, 28, "O"), (2, 27, "O"), (4, 27, "O"), (5, 28, "O"),
        (4, 29, "O"), (3, 30, "O"), (2, 29, "O"),
        (2, 28, "C"), (3, 27, "C"), (4, 28, "B"), (3, 29, "B"),
        (3, 28, "w" if enhanced else "C"), (2, 29, "A"), (4, 29, "A"),
    ]
    for x, y, key in orb:
        put(x, y, key)

    # --- crystal finial
    tip = [
        (26, 5, "O"), (27, 5, "C"), (28, 5, "B"), (29, 5, "O"),
        (26, 4, "B"), (27, 4, "C"), (28, 4, "w"), (29, 4, "B"), (30, 4, "O"),
        (27, 3, "B"), (28, 3, "w"), (29, 3, "C"), (30, 3, "B"), (26, 3, "O"), (31, 3, "O"),
        (28, 2, "C"), (29, 2, "w" if enhanced else "B"), (30, 2, "O"), (27, 2, "O"),
        (29, 1, "B"), (30, 1, "O"), (28, 1, "O"), (30, 0, "O"),
        (29, 0, "w" if enhanced else "C"),
    ]
    for x, y, key in tip:
        put(x, y, key)

    # --- static sparkles
    for x, y, key in ((22, 2, "B"), (19, 5, "B"), (16, 8, "B"), (12, 11, "B"), (8, 14, "w"), (31, 7, "w")):
        if get(x, y) == ".":
            put(x, y, key)

    # --- smoothly twinkling sparkles (palette-animated, no on/off popping)
    twinkles = TWINKLE_POSITIONS if enhanced else TWINKLE_POSITIONS[:4]
    for index, (x, y) in enumerate(twinkles):
        if get(x, y) == ".":
            put(x, y, TWINKLE_KEYS[index % len(TWINKLE_KEYS)])

    # --- enhanced star glint (brightness pulsed via the 'x' palette key)
    if enhanced:
        for x, y in ((24, 0), (23, 1), (24, 1), (25, 1), (24, 2)):
            if get(x, y) == ".":
                put(x, y, "x")

    # --- line, bobber and hook (hidden while cast)
    if not cast:
        for y in range(5, 19):
            if get(28, y) == ".":
                put(28, y, "L")
        bobber = [
            (27, 19, "O"), (28, 19, "R"), (29, 19, "E"),
            (26, 20, "O"), (27, 20, "R"), (28, 20, "w"), (29, 20, "E"), (30, 20, "O"),
            (27, 21, "R"), (28, 21, "R"), (29, 21, "E"), (30, 21, "O"),
            (26, 21, "O"), (27, 22, "O"), (28, 22, "E"), (29, 22, "O"), (28, 23, "O"),
        ]
        for x, y, key in bobber:
            put(x, y, key)
        hook = [
            (27, 23, "L"), (26, 24, "L"), (26, 25, "L"),
            (26, 26, "K"), (27, 26, "K"), (28, 26, "L"), (27, 25, "L"),
        ]
        for x, y, key in hook:
            put(x, y, key)

    if enhanced:
        canvas.add_aura("G")

    # --- assign seamless animation segment keys along the remaining shaft core
    # (core_cells are already mapped canvas coordinates)
    ordered = sorted((x - y, x, y) for x, y in core_cells)
    lo = ordered[0][0]
    hi = ordered[-1][0]
    span = max(1, hi - lo)
    for tval, x, y in ordered:
        if canvas.get(x, y) != "C":
            continue
        bucket = int((tval - lo) / span * (len(CORE_KEYS) - 1) + 0.5)
        canvas.put(x, y, CORE_KEYS[bucket])
    return canvas


def _lerp(a: tuple[int, ...], b: tuple[int, ...], t: float) -> tuple[int, int, int, int]:
    t = max(0.0, min(1.0, t))
    return (int(round(a[0] + (b[0] - a[0]) * t)),
            int(round(a[1] + (b[1] - a[1]) * t)),
            int(round(a[2] + (b[2] - a[2]) * t)),
            int(round(a[3] + (b[3] - a[3]) * t)))


def _hsv(hue: float, sat: float, val: float) -> tuple[int, int, int, int]:
    import colorsys
    r, g, b = colorsys.hsv_to_rgb(hue % 1.0, sat, val)
    return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)), 255)


def _smooth_pulse(p: float) -> float:
    return 0.5 - 0.5 * math.cos(2 * math.pi * p)


def _core_color(style: str, pal: dict[str, tuple[int, int, int, int]], t: float, p: float):
    a, b, c, w = pal["A"], pal["B"], pal["C"], pal["w"]
    if style == "pulse":
        return _lerp(b, w, 0.25 + 0.75 * _smooth_pulse(p))
    if style == "wave":
        d = (t - p) % 1.0
        d = min(d, 1.0 - d)
        k = math.exp(-(d / 0.16) ** 2)
        return _lerp(a, w, 0.28 + 0.72 * k)
    if style == "twinwave":
        k = 0.0
        for offset in (0.0, 0.5):
            d = (t - (p + offset)) % 1.0
            d = min(d, 1.0 - d)
            k = max(k, math.exp(-(d / 0.13) ** 2))
        return _lerp(a, w, 0.25 + 0.75 * k)
    if style == "shimmer":
        pos = (p * 2.0) % 1.0
        d = (t - pos) % 1.0
        d = min(d, 1.0 - d)
        k = math.exp(-(d / 0.14) ** 2)
        return _lerp(b, w, 0.30 + 0.70 * k)
    if style == "rainbow":
        return _hsv(p + t * 0.8, 0.62, 1.0)
    if style == "ember":
        k = 0.5 + 0.3 * math.sin(2 * math.pi * (2 * p + t * 4)) + 0.2 * math.sin(2 * math.pi * (3 * p - t * 5))
        return _lerp(a, c, 0.35 + 0.65 * max(0.0, min(1.0, k)))
    if style in ("flow", "ripple"):
        freq = 2.0 if style == "ripple" else 1.0
        k = 0.5 + 0.5 * math.sin(2 * math.pi * (p - t * freq))
        return _lerp(b, w, 0.22 + 0.62 * k)
    if style == "starfield":
        k = 0.5 + 0.5 * math.sin(2 * math.pi * (p + t * 2.0))
        return _lerp(b, w, 0.22 + 0.78 * k * k)
    return c


def frame_palette(tier: str, enhanced: bool, phase: int, frames: int):
    """Build the palette for one animation frame + its frametime (ticks)."""
    base = palette_for(tier)
    pal = dict(base)
    style, frametime = TIER_ANIMATIONS[tier]
    if enhanced:
        frametime = max(1, frametime - 1)
    p = phase / float(frames)

    for index, key in enumerate(CORE_KEYS):
        t = (index + 0.5) / len(CORE_KEYS)
        color = _core_color(style, base, t, p)
        if enhanced:
            color = _lerp(color, base["w"], 0.35)
        pal[key] = color

    for index, key in enumerate(TWINKLE_KEYS):
        k = 0.5 + 0.5 * math.sin(2 * math.pi * (p + index * 0.25))
        pal[key] = _lerp(base["B"], base["w"], 0.15 + 0.85 * k)

    k = 0.5 + 0.5 * math.sin(2 * math.pi * (p + 0.125))
    pal["x"] = _lerp(base["C"], base["w"], 0.35 + 0.65 * k)

    if enhanced:
        red, green, blue, alpha = base["G"]
        glow = 0.30 + 0.70 * _smooth_pulse(p)
        pal["G"] = (red, green, blue, max(20, min(255, int(round(alpha * glow)))))
    return pal, frametime


def normalize_frame(image: Image.Image, target: int = 26) -> Image.Image:
    """Fit the drawn content into a centered `target` px box (81% of the 32px
    canvas, matching vanilla's 13/16 coverage) so every frame keeps a clean
    transparent margin and never touches the texture border."""
    bbox = image.getbbox()
    if bbox is None:
        return image
    content = image.crop(bbox)
    w, h = content.size
    scale = target / float(max(w, h))
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    small = content.resize((nw, nh), Image.NEAREST)
    canvas = Image.new("RGBA", (TEXTURE_SIZE, TEXTURE_SIZE), (0, 0, 0, 0))
    canvas.alpha_composite(small, ((TEXTURE_SIZE - nw) // 2, (TEXTURE_SIZE - nh) // 2))
    return canvas


def render_rod_frame(tier: str, enhanced: bool, cast: bool, phase: int, frames: int) -> Image.Image:
    canvas = build_canvas(enhanced, cast)
    palette, _ = frame_palette(tier, enhanced, phase, frames)
    # build_canvas already maps artwork into the centered 26px box, so no
    # resampling is needed (keeps the 1px fishing line intact on every tier).
    return canvas.to_image(palette)


def render_rod(tier: str, enhanced: bool = False, cast: bool = False) -> Image.Image:
    """Representative 32x32 frame (used for previews and pack icons)."""
    return render_rod_frame(tier, enhanced, cast, phase=1, frames=ANIMATION_FRAMES)


def render_rod_strip(tier: str, enhanced: bool, cast: bool, frames: int = ANIMATION_FRAMES):
    """Vertical animation strip (32 x 32*frames) + its frametime in ticks."""
    strip = Image.new("RGBA", (TEXTURE_SIZE, TEXTURE_SIZE * frames), (0, 0, 0, 0))
    frametime = TIER_ANIMATIONS[tier][1]
    for phase in range(frames):
        palette, frametime = frame_palette(tier, enhanced, phase, frames)
        frame = build_canvas(enhanced, cast).to_image(palette)
        strip.alpha_composite(frame, (0, TEXTURE_SIZE * phase))
    return strip, frametime


def generate_rods(items: list[ItemDef]) -> list[Path]:
    written: list[Path] = []
    for item in items:
        if item.kind != "rod":
            continue
        spec = ROD_SPECS.get(item.id)
        if spec is None:
            raise KeyError(f"No palette/design mapping for rod id '{item.id}'")
        tier, enhanced = spec
        base_name = item_name(item)
        for cast, suffix in ((False, ""), (True, "_cast")):
            name = f"{base_name}{suffix}"
            meta_path = TEXTURES_DIR / f"{name}.png.mcmeta"
            strip, frametime = render_rod_strip(tier, enhanced, cast)
            written.append(save_texture(strip, name))
            meta_path.write_text(
                json.dumps(
                    {"animation": {"frametime": frametime, "interpolate": False}},
                    indent=2,
                ) + "\n",
                encoding="utf-8",
            )
            written.append(meta_path)
    return written


def _font(size: int = 11) -> ImageFont.ImageFont:
    for candidate in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            pass
    return ImageFont.load_default()


def make_rods_preview(items: list[ItemDef], output: Path | None = None) -> Path:
    rods = [it for it in items if it.kind == "rod"]
    cols = 4
    rows = (len(rods) + cols - 1) // cols
    tile_w, tile_h = 296, 172
    sheet = checker_backdrop(cols * tile_w, rows * tile_h, cell=8)
    draw = ImageDraw.Draw(sheet)
    title_font = _font(11)
    small_font = _font(10)

    for index, item in enumerate(rods):
        spec = ROD_SPECS.get(item.id)
        if spec is None:
            continue
        tier, enhanced = spec
        cx = (index % cols) * tile_w
        cy = (index // cols) * tile_h
        normal = render_rod(tier, enhanced, cast=False).resize((128, 128), Image.NEAREST)
        cast = render_rod(tier, enhanced, cast=True).resize((128, 128), Image.NEAREST)
        sheet.alpha_composite(normal, (cx + 12, cy + 8))
        sheet.alpha_composite(cast, (cx + 150, cy + 8))
        label = f"{item.id}"
        sub = f"CMD {item.custom_model_data}  |  {tier}{'  (enhanced)' if enhanced else ''}"
        draw.text((cx + 14, cy + 140), label, fill=(236, 240, 248, 255), font=title_font)
        draw.text((cx + 14, cy + 153), sub, fill=(158, 168, 186, 255), font=small_font)

    output = output or (PREVIEW_DIR / "rods.png")
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output, "PNG")
    return output


if __name__ == "__main__":
    from common import load_items

    items = load_items()
    paths = generate_rods(items)
    preview = make_rods_preview(items)
    print(f"rods: wrote {len(paths)} textures, preview -> {preview}")
