"""Generate 32x32 pixel-art icons for every PhoenixFish GUI.

All GUI buttons get a dedicated custom model data on an item-form material;
the shared model generator emits the range_dispatch overrides and the pack
stays fully optional (CMD 0 / no pack = original vanilla materials).

CMD map (must match the Java manager constants):
    50001-50008  /pf skills   points star + 7 skill icons
    50101-50108  /pf catalog  fish/rod/bait/sell + prev/next/back/unknown
    50201-50202  /pf sell     confirm + cancel tokens
    50301-50305  achievements bronze/silver/gold/diamond + locked
    50401-50403  /pf contracts active / claimable / claimed scrolls
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

from common import PREVIEW_DIR, TEXTURES_DIR, ItemDef, checker_backdrop, rgba, save_texture
from gen_fish import Painter
from gen_rods import normalize_frame, _font

SIZE = 32


def C(hex_color: str, alpha: int = 255):
    return rgba(hex_color, alpha)


# ─── shared helpers ──────────────────────────────────────────────────────────
def _star_poly(cx: float, cy: float, outer: float, inner: float, points: int = 5, rot: float = -math.pi / 2):
    pts = []
    for i in range(points * 2):
        r = outer if i % 2 == 0 else inner
        a = rot + i * math.pi / points
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def _ring(p: Painter, cx: float, cy: float, radius: float, thickness: float, color, body: bool = True):
    for y in range(SIZE):
        for x in range(SIZE):
            d = math.hypot(x - cx, y - cy)
            if radius - thickness / 2 <= d <= radius + thickness / 2:
                p.put(x, y, color, body)


def _sparkle(p: Painter, cx: int, cy: int, color, body: bool = False):
    p.put(cx, cy, color, body)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        p.put(cx + dx, cy + dy, color, body)


def _mini_fish(p: Painter, x: float, y: float, flip: bool, main, light, belly, fin, outline):
    # body
    p.ellipse([x, y, x + 15, y + 10], main)
    p.ellipse([x + 2, y + 3, x + 12, y + 9], belly)
    p.ellipse([x + 3, y + 1, x + 11, y + 5], light)
    # tail / fins
    if not flip:
        p.poly([(x + 13, y + 5), (x + 19, y + 1), (x + 18, y + 5), (x + 19, y + 9), (x + 13, y + 5)], fin)
        p.poly([(x + 5, y), (x + 9, y - 3), (x + 11, y + 1)], fin)
        p.put(int(x + 4), int(y + 4), outline, False)
        p.put(int(x + 5), int(y + 4), C("#ffffff"), False)
        p.put(int(x + 4), int(y + 5), outline, False)
    else:
        p.poly([(x + 2, y + 5), (x - 4, y + 1), (x - 3, y + 5), (x - 4, y + 9), (x + 2, y + 5)], fin)
        p.poly([(x + 10, y), (x + 6, y - 3), (x + 4, y + 1)], fin)
        p.put(int(x + 11), int(y + 4), outline, False)
        p.put(int(x + 12), int(y + 4), C("#ffffff"), False)
        p.put(int(x + 11), int(y + 5), outline, False)


# ─── icons ───────────────────────────────────────────────────────────────────
def draw_skill_points(p: Painter):
    outline = C("#2a1650")
    deep = C("#5a2eb0")
    mid = C("#8a52e8")
    light = C("#c29cff")
    gold = C("#f0c040")
    gold_l = C("#fff0a0")
    cyan = C("#58e0f0")
    # main star
    star = _star_poly(16, 17, 13.5, 5.8)
    p.poly(star, deep)
    p.poly(_star_poly(16, 16.5, 10.5, 4.6), mid)
    p.poly(_star_poly(16, 16, 7.0, 3.0), gold)
    p.ellipse([12, 12, 19, 19], gold_l)
    p.ellipse([13.5, 13.5, 17.5, 17.5], cyan)
    p.put(14, 14, C("#ffffff"), False)
    # edge highlights
    for x, y in ((7, 8), (8, 7), (22, 9), (23, 10)):
        p.put(x, y, light, False)
    # sparkles
    _sparkle(p, 4, 5, gold_l)
    _sparkle(p, 27, 6, gold)
    _sparkle(p, 26, 26, gold_l)
    _sparkle(p, 5, 26, cyan)
    return p.image(outline)


def draw_skill_fast(p: Painter):
    outline = C("#0e2434")
    wing_dark = C("#2a9cc4")
    wing = C("#58d8f0")
    wing_l = C("#c8f8ff")
    steel = C("#9ab0c2")
    silver = C("#dce8f2")
    silver_l = C("#ffffff")
    gold = C("#f0c040")
    gold_l = C("#fff0a0")
    cyan = C("#4ce0f0")
    # left wing feathers
    p.poly([(18, 11), (8, 4), (4, 6), (12, 11)], wing_dark)
    p.poly([(17, 12), (5, 9), (2, 12), (13, 14)], wing)
    p.poly([(17, 14), (6, 15), (4, 19), (15, 17)], wing_dark)
    p.poly([(18, 12), (10, 8), (6, 9), (14, 12)], wing_l)
    p.poly([(17, 14), (9, 13), (6, 14), (14, 15)], wing_l)
    # speed streaks (left-bottom)
    for x0, y0, x1, y1, c in (
        (3, 22, 10, 22, cyan), (5, 25, 12, 25, wing_l), (7, 28, 13, 28, wing),
    ):
        p.line([(x0, y0), (x1, y1)], c, 2)
    # hook shank + bend
    hook = [(21, 5), (21, 16), (19, 22), (15, 25), (11, 24), (9, 20), (10, 17)]
    p.line(hook, steel, 4)
    p.line([(x - 0.5, y - 1) for x, y in hook], silver, 2)
    p.line([(20, 6), (20, 16), (18, 21)], silver_l, 1)
    # barb / bait point
    p.poly([(8, 18), (12, 17), (10, 22)], gold)
    p.put(10, 18, gold_l, False)
    # top eye ring
    p.ellipse([19, 2, 24, 7], gold)
    p.put(21, 4, C("#fffbe0"), False)
    _sparkle(p, 27, 12, gold_l)
    _sparkle(p, 6, 13, cyan)
    return p.image(outline)


def draw_skill_hunter(p: Painter):
    outline = C("#301408")
    ret_mid = C("#e86440")
    ret_light = C("#ffb06a")
    gold = C("#f0c040")
    gold_l = C("#fff0a0")
    steel = C("#c8d4de")
    steel_l = C("#ffffff")
    wood = C("#8a5a2a")
    wood_l = C("#c88a4a")
    red = C("#e8403a")
    # target reticle rings
    _ring(p, 16, 16, 12.0, 2.0, ret_mid)
    _ring(p, 16, 16, 8.0, 1.5, ret_light)
    # cross ticks
    for x, y in ((16, 2), (16, 3), (16, 28), (16, 29), (2, 16), (3, 16), (28, 16), (29, 16)):
        p.put(x, y, gold, True)
    # diagonal harpoon shaft
    p.line([(6, 27), (25, 8)], wood, 4)
    p.line([(7, 26), (24, 9)], wood_l, 1)
    # spear head
    p.poly([(21, 5), (29, 3), (27, 11), (24, 9)], steel)
    p.line([(23, 7), (27, 5)], steel_l, 1)
    # bindings
    p.line([(18, 13), (22, 17)], gold, 3)
    p.put(19, 14, gold_l, False)
    # center gem / hit marker
    p.ellipse([13, 13, 20, 20], red)
    p.ellipse([15, 14, 18, 17], gold_l)
    # sparkles
    _sparkle(p, 5, 6, ret_light)
    _sparkle(p, 27, 24, gold)
    return p.image(outline)


def draw_skill_double(p: Painter):
    outline = C("#0c2030")
    # inner shadow bands
    shade = C("#102030")
    # fish 1 (blue, upper-left, facing right)
    _mini_fish(p, 5, 6, False, C("#2e8ad8"), C("#7ad0ff"), C("#d8f4ff"), C("#1e5a94"), shade)
    # fish 2 (gold, lower-right, facing left)
    _mini_fish(p, 16, 19, True, C("#e8a02e"), C("#ffd870"), C("#fff4c0"), C("#c06a1e"), C("#3a1c08"))
    # bubbles / sparkles
    for x, y, c in ((2, 10, C("#a8ecff")), (2, 13, C("#58c8f0")), (29, 20, C("#fff0a0")), (29, 23, C("#f0c040"))):
        p.put(x, y, c, False)
    _sparkle(p, 15, 5, C("#fff8d0"))
    _sparkle(p, 6, 23, C("#ffd870"))
    return p.image(outline)


def draw_skill_bait(p: Painter):
    outline = C("#2a1808")
    hook_dark = C("#8a9eb2")
    hook = C("#d8e6f2")
    hook_l = C("#ffffff")
    worm_dark = C("#c06a1e")
    worm = C("#f0a030")
    worm_l = C("#ffe078")
    worm_hi = C("#fff8d0")
    green = C("#48d078")
    green_l = C("#a8f8b0")
    gold_l = C("#fff0a0")
    # silver hook (right side, J curve)
    hook_pts = [(25, 5), (25, 18), (23, 23), (19, 26), (15, 25), (13, 22), (14, 19)]
    p.line(hook_pts, hook_dark, 4)
    p.line([(x - 0.5, y - 1) for x, y in hook_pts], hook, 2)
    p.put(24, 5, hook_l, False)
    p.line([(24, 6), (24, 17)], hook_l, 1)
    # glowing golden worm, curling across the hook
    worm_pts = [(5, 24), (8, 18), (13, 16), (18, 18), (22, 14), (21, 9), (17, 8)]
    p.line(worm_pts, worm_dark, 7)
    p.line(worm_pts, worm, 5)
    p.line([(x, y - 1) for x, y in worm_pts], worm_l, 2)
    for x, y in ((7, 21), (12, 17), (17, 18), (21, 13)):
        p.line([(x, y), (x + 1, y + 1)], worm_dark, 1)
    p.put(6, 22, worm_hi, False)
    p.put(8, 18, worm_hi, False)
    p.put(13, 15, worm_hi, False)
    p.put(20, 11, worm_hi, False)
    # clover leaf / lucky spark
    p.ellipse([2, 4, 7, 9], green)
    p.ellipse([7, 4, 12, 9], green_l)
    p.ellipse([4, 8, 9, 13], green_l)
    p.ellipse([8, 8, 13, 13], green)
    p.put(7, 9, C("#1e6a3a"), False)
    _sparkle(p, 14, 4, gold_l)
    _sparkle(p, 28, 12, gold_l)
    _sparkle(p, 28, 26, green_l)
    return p.image(outline)


def draw_skill_big(p: Painter):
    outline = C("#0a1a30")
    deep = C("#1a4a7a")
    mid = C("#2e78b8")
    light = C("#62b8e8")
    pale = C("#c8ecff")
    belly = C("#f0fbff")
    gold = C("#f0c040")
    gold_l = C("#fff0a0")
    # tail
    p.poly([(25, 16), (30, 10), (30, 22), (25, 19)], mid)
    p.poly([(26, 16), (29, 13), (29, 19)], light)
    # dorsal fin
    p.poly([(10, 10), (13, 4), (19, 9)], deep)
    p.poly([(12, 9), (14, 6), (17, 9)], light)
    # body
    p.ellipse([2, 8, 28, 26], mid)
    p.ellipse([4, 13, 25, 25], belly)
    p.ellipse([4, 9, 23, 19], light)
    p.ellipse([4, 8, 18, 15], deep)
    # scales / markings
    for x, y in ((10, 15), (15, 14), (20, 16), (12, 20), (18, 21)):
        p.put(x, y, mid, False)
    # eye
    p.ellipse([5, 13, 11, 19], C("#ffffff"))
    p.ellipse([7, 15, 10, 18], C("#102030"))
    p.put(6, 14, C("#ffffff"), False)
    # crown
    p.poly([(10, 9), (9, 3), (13, 6), (16, 2), (19, 6), (23, 3), (22, 9)], gold)
    p.line([(11, 8), (14, 5), (18, 5), (21, 8)], gold_l, 1)
    p.put(16, 5, C("#ff5a5a"), False)
    # gold belly stripes / fin highlights
    p.line([(15, 22), (21, 22)], gold, 1)
    _sparkle(p, 3, 5, gold_l)
    _sparkle(p, 28, 6, gold)
    _sparkle(p, 27, 28, light)
    return p.image(outline)


def draw_skill_lucky(p: Painter):
    outline = C("#0e3a1e")
    dark = C("#1e7a3e")
    mid = C("#3ec864")
    light = C("#7ae88e")
    pale = C("#c8ffd0")
    gold = C("#f0c040")
    gold_l = C("#fff4b0")
    white = C("#ffffff")
    # four leaves as overlapping circles/hearts
    leaves = [
        ([4, 4, 15, 15], dark, mid, [5, 5, 12, 12], light),
        ([16, 4, 27, 15], dark, mid, [19, 5, 26, 12], light),
        ([4, 15, 15, 26], dark, mid, [5, 18, 12, 25], light),
        ([16, 15, 27, 26], dark, mid, [19, 18, 26, 25], light),
    ]
    for outer_box, outer_c, inner_c, inner_box, inner_light in leaves:
        p.ellipse(outer_box, outer_c)
    for outer_box, outer_c, inner_c, inner_box, inner_light in leaves:
        p.ellipse([outer_box[0] + 2, outer_box[1] + 2, outer_box[2] - 1, outer_box[3] - 1], inner_c)
        p.ellipse(inner_box, inner_light)
        # vein
        cx = (outer_box[0] + outer_box[2]) // 2
        cy = (outer_box[1] + outer_box[3]) // 2
        p.line([(cx, cy), (15.5, 15.5)], dark, 1)
    # stem
    p.line([(15, 24), (17, 30), (21, 29)], dark, 2)
    p.line([(15, 24), (17, 29)], mid, 1)
    # center gem + sparkles
    p.ellipse([13, 13, 18, 18], gold)
    p.put(14, 14, gold_l, False)
    _sparkle(p, 3, 17, gold_l)
    _sparkle(p, 28, 17, gold)
    _sparkle(p, 13, 3, white)
    _sparkle(p, 27, 27, pale)
    # tiny rainbow accents
    for x, y, c in ((3, 9, C("#ff6a6a")), (28, 9, C("#6ab8ff")), (3, 25, C("#b07aff")), (28, 25, C("#ffd04a"))):
        p.put(x, y, c, False)
    return p.image(outline)


def draw_skill_stamina(p: Painter):
    outline = C("#321008")
    gold_d = C("#b87a1a")
    gold = C("#f0c040")
    gold_l = C("#fff0a0")
    red_d = C("#a8242c")
    red = C("#e8483c")
    red_l = C("#ff8a78")
    white = C("#fff6f0")
    teal = C("#58e0c8")
    # gold outer heart (armored rim)
    p.ellipse([1, 4, 15, 18], gold_d)
    p.ellipse([17, 4, 31, 18], gold_d)
    p.poly([(2, 13), (16, 29), (30, 13), (26, 10), (16, 14), (6, 10)], gold_d)
    p.ellipse([3, 6, 14, 17], gold)
    p.ellipse([18, 6, 29, 17], gold)
    p.poly([(4, 13), (16, 27), (28, 13), (25, 11), (16, 15), (7, 11)], gold)
    # inner red heart
    p.ellipse([5, 8, 15, 18], red_d)
    p.ellipse([17, 8, 27, 18], red_d)
    p.poly([(6, 15), (16, 26), (26, 15), (23, 13), (16, 17), (9, 13)], red_d)
    p.ellipse([6, 9, 14, 17], red)
    p.ellipse([18, 9, 26, 17], red)
    p.poly([(7, 15), (16, 25), (25, 15), (23, 14), (16, 17), (9, 14)], red)
    # highlights
    p.ellipse([7, 10, 11, 14], red_l)
    p.put(8, 11, white, False)
    p.put(9, 10, white, False)
    p.ellipse([19, 10, 22, 13], red_l)
    # heartbeat pulse line
    pulse = [(8, 18), (12, 18), (14, 14), (16, 21), (18, 16), (20, 18), (24, 18)]
    p.line(pulse, gold_l, 1)
    # sparkles
    _sparkle(p, 4, 4, gold_l)
    _sparkle(p, 28, 5, white)
    _sparkle(p, 28, 25, teal)
    return p.image(outline)


# ─── registry ────────────────────────────────────────────────────────────────
SKILL_ICONS: list[tuple[ItemDef, callable]] = [
    (ItemDef("gui_skill_points", "skill", "NETHER_STAR", 50001, "Skill Points"), draw_skill_points),
    (ItemDef("gui_skill_fast", "skill", "GOLDEN_BOOTS", 50002, "Fast Catcher"), draw_skill_fast),
    (ItemDef("gui_skill_hunter", "skill", "GOLDEN_SWORD", 50003, "Master Hunter"), draw_skill_hunter),
    (ItemDef("gui_skill_double", "skill", "TRIPWIRE_HOOK", 50004, "Double Catch"), draw_skill_double),
    (ItemDef("gui_skill_bait", "skill", "GOLDEN_CARROT", 50005, "Lucky Bait"), draw_skill_bait),
    (ItemDef("gui_skill_big", "skill", "HEART_OF_THE_SEA", 50006, "Big Catch"), draw_skill_big),
    (ItemDef("gui_skill_lucky", "skill", "GHAST_TEAR", 50007, "Lucky Cast"), draw_skill_lucky),
    (ItemDef("gui_skill_stamina", "skill", "GOLDEN_APPLE", 50008, "Stamina"), draw_skill_stamina),
]


def skill_items() -> list[ItemDef]:
    return [item for item, _ in SKILL_ICONS]


# ─── Catalog / Sell / Achievement / Contract icons ────────────────────────────
def draw_catalog_fish(p: Painter):
    outline = C("#0c2c48")
    deep = C("#1e5aa0")
    mid = C("#3a9ae0")
    light = C("#82d8ff")
    belly = C("#e8fbff")
    gold = C("#f0b83a")
    gold_l = C("#ffe280")
    white = C("#ffffff")
    # tail (gold-orange accent)
    p.poly([(23, 15), (30, 8), (27, 15), (30, 23), (23, 19)], gold)
    p.poly([(24, 16), (28, 12), (27, 18)], gold_l)
    # dorsal + belly fins
    p.poly([(9, 10), (13, 3), (18, 9)], gold)
    p.poly([(11, 10), (13, 6), (16, 9)], gold_l)
    p.poly([(11, 23), (15, 28), (18, 23)], gold)
    # body
    p.ellipse([3, 8, 25, 24], mid)
    p.ellipse([4, 14, 23, 24], belly)
    p.ellipse([5, 9, 20, 17], light)
    p.ellipse([5, 9, 17, 13], deep)
    # scales / markings
    for x, y in ((11, 15), (15, 14), (19, 16), (12, 19), (17, 20), (9, 18)):
        p.put(x, y, mid, False)
    # eye
    p.ellipse([6, 12, 12, 18], white)
    p.ellipse([8, 14, 11, 17], C("#102030"))
    p.put(7, 13, white, False)
    # bubbles + sparkles + smile
    for x, y, c in ((2, 6, light), (3, 9, light), (27, 5, gold_l), (4, 26, light), (29, 26, gold)):
        p.put(x, y, c, False)
    _sparkle(p, 14, 26, gold_l)
    return p.image(outline)


def draw_catalog_rod(p: Painter):
    outline = C("#0c2438")
    water = C("#2a7ab0")
    ripple = C("#6ad8ff")
    wood_d = C("#7a4a22")
    wood = C("#b87a3e")
    wood_l = C("#e8b46a")
    wood_h = C("#ffdf9c")
    gold = C("#f0c040")
    gold_l = C("#fff0a0")
    steel = C("#a8bccc")
    silver = C("#e8f2fa")
    white = C("#ffffff")
    red = C("#e8483c")
    red_d = C("#a82c26")
    # water ripples at the bottom
    p.line([(4, 27), (11, 26), (18, 27), (28, 26)], water, 2)
    p.line([(7, 29), (14, 28), (20, 29)], ripple, 1)
    # rod shaft diagonal
    p.line([(5, 25), (24, 6)], wood_d, 5)
    p.line([(5, 24), (23, 6)], wood, 3)
    p.line([(6, 23), (22, 7)], wood_l, 1)
    p.line([(8, 21), (20, 9)], wood_h, 1)
    # grip wrap
    p.line([(5, 25), (9, 21)], C("#4a2a14"), 5)
    p.line([(6, 25), (10, 21)], C("#2a160c"), 1)
    p.put(7, 23, gold, False)
    p.put(8, 22, gold_l, False)
    # reel
    p.ellipse([11, 18, 17, 24], gold)
    p.ellipse([12, 19, 16, 23], gold_l)
    p.put(13, 20, white, False)
    # line + bobber
    p.line([(25, 6), (27, 10), (27, 17)], silver, 2)
    p.line([(27, 17), (27, 21)], steel, 1)
    p.ellipse([24, 12, 29, 18], red_d)
    p.ellipse([25, 13, 28, 17], red)
    p.line([(25, 15), (28, 15)], white, 1)
    p.put(26, 14, white, False)
    # sparkle at tip
    _sparkle(p, 24, 5, gold_l)
    _sparkle(p, 29, 8, gold)
    return p.image(outline)


def draw_catalog_bait(p: Painter):
    outline = C("#2a1808")
    hook_d = C("#8a9eb2")
    hook = C("#d8e6f2")
    hook_l = C("#ffffff")
    pink_d = C("#b83e5a")
    pink = C("#f06a86")
    pink_l = C("#ffb0c0")
    pink_hi = C("#fff0f4")
    cyan = C("#58e0f0")
    cyan_l = C("#c8f8ff")
    gold_l = C("#fff0a0")
    # silver hook (J curve on right)
    hook_pts = [(24, 5), (24, 18), (22, 23), (18, 26), (14, 25), (12, 22), (13, 19)]
    p.line(hook_pts, hook_d, 4)
    p.line([(x - 0.5, y - 1) for x, y in hook_pts], hook, 2)
    p.put(23, 5, hook_l, False)
    p.line([(23, 6), (23, 17)], hook_l, 1)
    # pink worm wiggling across bottom-left
    worm_pts = [(4, 20), (8, 15), (13, 17), (17, 21), (21, 18)]
    p.line(worm_pts, pink_d, 6)
    p.line(worm_pts, pink, 4)
    p.line([(x, y - 1) for x, y in worm_pts], pink_l, 2)
    for x, y in ((6, 19), (11, 16), (15, 20), (19, 20)):
        p.line([(x, y), (x + 1, y + 1)], pink_d, 1)
    p.put(5, 18, pink_hi, False)
    p.put(9, 15, pink_hi, False)
    p.put(14, 18, pink_hi, False)
    # bubbles/sparkles
    for x, y, c in ((3, 7, cyan), (2, 11, cyan_l), (7, 4, cyan_l), (28, 12, cyan), (28, 25, gold_l)):
        p.put(x, y, c, False)
    _sparkle(p, 15, 6, gold_l)
    return p.image(outline)


def draw_catalog_sell(p: Painter):
    outline = C("#3a2408")
    gold_d = C("#9a6a14")
    gold = C("#e8b83a")
    gold_l = C("#ffe47a")
    gold_hi = C("#fff8c8")
    white = C("#ffffff")
    dark = C("#2a4a5a")
    # stacked coin behind
    p.ellipse([7, 5, 27, 22], gold_d)
    p.ellipse([8, 6, 26, 21], gold)
    # front coin
    p.ellipse([4, 9, 28, 29], gold_d)
    p.ellipse([5, 10, 27, 28], gold)
    p.ellipse([7, 12, 25, 26], gold_l)
    p.ellipse([8, 13, 24, 25], gold)
    # fish emblem in the center
    p.ellipse([10, 15, 21, 23], dark)
    p.poly([(20, 19), (24, 15), (24, 23)], dark)
    p.put(12, 17, white, False)
    p.put(13, 17, white, False)
    p.put(12, 18, C("#102030"), False)
    # shine & sparkles
    p.ellipse([8, 12, 12, 16], gold_hi)
    p.put(9, 13, white, False)
    _sparkle(p, 26, 7, gold_hi)
    _sparkle(p, 3, 24, gold_l)
    _sparkle(p, 24, 29, gold_l)
    return p.image(outline)


def draw_nav_arrow(p: Painter, direction: str):
    # circular medallion with chunky arrow
    if direction == "back":
        outline = C("#2a1408")
        rim_d, rim, rim_l = C("#9a4a18"), C("#f0a03a"), C("#ffe0a0")
        disc, disc_l, arrow_c, arrow_hi = C("#6a2e7a"), C("#a05ad0"), C("#ffe47a"), C("#fffbe0")
    else:
        outline = C("#0a2038")
        rim_d, rim, rim_l = C("#1e6a8a"), C("#4ac8d8"), C("#b8f8ff")
        disc, disc_l, arrow_c, arrow_hi = C("#163e6a"), C("#2a6aa8"), C("#ffe47a"), C("#fffbe0")
    p.ellipse([2, 2, 30, 30], rim_d)
    p.ellipse([3, 3, 29, 29], rim)
    p.ellipse([4, 4, 28, 28], rim_l)
    p.ellipse([5, 5, 27, 27], disc)
    p.ellipse([6, 6, 26, 26], disc_l)
    p.ellipse([8, 8, 24, 24], disc)
    if direction == "prev":
        p.poly([(7, 16), (15, 8), (15, 12), (25, 12), (25, 20), (15, 20), (15, 24)], arrow_c)
        p.line([(11, 16), (17, 11)], arrow_hi, 1)
        p.line([(17, 12), (24, 12)], arrow_hi, 1)
    elif direction == "next":
        p.poly([(25, 16), (17, 8), (17, 12), (7, 12), (7, 20), (17, 20), (17, 24)], arrow_c)
        p.line([(21, 16), (15, 11)], arrow_hi, 1)
        p.line([(15, 12), (8, 12)], arrow_hi, 1)
    else:
        # curved return arrow (back)
        arc = [(23, 10), (18, 7), (12, 8), (8, 12), (7, 17), (9, 21), (13, 23)]
        p.line(arc, arrow_c, 3)
        p.poly([(5, 17), (11, 13), (12, 20)], arrow_c)
        p.line([(20, 8), (15, 8), (10, 11)], arrow_hi, 1)
    _sparkle(p, 26, 6, arrow_hi)
    return p.image(outline)


def draw_catalog_unknown(p: Painter):
    outline = C("#2a2014")
    parch_d = C("#a88a54")
    parch = C("#e8d29a")
    parch_l = C("#fff0c0")
    fold = C("#c8b078")
    purple_d = C("#3a1e70")
    purple = C("#7a4ad0")
    purple_l = C("#b89cff")
    gold_l = C("#fff0a0")
    # parchment sheet with folded corner
    p.poly([(5, 3), (23, 3), (28, 8), (28, 29), (5, 29)], parch_d)
    p.poly([(6, 4), (22, 4), (26, 8), (26, 27), (6, 27)], parch)
    p.poly([(7, 5), (21, 5), (24, 8), (7, 8)], parch_l)
    p.poly([(22, 4), (26, 8), (22, 8)], fold)
    p.line([(22, 5), (25, 8)], parch_d, 1)
    # faint text lines
    for y, x1 in ((11, 21), (13, 18), (15, 21), (24, 19)):
        p.line([(8, y), (x1, y)], parch_d, 1)
    # big purple question mark
    p.poly([(11, 11), (19, 11), (21, 13), (21, 16), (17, 19), (17, 22), (13, 22), (13, 18), (17, 16), (17, 14), (11, 14)], purple_d)
    p.poly([(12, 11), (19, 11), (20, 13), (20, 15), (17, 18), (16, 21), (14, 21), (14, 18), (18, 15), (18, 14), (12, 14)], purple)
    p.put(15, 11, purple_l, False)
    p.put(14, 12, purple_l, False)
    p.ellipse([14, 24, 17, 27], purple_d)
    p.ellipse([15, 25, 16, 26], purple_l)
    _sparkle(p, 24, 12, gold_l)
    _sparkle(p, 9, 22, purple_l)
    return p.image(outline)


def draw_sell_confirm(p: Painter):
    outline = C("#0a2a1e")
    gem_d = C("#1a6a4a")
    gem = C("#2ecc71")
    gem_l = C("#8affb8")
    gem_hi = C("#e0fff0")
    gold_d = C("#9a6a14")
    gold = C("#f0c040")
    gold_l = C("#fff0a0")
    white = C("#ffffff")
    # gold rim disc
    p.ellipse([2, 2, 30, 30], gold_d)
    p.ellipse([3, 3, 29, 29], gold)
    p.ellipse([5, 5, 27, 27], gem_d)
    p.ellipse([6, 6, 26, 26], gem)
    p.ellipse([8, 8, 22, 20], gem_l)
    # check mark
    p.line([(9, 17), (14, 22), (23, 10)], white, 4)
    p.line([(10, 17), (14, 21), (22, 10)], gem_hi, 1)
    # sparkles
    _sparkle(p, 25, 7, gold_l)
    _sparkle(p, 6, 25, gem_hi)
    _sparkle(p, 26, 25, gold_l)
    return p.image(outline)


def draw_sell_cancel(p: Painter):
    outline = C("#321008")
    gold_d = C("#8a5a14")
    gold = C("#d89a2e")
    gold_l = C("#ffe07a")
    red_d = C("#7a1a20")
    red = C("#d83a3a")
    red_l = C("#ff8a78")
    white = C("#ffffff")
    # rim
    p.ellipse([2, 2, 30, 30], gold_d)
    p.ellipse([3, 3, 29, 29], gold)
    p.ellipse([5, 5, 27, 27], red_d)
    p.ellipse([6, 6, 26, 26], red)
    p.ellipse([8, 8, 21, 19], red_l)
    # x mark
    p.line([(10, 10), (23, 23)], white, 4)
    p.line([(23, 10), (10, 23)], white, 4)
    p.line([(10, 10), (23, 23)], C("#ffe0d8"), 1)
    _sparkle(p, 26, 7, gold_l)
    _sparkle(p, 7, 25, red_l)
    return p.image(outline)


def _draw_medal(p: Painter, tier: str, locked: bool = False):
    if locked:
        outline = C("#1c2028")
        r_d, r_m, r_l = C("#3a404a"), C("#5a6470"), C("#8a94a0")
        d_d, d_m, d_l, acc = C("#4a525e"), C("#8a94a0"), C("#c8d0d8"), C("#e8eef4")
    else:
        palettes = {
            "bronze": ("#3a1c0a", "#6a1c1c", "#c8343a", "#e86a6a", "#7a4a22", "#c07a3a", "#e8b070", "#fff0d0"),
            "silver": ("#1c2630", "#5a1e2a", "#c83a52", "#ff8a9c", "#6a7682", "#b8c4d0", "#eef4fa", "#ffffff"),
            "gold":   ("#3a2408", "#6a3a10", "#d8902e", "#ffd070", "#8a5a14", "#f0c040", "#fff0a0", "#fffbe0"),
            "diamond":("#0a2838", "#1e4a6a", "#3aa0d8", "#8ae0ff", "#1e6a8a", "#58d8ff", "#c8f8ff", "#ffffff"),
        }
        vals = palettes.get(tier.lower(), palettes["gold"])
        outline = C(vals[0])
        r_d, r_m, r_l = C(vals[1]), C(vals[2]), C(vals[3])
        d_d, d_m, d_l, acc = C(vals[4]), C(vals[5]), C(vals[6]), C(vals[7])
    # ribbon tails
    p.poly([(8, 2), (14, 2), (16, 12), (10, 10)], r_m)
    p.poly([(18, 2), (24, 2), (22, 10), (16, 12)], r_l)
    p.line([(10, 3), (12, 9)], r_d, 1)
    p.line([(22, 3), (20, 9)], r_d, 1)
    # ribbon knot
    p.poly([(13, 10), (19, 10), (22, 15), (10, 15)], r_d)
    p.poly([(14, 10), (18, 10), (20, 14), (12, 14)], r_m)
    # medal disc
    p.ellipse([5, 12, 27, 31], d_d)
    p.ellipse([6, 13, 26, 30], d_m)
    p.ellipse([8, 15, 24, 28], d_l)
    p.ellipse([9, 16, 23, 27], d_m)
    if locked:
        _ring(p, 16, 19, 4.5, 2.0, d_d)
        p.ellipse([11, 19, 21, 28], C("#3a424e"))
        p.ellipse([12, 20, 20, 27], C("#5a6470"))
        p.put(16, 23, C("#1c2028"), False)
        p.put(16, 24, C("#1c2028"), False)
        p.put(15, 24, C("#1c2028"), False)
        p.put(17, 24, C("#1c2028"), False)
    else:
        star = _star_poly(16, 22, 6.0, 2.6)
        p.poly(star, d_d)
        p.poly(_star_poly(16, 21.5, 4.5, 2.0), acc)
        p.put(15, 20, C("#ffffff"), False)
        _sparkle(p, 25, 14, acc)
        _sparkle(p, 6, 16, acc)
    return p.image(outline)


def draw_ach_bronze(p: Painter):
    return _draw_medal(p, "bronze")


def draw_ach_silver(p: Painter):
    return _draw_medal(p, "silver")


def draw_ach_gold(p: Painter):
    return _draw_medal(p, "gold")


def draw_ach_diamond(p: Painter):
    return _draw_medal(p, "diamond")


def draw_ach_locked(p: Painter):
    return _draw_medal(p, "locked", locked=True)


def _draw_scroll(p: Painter, state: str):
    # parchment scroll with wooden rollers (state = active / claimable / claimed)
    outline = C("#2a1c0a")
    wood_d = C("#5a3618")
    wood = C("#9a6430")
    wood_l = C("#d8a058")
    parch_d = C("#b0905a")
    parch = C("#ead8a8")
    parch_l = C("#fff2cc")
    line_c = C("#9a7c4a")
    if state == "active":
        seal_d, seal, seal_l = C("#123a6a"), C("#2a8ad8"), C("#8ad8ff")
        glow1, glow2 = C("#8ad8ff"), C("#e8f8ff")
    elif state == "claimable":
        seal_d, seal, seal_l = C("#145a2e"), C("#2ecc71"), C("#a8ffc8")
        glow1, glow2 = C("#fff0a0"), C("#ffffff")
    else:
        seal_d, seal, seal_l = C("#8a5a14"), C("#d8b04a"), C("#fff0b0")
        glow1, glow2 = C("#ffe47a"), C("#fffbe0")
        parch_d, parch, parch_l = C("#8a7850"), C("#c8b888"), C("#e0d0a0")
    # top and bottom rollers
    p.line([(5, 5), (27, 5)], wood_d, 4)
    p.line([(5, 4), (27, 4)], wood_l, 1)
    p.ellipse([3, 2, 7, 8], wood_d)
    p.ellipse([25, 2, 29, 8], wood_d)
    p.ellipse([4, 3, 6, 7], wood)
    p.ellipse([26, 3, 28, 7], wood)
    p.line([(5, 27), (27, 27)], wood_d, 4)
    p.line([(5, 26), (27, 26)], wood, 1)
    p.ellipse([3, 24, 7, 30], wood_d)
    p.ellipse([25, 24, 29, 30], wood_d)
    p.ellipse([4, 25, 6, 29], wood_l)
    p.ellipse([26, 25, 28, 29], wood_l)
    # parchment body
    p.poly([(6, 7), (26, 7), (26, 25), (6, 25)], parch_d)
    p.poly([(7, 8), (25, 8), (25, 24), (7, 24)], parch)
    p.poly([(8, 8), (20, 8), (8, 20)], parch_l)
    # text lines
    for y, x1 in ((10, 22), (12, 19), (14, 22)):
        p.line([(9, y), (x1, y)], line_c, 1)
    # seal / crest in the lower-right area
    cx, cy = 18.5, 19.5
    p.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], seal_d)
    p.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], seal)
    p.ellipse([cx - 2.5, cy - 2.5, cx + 1.5, cy + 1.5], seal_l)
    if state == "active":
        # clock hands
        p.line([(cx - 0.5, cy - 2.5), (cx - 0.5, cy + 0.5)], seal_d, 1)
        p.line([(cx - 0.5, cy + 0.5), (cx + 2.0, cy + 1.5)], seal_d, 1)
    else:
        # check mark
        p.line([(cx - 2.5, cy), (cx - 0.5, cy + 2), (cx + 3.0, cy - 2.5)], glow2, 2)
    if state == "claimable":
        _sparkle(p, 4, 12, glow2)
        _sparkle(p, 28, 16, glow1)
        _sparkle(p, 21, 4, glow2)
        _sparkle(p, 6, 24, glow1)
    elif state == "active":
        _sparkle(p, 27, 5, glow1)
        _sparkle(p, 4, 22, glow1)
    else:
        _sparkle(p, 27, 6, glow2)
    return p.image(outline)


def draw_contract_active(p: Painter):
    return _draw_scroll(p, "active")


def draw_contract_claimable(p: Painter):
    return _draw_scroll(p, "claimable")


def draw_contract_claimed(p: Painter):
    return _draw_scroll(p, "claimed")


EXTRA_ICONS: list[tuple[ItemDef, callable]] = [
    (ItemDef("gui_catalog_fish", "gui", "COD", 50101, "Catalog: Fish"), draw_catalog_fish),
    (ItemDef("gui_catalog_rod", "gui", "FISHING_ROD", 50102, "Catalog: Rods"), draw_catalog_rod),
    (ItemDef("gui_catalog_bait", "gui", "STICK", 50103, "Catalog: Baits"), draw_catalog_bait),
    (ItemDef("gui_catalog_sell", "gui", "GOLD_INGOT", 50104, "Catalog: Sell"), draw_catalog_sell),
    (ItemDef("gui_catalog_prev", "gui", "ARROW", 50105, "Catalog: Prev"), lambda p: draw_nav_arrow(p, "prev")),
    (ItemDef("gui_catalog_next", "gui", "ARROW", 50106, "Catalog: Next"), lambda p: draw_nav_arrow(p, "next")),
    (ItemDef("gui_catalog_back", "gui", "ARROW", 50107, "Catalog: Back"), lambda p: draw_nav_arrow(p, "back")),
    (ItemDef("gui_catalog_unknown", "gui", "PAPER", 50108, "Catalog: Unknown"), draw_catalog_unknown),
    (ItemDef("gui_sell_confirm", "gui", "EMERALD", 50201, "Sell: Confirm"), draw_sell_confirm),
    (ItemDef("gui_sell_cancel", "gui", "RED_DYE", 50202, "Sell: Cancel"), draw_sell_cancel),
    (ItemDef("gui_ach_bronze", "gui", "GOLD_INGOT", 50301, "Achievement: Bronze"), draw_ach_bronze),
    (ItemDef("gui_ach_silver", "gui", "GOLD_INGOT", 50302, "Achievement: Silver"), draw_ach_silver),
    (ItemDef("gui_ach_gold", "gui", "GOLD_INGOT", 50303, "Achievement: Gold"), draw_ach_gold),
    (ItemDef("gui_ach_diamond", "gui", "GOLD_INGOT", 50304, "Achievement: Diamond"), draw_ach_diamond),
    (ItemDef("gui_ach_locked", "gui", "GRAY_DYE", 50305, "Achievement: Locked"), draw_ach_locked),
    (ItemDef("gui_contract_active", "gui", "PAPER", 50401, "Contract: Active"), draw_contract_active),
    (ItemDef("gui_contract_claimable", "gui", "LIME_DYE", 50402, "Contract: Claimable"), draw_contract_claimable),
    (ItemDef("gui_contract_claimed", "gui", "GREEN_DYE", 50403, "Contract: Claimed"), draw_contract_claimed),
]

GUI_ICONS: list[tuple[ItemDef, callable]] = SKILL_ICONS + EXTRA_ICONS


def gui_items() -> list[ItemDef]:
    return [item for item, _ in GUI_ICONS]


def generate_gui() -> list[Path]:
    written: list[Path] = []
    for item, draw in GUI_ICONS:
        painter = Painter()
        image = draw(painter)
        written.append(save_texture(image, item.id))
    return written


def make_gui_preview() -> Path:
    cols = 6
    rows = (len(GUI_ICONS) + cols - 1) // cols
    cell_px = 32 * 3
    pad = 12
    label_h = 16
    w = cols * (cell_px + pad) + pad
    h = rows * (cell_px + label_h + pad) + pad
    bg = checker_backdrop(w, h)
    sheet = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(sheet)
    font = _font(10)
    for i, (item, draw_fn) in enumerate(GUI_ICONS):
        painter = Painter()
        img = draw_fn(painter)
        cx = pad + (i % cols) * (cell_px + pad)
        cy = pad + (i // cols) * (cell_px + label_h + pad)
        icon = img.resize((cell_px, cell_px), Image.NEAREST)
        sheet.alpha_composite(icon, (cx, cy))
        draw.text((cx + 2, cy + cell_px + 1), f"{item.custom_model_data}", font=font, fill=(210, 222, 238, 255))
    bg.alpha_composite(sheet)
    out = PREVIEW_DIR / "gui.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    bg.save(out, "PNG")
    return out


if __name__ == "__main__":
    print("gui icons:", generate_gui())
    print("preview:", make_gui_preview())
