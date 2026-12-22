# PhoenixFish Resource Pack

Pixel-art resource pack that gives PhoenixFish custom items (rods, baits, fish) their own 32x32 Minecraft-style sprites. The pack is **additive**: it only overrides `fishing_rod` (and later the base materials used by baits/fish) with `custom_model_data` dispatchers and falls back to the vanilla model for everything else.

## Status

| Step | Family | Items | Status |
|------|--------|-------|--------|
| 1 | Fishing rods (`CMD 20001-20013`, `21001-21008`) | 21 (+21 cast) | Done |
| 2 | Fish (`CMD 10001-10032`) | 32 | Done |
| 3 | Baits (`CMD 40001-40022`, `41001-41006`) | 28 | Done |
| 4 | Minigame action-bar pixel icons (optional font glyphs) | 9 glyphs | Done |

All **102 item sprites** (21 rods, 32 fish, 28 baits) are generated from the plugin's YAML configs (`CMD` values read from `rods.yml`, `fish.yml`, `baits.yml`). Previews: `resourcepack/preview/rods.png`, `resourcepack/preview/fish.png`, `resourcepack/preview/baits.png`.

## Install

1. Build (or use the prebuilt zip): `python3 tools/resourcepack/build.py`
2. Copy `resourcepack/dist/PhoenixFish-ResourcePack-<version>.zip` to the server's resource pack folder.
3. Point `resource-pack` in `server.properties` to its URL, or serve it through your resource-pack plugin.

## Compatibility

- **Minecraft 1.21.4+ and 26.x** - `assets/minecraft/items/<material>.json` with `minecraft:range_dispatch` on `minecraft:custom_model_data`; fishing rods keep the vanilla `minecraft:fishing_rod/cast` condition (separate cast sprites).
- **Minecraft 1.21 - 1.21.3** - `assets/minecraft/models/item/<material>.json` with legacy `overrides`.
- Both file sets are shipped from the same textures and the same CMD values read from `src/main/resources/{rods,baits,fish}.yml`.

## Layout

```
resourcepack/
  pack.mcmeta, pack.png
  assets/minecraft/items/          modern dispatchers (1.21.4+)
  assets/minecraft/models/item/    legacy override models (1.21 - 1.21.3)
  assets/phoenixfish/models/item/  custom item models
  assets/phoenixfish/textures/item/ 32x32 PNG sprites
  preview/                         contact sheets for review
  dist/                            built zip
tools/resourcepack/
  common.py     YAML item loading + pixel canvas helpers
  gen_rods.py   rod palette/template renderer + preview sheet
  gen_fish.py   parametric fish sprites + preview sheet
  gen_baits.py  bait sprites (base + enhanced) + preview sheet
  gen_ui.py     optional minigame action-bar font glyphs + default font hook
  gen_models.py model + dispatcher generator
  build.py      runs generators, validates the pack, zips it
```

## Design rules

- 32x32 RGBA pixel art, crisp (no anti-aliasing), top-left lighting and dark-tinted outlines instead of pure black.
- One shared, readable silhouette per family; tiers are distinguished by palette, guard/grip accents and finish.
- All 21 custom rods are animated (8-frame seamless loops, vertical strips + `.png.mcmeta`): each tier has its own core animation (pulse, wave, twinwave, shimmer, rainbow, ember, flow, ripple, starfield).
- Enhanced variants (`enhanced_*`) reuse the tier animation with a white-hot core, faster playback, smoother twinkle sparkles, a star glint and a breathing semi-transparent aura.
- Fish are 32 static 32x32 sprites facing left (vanilla item convention) with tinted 1px outlines and a few special silhouettes (pufferfish, manta ray, kraken, serpents, void whale, world eater).
- Baits are 28 centered item sprites (22 base + 6 enhanced variants). Enhanced baits reuse the base art with brighter accents, a soft semi-transparent glow halo and sparkles.
- The minigame action bar uses vanilla/Unicode characters (🎣 ▰ ▱ 🐠 🐟 🧵 ▮ · │). `assets/minecraft/font/default.json` prepends a bitmap provider that maps those exact characters to pixel-art glyphs (white bars/dots keep the plugin's green/orange/red colors). Because the pack only overrides character rendering, the minigame stays **completely optional**: without the pack the action bar behaves exactly as before, with no plugin changes.
- All IDs, materials and CMD values come from the plugin YAML configs - never hardcode new values in the generator.
