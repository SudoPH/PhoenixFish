# PhoenixFish Resource Pack

Pixel-art resource pack that gives PhoenixFish custom items (rods, baits, fish) their own 32x32 Minecraft-style sprites. The pack is **additive**: it only overrides `fishing_rod` (and later the base materials used by baits/fish) with `custom_model_data` dispatchers and falls back to the vanilla model for everything else.

## Status

| Step | Family | Items | Status |
|------|--------|-------|--------|
| 1 | Fishing rods (`CMD 20001-20013`, `21001-21008`) | 21 (+21 cast) | Done |
| 2 | Fish (`CMD 10001-10032`) | 32 | Done |
| 3 | Baits (`CMD 40001-40022`, `41001-41006`) | 28 | Done |
| 4 | Minigame action bar + GUI symbol pixel glyphs (font) | 9 + 16 glyphs | Done |
| 5 | GUI icons — Catalog, Skill Tree, Sell, Achievements, Contracts (`CMD 50001-50403`) | 26 | Done |

All **128 item sprites** (21 rods, 32 fish, 28 baits, 8 skill icons, 18 other GUI icons) are generated from the plugin's YAML configs and fixed GUI CMD maps. Previews: `resourcepack/preview/rods.png`, `resourcepack/preview/fish.png`, `resourcepack/preview/baits.png`, `resourcepack/preview/minigame_ui.png`, `resourcepack/preview/gui.png`.

## Install

1. Build (or use the prebuilt zip): `python3 tools/resourcepack/build.py`
2. Copy `resourcepack/dist/PhoenixFish-ResourcePack-<version>.zip` to the server's resource pack folder.
3. Point `resource-pack` in `server.properties` to its URL, or serve it through your resource-pack plugin.

## Optional PhoenixCraft GUI icons (merged)

When the sibling `PhoenixCraft-source/resourcepack/fragment/dispatcher_entries.json`
exists (or `PHOENIXCRAFT_ICONPACK_FRAGMENT` points at a fragment folder),
`tools/resourcepack/build.py` automatically merges PhoenixCraft's 63 GUI icons
(CMD `60000-60999`, namespace `phoenixcraft`) into this pack:

- copies `assets/phoenixcraft/**` (textures + item models)
- merges `range_dispatch` entries into existing `assets/minecraft/items/*.json`
  (both cast/uncast branches for `fishing_rod`) or creates new material files
- merges legacy `overrides` into `assets/minecraft/models/item/*.json`
- updates the pack description to mention PhoenixCraft and still writes one
  deterministic zip

```bash
cd ../PhoenixCraft-source && python3 tools/iconpack/generate.py
cd ../PhoenixFish-repo && python3 tools/resourcepack/build.py
```

Without the fragment the build stays PhoenixFish-only (stale merged
`assets/phoenixcraft` is removed).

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
  gen_ui.py     minigame action-bar + GUI symbol font glyphs + default font hook
  gen_gui.py    GUI icon sprites (skills, catalog, sell, achievements, contracts) + preview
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
- The minigame action bar uses vanilla/Unicode characters (🎣 ▰ ▱ 🐠 🐟 🧵 ▮ · │). `assets/minecraft/font/default.json` prepends a bitmap provider that maps those exact characters to pixel-art glyphs (white bars/dots keep the plugin's green/orange/red colors). The same sheet also covers the symbols used across PhoenixFish GUI titles/lore (`»`, `«`, `✔`, `✖`, `✓`, `✦`, `★`, `•`, `→`, `≥`, `►`, `×`, `◆`, `◇`, `✧`, `⚡`). Because the pack only overrides character rendering, the minigame and GUIs stay **completely optional**: without the pack they behave exactly as before, with no plugin changes.
- GUI icons are assigned via `custom_model_data` (`50001-50403`) in the Java managers on item-form materials (no block or barrier overrides, so the pack never breaks vanilla block items). The 32x32 pixel-art icons cover: Catalog categories/navigation/unknown, Skill Tree (points star + 7 skills), Sell confirm/cancel, Achievements (bronze/silver/gold/diamond/locked medals) and Contracts (active/claimable/claimed scrolls).
- All IDs, materials and CMD values for custom items come from the plugin YAML configs; GUI CMD values are a fixed, documented map (`SkillManager`, `CatalogManager`, `EconomyManager`, `AchievementManager`, `ContractManager`).
