"""Generate 32x32 pixel-art textures for all 28 PhoenixFish baits.

Items are drawn facing upright/centered (bait is a small object, not a fish),
normalized into a centered 26px box with a 1px tinted outline and transparent
background. Enhanced variants (enhanced_*) reuse the base art with brighter
accents, a soft tinted glow and sparkles.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

from common import PREVIEW_DIR, TEXTURES_DIR, ItemDef, checker_backdrop, rgba, save_texture
from gen_fish import Painter, col, lerp_color
from gen_rods import normalize_frame, _font

SIZE = 32


def P(*vals):
    return vals


def C(h, a=255):
    return rgba(h, a)


# ---------------------------------------------------------------------------
# Individual bait drawing functions (coordinates on 32x32, centered ~16,16)
# ---------------------------------------------------------------------------
def draw_worm(p: Painter, bright=False):
    outline = C("#2a1810")
    dark = C("#6e3e1e")
    mid = C("#a06234") if not bright else C("#c07a44")
    light = C("#d09058") if not bright else C("#f0b070")
    acc = C("#e8c070") if bright else C("#c89860")
    pts = [(5, 20), (10, 24), (16, 22), (19, 16), (16, 11), (10, 12), (7, 9)]
    p.line(pts, outline, 7)
    p.line(pts, mid, 5)
    p.line([(x, y - 1) for x, y in pts], light, 2)
    for i in range(1, len(pts)):
        x0, y0 = pts[i - 1]
        x1, y1 = pts[i]
        for t in (0.33, 0.66):
            x = int(round(x0 + (x1 - x0) * t))
            y = int(round(y0 + (y1 - y0) * t))
            p.line([(x - 2, y - 2), (x + 2, y + 2)], dark, 1)
    if bright:
        for sx, sy in ((26, 6), (4, 27), (27, 25)):
            p.put(sx, sy, acc, False)
            p.put(sx + 1, sy, C("#fff4c0"), False)
            p.put(sx, sy + 1, C("#ffd070"), False)


def draw_bread(p: Painter, bright=False):
    outline = C("#3a2410")
    crust = C("#8a5a2a")
    mid = C("#c8924e")
    light = C("#e8c080") if not bright else C("#f8dc9c")
    crumb = C("#f6e6c0") if not bright else C("#fff4d8")
    p.poly([(4, 12), (9, 6), (22, 5), (28, 10), (27, 21), (20, 27), (8, 26), (3, 20)], outline)
    p.poly([(5, 12), (10, 8), (21, 7), (26, 11), (25, 20), (19, 25), (9, 24), (5, 19)], crust)
    p.poly([(7, 13), (11, 10), (20, 9), (24, 12), (23, 19), (18, 23), (10, 22), (7, 18)], mid)
    p.poly([(10, 14), (13, 12), (19, 12), (21, 16), (17, 20), (11, 19)], light)
    for x, y in ((12, 15), (16, 14), (18, 17), (14, 18)):
        p.put(x, y, crumb, False)
    p.put(5, 27, crust, False)
    p.put(7, 28, light, False)
    if bright:
        for sx, sy in ((26, 5), (4, 6), (27, 27)):
            p.put(sx, sy, C("#fff4c8"), False)
            p.put(sx + 1, sy, C("#ffd070"), False)


def draw_minnow_bait(p: Painter, bright=False):
    outline = C("#1c2c3a")
    silver = C("#a8c4d8")
    light = C("#e0f0f8")
    dark = C("#587a94")
    if bright:
        light = C("#ffffff")
        silver = C("#c8e4f4")
    p.line([(8, 10), (4, 8), (6, 13)], outline, 1, False)
    p.poly([(6, 13), (17, 8), (24, 14), (18, 21), (7, 18)], outline)
    p.poly([(7, 14), (17, 9), (22, 14), (17, 19), (8, 17)], silver)
    p.poly([(9, 14), (16, 11), (20, 14), (15, 15)], light)
    p.put(10, 13, outline, False)
    p.put(11, 13, C("#ffffff"), False)
    # crushed bait crumbs / bone bits
    for x, y, c in ((20, 23, dark), (23, 21, light), (25, 24, silver), (4, 23, dark), (22, 26, silver), (6, 26, light)):
        p.put(x, y, c, False)
        p.put(x + 1, y, outline, False) if c != outline else None
    if bright:
        for sx, sy in ((27, 8), (4, 4)):
            p.put(sx, sy, C("#d8f4ff"), False)
            p.put(sx + 1, sy, C("#ffffff"), False)


def draw_seaweed_wrap(p: Painter, bright=False):
    outline = C("#102a16")
    dark = C("#2a6a36")
    mid = C("#3e9a4a") if not bright else C("#58c068")
    light = C("#78d078") if not bright else C("#a8f0a0")
    tie = C("#e8d8a0") if not bright else C("#ffe890")
    # wrapping leaves
    for pts, c in [
        ([(8, 26), (6, 16), (10, 6), (15, 12), (14, 24)], dark),
        ([(14, 27), (13, 15), (18, 5), (23, 12), (21, 25)], mid),
        ([(20, 26), (21, 16), (25, 9), (28, 16), (25, 24)], light),
    ]:
        p.poly(pts, outline)
        p.poly([(x + 1, y + 1) for x, y in pts], c)
    # leaf veins
    p.line([(17, 8), (17, 23)], light, 1, False)
    p.line([(10, 10), (11, 22)], mid, 1, False)
    p.line([(24, 13), (23, 22)], dark, 1, False)
    # tie string
    p.line([(8, 19), (16, 21), (24, 19)], tie, 2)
    p.line([(8, 19), (16, 21), (24, 19)], outline, 1, False)
    p.line([(16, 21), (19, 27), (17, 29)], tie, 1)
    if bright:
        p.put(27, 5, tie, False)
        p.put(5, 8, C("#ffffff"), False)


def draw_bug_paste(p: Painter, bright=False):
    outline = C("#3a2406")
    dark = C("#a8741a")
    mid = C("#d8a02e") if not bright else C("#f0bc40")
    light = C("#f4d060") if not bright else C("#ffe888")
    acc = C("#ffe890")
    # paste mound / jar blob
    p.ellipse([4, 8, 28, 28], outline)
    p.ellipse([5, 9, 27, 27], dark)
    p.ellipse([7, 11, 25, 26], mid)
    p.ellipse([9, 12, 21, 20], light)
    # glossy swirl
    p.line([(10, 17), (14, 14), (19, 16), (18, 21), (13, 22)], acc, 1, False)
    p.put(11, 13, C("#fff6d0"), False)
    # bug bits: dark dots + little legs
    for x, y in ((17, 23), (22, 15), (12, 25)):
        p.put(x, y, outline, False)
        p.put(x + 1, y, C("#5a3a14"), False)
        p.put(x, y + 1, outline, False)
    p.line([(23, 11), (26, 8), (29, 9)], outline, 1, False)
    p.line([(26, 10), (28, 13)], outline, 1, False)
    if bright:
        for sx, sy in ((4, 5), (27, 27), (3, 25)):
            p.put(sx, sy, C("#fff4b0"), False)
            p.put(sx + 1, sy, C("#ffd050"), False)


def draw_glowing_bait(p: Painter, bright=False):
    outline = C("#0c3a44")
    dark = C("#1a8a9a")
    mid = C("#40d8e8") if not bright else C("#7af4ff")
    light = C("#a8f8ff") if not bright else C("#e0ffff")
    white = C("#ffffff")
    p.ellipse([6, 6, 26, 26], outline)
    p.ellipse([7, 7, 25, 25], dark)
    p.ellipse([9, 9, 24, 24], mid)
    p.ellipse([11, 10, 21, 18], light)
    p.ellipse([13, 11, 17, 15], white)
    for x, y in ((9, 20), (22, 19), (16, 22), (20, 13)):
        p.put(x, y, white, False)
    # small glow bubbles
    for x, y, c in ((4, 10, mid), (26, 8, light), (27, 21, dark), (5, 23, mid)):
        p.put(x, y, c, False)
        p.put(x + 1, y, light, False)
    if bright:
        for x, y in ((3, 4), (27, 3), (29, 15), (4, 28), (24, 29)):
            p.put(x, y, white, False)
            p.put(x + 1, y, C("#c8ffff"), False)
            p.put(x, y + 1, C("#8af4ff"), False)


def draw_dough(p: Painter, bright=False):
    outline = C("#4a2a36")
    dark = C("#c08898")
    mid = C("#e8b0c0") if not bright else C("#ffd0dc")
    light = C("#f8d8e0") if not bright else C("#fff0f4")
    acc = C("#ffe070")
    p.poly([(5, 18), (8, 9), (16, 5), (24, 9), (27, 18), (23, 26), (15, 28), (7, 25)], outline)
    p.poly([(6, 18), (9, 10), (16, 7), (23, 10), (25, 18), (22, 24), (15, 26), (8, 24)], dark)
    p.poly([(8, 17), (10, 11), (16, 8), (22, 11), (23, 17), (20, 22), (15, 24), (10, 22)], mid)
    p.poly([(10, 15), (12, 11), (17, 9), (20, 12), (18, 16), (13, 17)], light)
    # sugar / sprinkle dots
    for x, y, c in ((12, 14, acc), (17, 13, C("#ffffff")), (20, 18, acc), (15, 20, C("#f0a8c0")), (11, 19, C("#ffffff"))):
        p.put(x, y, c, False)
    if bright:
        for x, y in ((4, 7), (27, 5), (28, 24)):
            p.put(x, y, C("#fff8d0"), False)
            p.put(x + 1, y, acc, False)


def draw_flesh(p: Painter, bright=False):
    outline = C("#2e0a0a")
    dark = C("#7a1e1e")
    mid = C("#b83030") if not bright else C("#e04040")
    light = C("#e05858") if not bright else C("#ff7878")
    bone = C("#f0e8d0")
    p.poly([(5, 12), (12, 6), (22, 7), (27, 14), (25, 23), (17, 28), (8, 25), (3, 19)], outline)
    p.poly([(6, 13), (12, 8), (21, 9), (25, 15), (23, 22), (16, 26), (9, 23), (5, 18)], dark)
    p.poly([(8, 14), (13, 10), (20, 11), (23, 16), (21, 21), (16, 24), (10, 21), (7, 18)], mid)
    p.poly([(10, 14), (14, 11), (18, 12), (16, 16), (12, 16)], light)
    # fat marbling & bone
    p.line([(11, 19), (15, 21), (19, 19)], light, 1, False)
    p.poly([(20, 8), (24, 4), (26, 6), (23, 10)], bone)
    p.line([(22, 7), (25, 5)], outline, 1, False)
    p.put(7, 26, mid, False)
    p.put(8, 27, dark, False)
    if bright:
        for x, y in ((4, 5), (27, 25), (3, 22)):
            p.put(x, y, C("#ffd070"), False)
            p.put(x + 1, y, C("#fff4c0"), False)


def draw_spider_silk(p: Painter, bright=False):
    outline = C("#3a3a44")
    dark = C("#b8b8b0")
    mid = C("#e4e0d0") if not bright else C("#f8f6ee")
    light = C("#ffffff")
    # silk strands behind
    p.line([(4, 5), (14, 12)], dark, 1, False)
    p.line([(27, 4), (19, 12)], dark, 1, False)
    p.line([(16, 25), (15, 30)], dark, 1, False)
    # cocoon
    p.ellipse([7, 8, 25, 26], outline)
    p.ellipse([8, 9, 24, 25], mid)
    p.ellipse([10, 10, 20, 18], light)
    p.ellipse([11, 17, 22, 24], dark)
    p.ellipse([12, 18, 21, 23], mid)
    # wrap lines
    for dx in (-4, 0, 4):
        p.line([(15 + dx, 9), (13 + dx, 24)], dark, 1, False)
    p.line([(9, 14), (23, 16)], dark, 1, False)
    p.line([(9, 20), (23, 19)], dark, 1, False)
    p.put(12, 12, light, False)
    if bright:
        for x, y in ((3, 3), (28, 7), (26, 27)):
            p.put(x, y, light, False)
            p.put(x + 1, y, C("#e8f4ff"), False)


def draw_ocean_essence(p: Painter, bright=False):
    outline = C("#062a38")
    dark = C("#0e6a80")
    mid = C("#1aa8c0") if not bright else C("#2ed0e4")
    light = C("#70e8f4") if not bright else C("#a8f8ff")
    white = C("#f0ffff")
    # faceted teardrop crystal
    p.poly([(16, 3), (25, 13), (23, 24), (16, 29), (9, 24), (7, 13)], outline)
    p.poly([(16, 5), (23, 13), (16, 15)], light)
    p.poly([(16, 5), (9, 13), (16, 15)], mid)
    p.poly([(9, 13), (23, 13), (22, 23), (16, 27), (10, 23)], dark)
    p.poly([(11, 14), (15, 14), (14, 22), (11, 21)], mid)
    p.line([(16, 15), (16, 26)], light, 1, False)
    p.line([(11, 14), (15, 20)], white, 1, False)
    p.put(18, 18, white, False)
    # sparkle droplets
    p.put(6, 9, light, False)
    p.put(26, 17, mid, False)
    if bright:
        for x, y in ((4, 4), (27, 6), (28, 26), (3, 24)):
            p.put(x, y, white, False)
            p.put(x + 1, y, C("#b0f8ff"), False)


def draw_golden_roe(p: Painter, bright=False):
    outline = C("#4a2e06")
    leaf = C("#1e5a4a")
    leaf_l = C("#2e8a6e")
    g_d = C("#c07a10")
    g_m = C("#f0b828") if not bright else C("#ffd040")
    g_l = C("#ffe070") if not bright else C("#fff0a0")
    white = C("#fff8d8")
    # leaf bed
    p.poly([(3, 20), (10, 16), (22, 17), (29, 21), (22, 26), (10, 26)], outline)
    p.poly([(5, 20), (11, 18), (21, 19), (26, 21), (21, 24), (11, 24)], leaf)
    p.line([(8, 21), (23, 22)], leaf_l, 1, False)
    # roe spheres
    for cx, cy, r in ((11, 14, 4), (18, 11, 4), (22, 17, 4), (14, 20, 4)):
        p.ellipse([cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1], outline)
        p.ellipse([cx - r, cy - r, cx + r, cy + r], g_d)
        p.ellipse([cx - r + 1, cy - r + 1, cx + r - 1, cy + r - 1], g_m)
        p.ellipse([cx - r + 2, cy - r + 2, cx, cy], g_l)
        p.put(cx - 2, cy - 2, white, False)
    if bright:
        for x, y in ((4, 6), (28, 8), (26, 27)):
            p.put(x, y, white, False)
            p.put(x + 1, y, C("#ffe070"), False)
            p.put(x, y + 1, g_l, False)


def draw_void_leech(p: Painter, bright=False):
    outline = C("#0a0414")
    dark = C("#24143e")
    mid = C("#45287a") if not bright else C("#5e3aa0")
    light = C("#7a50b8") if not bright else C("#a878e8")
    glow = C("#e070ff") if not bright else C("#ff90ff")
    pts = [(6, 24), (11, 27), (18, 25), (21, 19), (18, 12), (13, 8)]
    p.line(pts, outline, 8)
    p.line(pts, dark, 6)
    p.line([(x, y - 1) for x, y in pts], mid, 4)
    p.line([(x, y - 2) for x, y in pts], light, 2)
    for i in range(1, len(pts) - 1):
        x, y = pts[i]
        p.line([(x - 2, y - 2), (x + 1, y + 2)], outline, 1, False)
    # head sucker + glow eye
    p.ellipse([10, 5, 17, 12], outline)
    p.ellipse([11, 6, 16, 11], mid)
    p.put(13, 8, glow, False)
    p.put(14, 8, C("#ffffff"), False)
    # glow droplets
    p.put(5, 19, glow, False)
    p.put(22, 22, light, False)
    if bright:
        for x, y in ((25, 5), (3, 12), (27, 27)):
            p.put(x, y, C("#ffd0ff"), False)
            p.put(x + 1, y, glow, False)
            p.put(x, y + 1, C("#c080ff"), False)


def draw_lunar_moth(p: Painter, bright=False):
    outline = C("#2a2c3e")
    dark = C("#8a8ea8")
    mid = C("#c8ccd8") if not bright else C("#e8ecf4")
    light = C("#f0f2f8") if not bright else C("#ffffff")
    acc = C("#ffe890")
    # upper wings
    p.poly([(15, 13), (6, 4), (2, 9), (5, 16), (13, 17)], outline)
    p.poly([(16, 13), (25, 4), (29, 9), (26, 16), (18, 17)], outline)
    p.poly([(14, 13), (7, 6), (4, 9), (6, 15), (13, 16)], mid)
    p.poly([(17, 13), (24, 6), (27, 9), (25, 15), (18, 16)], mid)
    # lower wings
    p.poly([(14, 17), (8, 21), (10, 27), (15, 22)], outline)
    p.poly([(17, 17), (23, 21), (21, 27), (16, 22)], outline)
    p.poly([(14, 17), (9, 21), (10, 26), (14, 21)], dark)
    p.poly([(17, 17), (22, 21), (21, 26), (17, 21)], dark)
    # wing spots / moon marking
    for cx, cy in ((8, 10), (23, 10)):
        p.put(cx, cy, acc, False)
        p.put(cx + 1, cy, light, False)
        p.put(cx, cy + 1, dark, False)
    p.line([(5, 12), (11, 14)], light, 1, False)
    p.line([(26, 12), (20, 14)], light, 1, False)
    # body
    p.line([(16, 13), (16, 23)], outline, 4)
    p.line([(16, 13), (16, 22)], dark, 2)
    p.put(16, 12, light, False)
    # antennae
    p.line([(15, 12), (12, 7), (10, 6)], outline, 1, False)
    p.line([(17, 12), (20, 7), (22, 6)], outline, 1, False)
    if bright:
        for x, y in ((3, 3), (28, 3), (2, 21), (29, 22)):
            p.put(x, y, C("#fff4c0"), False)
            p.put(x + 1, y, acc, False)


def draw_moss(p: Painter, bright=False):
    outline = C("#12260e")
    dark = C("#2e5a22")
    mid = C("#4a8434") if not bright else C("#5ea844")
    light = C("#7ab04c") if not bright else C("#9ad060")
    acc = C("#d8f080")
    p.poly([(4, 22), (6, 13), (12, 8), (19, 8), (26, 12), (28, 21), (24, 27), (10, 27), (5, 25)], outline)
    p.poly([(5, 21), (7, 14), (12, 10), (19, 10), (25, 13), (26, 21), (23, 25), (10, 25), (6, 24)], dark)
    p.poly([(7, 19), (9, 14), (13, 11), (19, 11), (23, 14), (24, 19), (20, 22), (11, 22)], mid)
    # moss clumps
    for x, y in ((10, 14), (14, 12), (18, 13), (12, 18), (17, 17), (21, 18), (15, 21), (9, 20)):
        p.put(x, y, light, False)
        p.put(x + 1, y, acc if (x + y) % 3 == 0 else mid, False)
        p.put(x, y + 1, mid, False)
    # sprouts
    p.line([(9, 10), (7, 6)], mid, 1, False)
    p.put(6, 6, acc, False)
    p.put(8, 6, light, False)
    p.line([(22, 10), (24, 6)], mid, 1, False)
    p.put(24, 5, acc, False)
    p.put(25, 7, light, False)
    if bright:
        for x, y in ((4, 4), (28, 4), (27, 28)):
            p.put(x, y, C("#f0ffb0"), False)
            p.put(x + 1, y, acc, False)


def draw_glow_berry(p: Painter, bright=False):
    outline = C("#2a200a")
    stem = C("#5a4a22")
    leaf = C("#3e7a3a")
    leaf_l = C("#6ab04e")
    b_d = C("#d88a14")
    b_m = C("#ffc838") if not bright else C("#ffe050")
    b_l = C("#fff0a0")
    # twig & leaves
    p.line([(5, 24), (13, 20), (20, 15), (26, 8)], stem, 2)
    p.line([(5, 24), (13, 20), (20, 15), (26, 8)], outline, 1, False)
    p.poly([(12, 19), (8, 15), (14, 16)], leaf)
    p.poly([(20, 15), (25, 15), (22, 20)], leaf_l)
    p.poly([(14, 22), (18, 26), (11, 26)], leaf)
    # glowing berries
    for cx, cy, r in ((10, 13, 4), (18, 10, 4), (14, 19, 3), (22, 17, 3)):
        p.ellipse([cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1], outline)
        p.ellipse([cx - r, cy - r, cx + r, cy + r], b_d)
        p.ellipse([cx - r + 1, cy - r + 1, cx + r - 1, cy + r - 1], b_m)
        p.put(cx - 2, cy - 2, b_l, False)
        p.put(cx - 1, cy - 2, C("#ffffff"), False)
    if bright:
        for x, y in ((4, 5), (28, 7), (6, 28)):
            p.put(x, y, C("#fff8c0"), False)
            p.put(x + 1, y, b_m, False)


def draw_crimson_bait(p: Painter, bright=False):
    outline = C("#2a0a12")
    dark = C("#6e1428")
    mid = C("#a8203a") if not bright else C("#d03050")
    light = C("#d84a5a") if not bright else C("#f86a7a")
    acc = C("#ffb0a0")
    # cluster of nether wart-like bulbs
    for cx, cy, r in ((11, 19, 5), (19, 17, 5), (15, 11, 5), (22, 23, 4), (9, 25, 4)):
        p.ellipse([cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1], outline)
        p.ellipse([cx - r, cy - r, cx + r, cy + r], dark)
        p.ellipse([cx - r + 1, cy - r + 1, cx + r - 1, cy + r - 1], mid)
        p.ellipse([cx - r + 2, cy - r + 2, cx - 1, cy - 1], light)
        p.put(cx - 2, cy - 2, acc, False)
    p.line([(15, 6), (17, 3), (20, 2)], dark, 1, False)
    p.put(21, 2, mid, False)
    if bright:
        for x, y in ((4, 8), (28, 10), (4, 27)):
            p.put(x, y, acc, False)
            p.put(x + 1, y, C("#ffd0c0"), False)


def draw_ender_bait(p: Painter, bright=False):
    outline = C("#04241e")
    dark = C("#0c5e4e")
    mid = C("#12a888") if not bright else C("#20d0aa")
    light = C("#60f0c8") if not bright else C("#a0ffe0")
    white = C("#e8fff4")
    # ender pearl
    p.ellipse([5, 5, 27, 27], outline)
    p.ellipse([6, 6, 26, 26], dark)
    p.ellipse([8, 8, 24, 24], mid)
    p.ellipse([10, 9, 20, 17], light)
    # inner eye / swirl
    p.ellipse([12, 12, 20, 21], outline)
    p.ellipse([13, 13, 19, 20], dark)
    p.ellipse([14, 14, 18, 19], light)
    p.ellipse([15, 15, 17, 18], outline)
    p.put(15, 15, C("#c8fff0"), False)
    for x, y in ((9, 21), (22, 19), (20, 9), (8, 12)):
        p.put(x, y, light, False)
    if bright:
        for x, y in ((3, 5), (27, 4), (28, 25), (4, 27)):
            p.put(x, y, white, False)
            p.put(x + 1, y, C("#a0ffe0"), False)


def draw_blaze(p: Painter, bright=False):
    outline = C("#3a1604")
    dark = C("#b8480c")
    mid = C("#f08a18") if not bright else C("#ffa830")
    light = C("#ffd050") if not bright else C("#ffe070")
    white = C("#fff4c0")
    # powder mound
    p.poly([(4, 25), (8, 16), (12, 10), (18, 7), (23, 11), (27, 18), (28, 25), (20, 28), (10, 28)], outline)
    p.poly([(5, 24), (9, 17), (13, 12), (18, 9), (22, 12), (26, 18), (27, 24), (20, 27), (10, 27)], dark)
    p.poly([(8, 22), (11, 16), (15, 12), (19, 11), (22, 14), (24, 20), (19, 23), (11, 23)], mid)
    # flame tufts
    for fx, fy, w in ((11, 12, 3), (17, 8, 4), (22, 13, 3)):
        p.poly([(fx - w, fy), (fx, fy - 8), (fx + w, fy)], dark)
        p.poly([(fx - w + 1, fy), (fx, fy - 5), (fx + w - 1, fy)], mid)
        p.poly([(fx - 1, fy), (fx, fy - 3), (fx + 1, fy)], light)
    # glowing embers
    for x, y, c in ((9, 20, light), (15, 18, white), (20, 21, light), (24, 17, mid), (13, 24, mid), (19, 25, light)):
        p.put(x, y, c, False)
    p.put(4, 14, mid, False)
    p.put(27, 9, light, False)
    if bright:
        for x, y in ((6, 5), (26, 4), (25, 28)):
            p.put(x, y, white, False)
            p.put(x + 1, y, light, False)


def draw_shulker(p: Painter, bright=False):
    outline = C("#2a1626")
    dark = C("#8a5a78")
    mid = C("#c88ea8") if not bright else C("#e8aec8")
    light = C("#f0c8d8") if not bright else C("#ffe0ec")
    inner = C("#7a4a8a")
    acc = C("#fff0d0")
    # shell block shape with chipped corner
    p.poly([(5, 12), (11, 6), (24, 5), (28, 12), (27, 24), (21, 28), (8, 27), (4, 20)], outline)
    p.poly([(6, 13), (12, 8), (23, 7), (26, 13), (25, 23), (20, 26), (9, 25), (6, 19)], dark)
    p.poly([(8, 14), (13, 10), (22, 9), (24, 14), (14, 16), (9, 18)], mid)
    p.poly([(10, 13), (14, 11), (20, 10), (21, 13), (14, 14)], light)
    # inner swirl / opening
    p.ellipse([15, 15, 25, 25], outline)
    p.ellipse([16, 16, 24, 24], inner)
    p.ellipse([18, 18, 22, 22], mid)
    p.put(20, 20, acc, False)
    p.line([(17, 22), (20, 23), (23, 21), (22, 18)], light, 1, False)
    p.put(13, 24, dark, False)
    if bright:
        for x, y in ((4, 5), (27, 6), (3, 24)):
            p.put(x, y, acc, False)
            p.put(x + 1, y, C("#ffd0e8"), False)


def draw_wither(p: Painter, bright=False):
    outline = C("#141018")
    dark = C("#3a3440")
    mid = C("#5a5460") if not bright else C("#746c80")
    light = C("#8a8494") if not bright else C("#a8a0b8")
    glow = C("#a060ff") if not bright else C("#c890ff")
    white = C("#e8d8ff")
    # skull
    p.poly([(6, 14), (10, 7), (16, 5), (22, 7), (26, 14), (25, 21), (20, 23), (20, 28), (12, 28), (12, 23), (7, 21)], outline)
    p.poly([(8, 14), (11, 9), (16, 7), (21, 9), (24, 14), (23, 20), (18, 22), (18, 26), (14, 26), (14, 22), (9, 20)], dark)
    p.poly([(10, 13), (12, 10), (16, 8), (20, 10), (22, 13), (18, 15), (12, 15)], mid)
    # eye sockets glowing
    for cx in (12, 20):
        p.ellipse([cx - 3, 12, cx + 3, 18], outline)
        p.put(cx, 15, glow, False)
        p.put(cx + 1, 15, white, False)
        p.put(cx, 14, glow, False)
    # nose & teeth
    p.put(16, 19, outline, False)
    p.put(16, 20, outline, False)
    for tx in range(13, 20, 2):
        p.line([(tx, 22), (tx, 25)], outline, 1, False)
    # purple wisps
    p.line([(4, 10), (2, 6), (5, 4)], glow, 1, False)
    p.line([(28, 10), (30, 6), (27, 4)], glow, 1, False)
    p.put(3, 12, mid, False)
    p.put(29, 12, mid, False)
    if bright:
        for x, y in ((2, 20), (29, 21), (16, 2)):
            p.put(x, y, white, False)
            p.put(x + 1, y, glow, False)


def draw_echo_bait(p: Painter, bright=False):
    outline = C("#062a2c")
    dark = C("#0e6e6e")
    mid = C("#1eb0a8") if not bright else C("#36d8ce")
    light = C("#80f0e0") if not bright else C("#b0fff4")
    white = C("#f0fffc")
    # shard crystal
    p.poly([(16, 3), (22, 11), (26, 21), (20, 29), (12, 27), (7, 18), (11, 9)], outline)
    p.poly([(16, 5), (21, 11), (16, 14), (11, 11)], light)
    p.poly([(11, 11), (16, 14), (23, 13), (24, 21), (19, 27), (12, 25), (8, 18)], dark)
    p.poly([(12, 12), (16, 14), (18, 22), (14, 24), (10, 18)], mid)
    p.line([(16, 14), (18, 26)], light, 1, False)
    p.put(13, 15, white, False)
    # echo ripple rings around shard
    for rx, ry, c in ((27, 16, mid), (28, 17, dark)):
        p.put(rx, ry, c, False)
    for x, y in ((4, 16), (5, 15), (5, 17), (25, 8), (26, 7), (24, 7)):
        p.put(x, y, mid if (x + y) % 2 == 0 else light, False)
    if bright:
        for x, y in ((3, 5), (28, 5), (26, 27)):
            p.put(x, y, white, False)
            p.put(x + 1, y, C("#b0fff4"), False)
            p.put(x, y + 1, mid, False)


def draw_nether_star(p: Painter, bright=False):
    outline = C("#2a2418")
    white = C("#ffffff")
    cream = C("#fff8dc") if not bright else C("#ffffff")
    gold = C("#f0d070") if not bright else C("#ffe890")
    dark = C("#b89a4a")
    # four-point star (north/south/east/west points + diagonal rays)
    pts = [(16, 2), (20, 11), (30, 16), (20, 21), (16, 30), (12, 21), (2, 16), (12, 11)]
    p.poly(pts, outline)
    inner = [(16, 5), (19, 12), (27, 16), (19, 20), (16, 27), (13, 20), (5, 16), (13, 12)]
    p.poly(inner, gold)
    core = [(16, 9), (18, 14), (23, 16), (18, 18), (16, 23), (14, 18), (9, 16), (14, 14)]
    p.poly(core, cream)
    p.poly([(16, 12), (17, 15), (20, 16), (17, 17), (16, 20), (15, 17), (12, 16), (15, 15)], white)
    # diagonal sparkle rays
    outer_ray = C("#fff0b0")
    for x, y in ((7, 7), (25, 7), (25, 25), (7, 25)):
        p.put(x, y, gold, False)
        if x < 16:
            p.put(x + 1, y, outer_ray, False)
        else:
            p.put(x - 1, y, outer_ray, False)
    if bright:
        for x, y in ((2, 2), (29, 2), (29, 29), (2, 29)):
            p.put(x, y, white, False)
            p.put(x + 1, y, gold, False)
            p.put(x, y + 1, gold, False)


DRAWERS = {
    "worm": draw_worm,
    "bread_crust": draw_bread,
    "minnow_bait": draw_minnow_bait,
    "seaweed_wrap": draw_seaweed_wrap,
    "bug_paste": draw_bug_paste,
    "glowing_bait": draw_glowing_bait,
    "enchanted_dough": draw_dough,
    "bloodied_flesh": draw_flesh,
    "spider_silk": draw_spider_silk,
    "ocean_essence": draw_ocean_essence,
    "golden_roe": draw_golden_roe,
    "void_leech": draw_void_leech,
    "lunar_moth": draw_lunar_moth,
    "moss_bait": draw_moss,
    "glow_berry_bait": draw_glow_berry,
    "crimson_bait": draw_crimson_bait,
    "ender_bait": draw_ender_bait,
    "blaze_bait": draw_blaze,
    "shulker_bait": draw_shulker,
    "wither_bait": draw_wither,
    "echo_bait": draw_echo_bait,
    "nether_star_bait": draw_nether_star,
}

ENHANCED = {
    "enhanced_worm": ("worm", "#b0f070"),
    "enhanced_glowing_bait": ("glowing_bait", "#80f8ff"),
    "enhanced_bloodied_flesh": ("bloodied_flesh", "#ffb060"),
    "enhanced_ocean_essence": ("ocean_essence", "#90fff0"),
    "enhanced_golden_roe": ("golden_roe", "#fff0a0"),
    "enhanced_void_leech": ("void_leech", "#e080ff"),
}


def add_enhanced_fx(image: Image.Image, glow_hex: str, outline_rgba) -> Image.Image:
    """Adds a soft 1px semi-transparent glow halo + sparkles."""
    glow = rgba(glow_hex, 85)
    out = image.copy()
    px = out.load()
    src = image.load()
    for y in range(SIZE):
        for x in range(SIZE):
            if src[x, y][3] > 0:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < SIZE and 0 <= ny < SIZE and src[nx, ny][3] > 0:
                    px[x, y] = glow
                    break
    d = ImageDraw.Draw(out)
    for sx, sy in ((3, 4), (28, 6), (27, 27), (4, 26)):
        for dx, dy, c in ((0, 0, rgba("#ffffff")), (1, 0, rgba(glow_hex)), (0, 1, rgba(glow_hex))):
            if 0 <= sx + dx < SIZE and 0 <= sy + dy < SIZE and px[sx + dx, sy + dy][3] == 0:
                px[sx + dx, sy + dy] = c
    return out


def render_bait(bait_id: str) -> Image.Image:
    if bait_id in ENHANCED:
        base_id, glow = ENHANCED[bait_id]
    else:
        base_id, glow = bait_id, None
    drawer = DRAWERS[base_id]
    p = Painter()
    drawer(p, bright=(glow is not None))
    # outline color: derive dark outline per base art from its own palette
    outline_colors = {
        "worm": "#2a1810", "bread_crust": "#3a2410", "minnow_bait": "#1c2c3a", "seaweed_wrap": "#102a16",
        "bug_paste": "#3a2406", "glowing_bait": "#0c3a44", "enchanted_dough": "#4a2a36", "bloodied_flesh": "#2e0a0a",
        "spider_silk": "#3a3a44", "ocean_essence": "#062a38", "golden_roe": "#4a2e06", "void_leech": "#0a0414",
        "lunar_moth": "#2a2c3e", "moss_bait": "#12260e", "glow_berry_bait": "#2a200a", "crimson_bait": "#2a0a12",
        "ender_bait": "#04241e", "blaze_bait": "#3a1604", "shulker_bait": "#2a1626", "wither_bait": "#141018",
        "echo_bait": "#062a2c", "nether_star_bait": "#2a2418",
    }
    outline = col(outline_colors[base_id])
    p.add_outline(outline)
    img = normalize_frame(p.im, 26)
    if glow is not None:
        img = add_enhanced_fx(img, glow, outline)
    return img


def generate_baits(items: list[ItemDef]) -> list[Path]:
    written: list[Path] = []
    for item in items:
        if item.kind != "bait":
            continue
        if item.id not in DRAWERS and item.id not in ENHANCED:
            raise KeyError(f"No art spec for bait '{item.id}'")
        written.append(save_texture(render_bait(item.id), item.id))
    return written


def make_baits_preview(items: list[ItemDef], output: Path | None = None) -> Path:
    baits = [it for it in items if it.kind == "bait"]
    cols = 6
    rows = (len(baits) + cols - 1) // cols
    tile_w, tile_h = 148, 140
    sheet = checker_backdrop(cols * tile_w, rows * tile_h, cell=8)
    draw = ImageDraw.Draw(sheet)
    name_font = _font(11)
    small_font = _font(9)
    for index, item in enumerate(baits):
        cx = (index % cols) * tile_w
        cy = (index // cols) * tile_h
        sprite = render_bait(item.id)
        draw.rectangle([cx + 6, cy + 6, cx + tile_w - 6, cy + tile_h - 6], fill=(34, 38, 46, 255))
        big = sprite.resize((96, 96), Image.NEAREST)
        sheet.alpha_composite(big, (cx + (tile_w - 96) // 2, cy + 12))
        draw.text((cx + 12, cy + 112), item.display_name or item.id, fill=(236, 240, 248, 255), font=name_font)
        draw.text((cx + 12, cy + 125), f"{item.id}  CMD {item.custom_model_data}", fill=(158, 168, 186, 255), font=small_font)
    output = output or (PREVIEW_DIR / "baits.png")
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output, "PNG")
    return output


if __name__ == "__main__":
    from common import load_items

    items = load_items()
    paths = generate_baits(items)
    preview = make_baits_preview(items)
    print(f"baits: wrote {len(paths)} textures, preview -> {preview}")
