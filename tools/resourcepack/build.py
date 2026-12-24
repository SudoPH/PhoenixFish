"""Build, validate and zip the PhoenixFish resource pack.

Usage:
    python3 tools/resourcepack/build.py

Outputs:
    resourcepack/pack.mcmeta, resourcepack/pack.png
    resourcepack/assets/...            (textures, models, dispatchers)
    resourcepack/preview/rods.png      (contact sheet for review)
    resourcepack/dist/PhoenixFish-ResourcePack-<version>.zip
"""

from __future__ import annotations

import json
import os
import re
import shutil
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

from common import (
    ASSETS_DIR,
    DIST_DIR,
    MINECRAFT_DIR,
    MODELS_DIR,
    PACK_DIR,
    PHOENIXFISH_DIR,
    PREVIEW_DIR,
    REPO_ROOT,
    TEXTURES_DIR,
    ItemDef,
    item_name,
    load_items,
    unique_by_material,
    write_json,
)
from gen_baits import generate_baits, make_baits_preview
from gen_fish import generate_fish, make_fish_preview
from gen_models import generate_models
from gen_rods import generate_rods, make_rods_preview, render_rod
from gen_ui import build_sheet as build_ui_sheet, generate_ui, make_ui_preview
from gen_gui import generate_gui, gui_items, make_gui_preview

# Pack format range:
#   34 = 1.21 - 1.21.3   (legacy model overrides only)
#   46 = 1.21.4+         (item model definitions, also used by 26.x)
#   64 = 1.21.7/1.21.8   (last format before min_format/max_format era)
#   97.1 = 26.3          (declared ceiling for modern clients)
PACK_META = {
    "pack": {
        "description": "§bPhoenixFish §7- custom rods, fish, baits §8+ §dminigame FX",
        "pack_format": 46,
        "supported_formats": [34, 64],
        "min_format": [34, 0],
        "max_format": [97, 1],
    }
}


def project_version() -> str:
    pom = (REPO_ROOT / "pom.xml").read_text(encoding="utf-8")
    match = re.search(r"<version>([^<]+)</version>", pom)
    return match.group(1) if match else "dev"


def write_pack_meta(with_phoenixcraft: bool = False) -> Path:
    meta = json.loads(json.dumps(PACK_META))
    if with_phoenixcraft:
        meta["pack"]["description"] = (
            "§bPhoenixFish §7+ §dPhoenixCraft §8- rods, fish, baits, GUI icons & minigame FX"
        )
    path = PACK_DIR / "pack.mcmeta"
    write_json(path, meta)
    return path


PC_CMD_MIN = 60000
PC_CMD_MAX = 60999
PC_NAMESPACE = "phoenixcraft"


def find_pc_fragment() -> Path | None:
    """Locate the optional PhoenixCraft GUI icon-pack fragment.

    Search order: env PHOENIXCRAFT_ICONPACK_FRAGMENT, then the sibling
    PhoenixCraft-source repo (../../PhoenixCraft-source/resourcepack/fragment).
    """
    candidates = []
    env = os.environ.get("PHOENIXCRAFT_ICONPACK_FRAGMENT")
    if env:
        candidates.append(Path(env))
    candidates.append(REPO_ROOT.parent / "PhoenixCraft-source" / "resourcepack" / "fragment")
    for cand in candidates:
        if (cand / "dispatcher_entries.json").exists():
            return cand
    return None


def strip_phoenixcraft_entries(base_materials: set[str]) -> None:
    """Remove previously merged PhoenixCraft-range (60000-60999) entries from
    all dispatchers/legacy models; delete PC-only material files left empty."""
    def _in_pc_range(v) -> bool:
        try:
            return PC_CMD_MIN <= int(v) <= PC_CMD_MAX
        except (TypeError, ValueError):
            return False

    for modern_path in sorted((MINECRAFT_DIR / "items").glob("*.json")):
        mat = modern_path.stem.upper()
        has_base = mat in base_materials
        try:
            data = json.loads(modern_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        root = data.get("model", {})
        if root.get("type") == "minecraft:condition":
            dispatches = [root.get("on_false", {}), root.get("on_true", {})]
        elif root.get("type") == "minecraft:range_dispatch":
            dispatches = [root]
        else:
            dispatches = []
        changed = False
        for dispatch in dispatches:
            entries = dispatch.get("entries", [])
            kept = [e for e in entries if not _in_pc_range(e.get("threshold"))]
            if len(kept) != len(entries):
                dispatch["entries"] = kept
                changed = True
        remaining = sum(len(d.get("entries", [])) for d in dispatches)
        legacy_path = MINECRAFT_DIR / "models" / "item" / modern_path.name
        if not has_base and remaining == 0:
            modern_path.unlink(missing_ok=True)
            legacy_path.unlink(missing_ok=True)
            continue
        if changed and has_base:
            write_json(modern_path, data)
        if legacy_path.exists():
            try:
                legacy = json.loads(legacy_path.read_text(encoding="utf-8"))
            except Exception:
                continue
            overrides = legacy.get("overrides", [])
            kept_o = [o for o in overrides
                      if not _in_pc_range(o.get("predicate", {}).get("custom_model_data"))]
            if len(kept_o) != len(overrides):
                if has_base:
                    legacy["overrides"] = kept_o
                    write_json(legacy_path, legacy)
                elif not kept_o:
                    legacy_path.unlink(missing_ok=True)



def merge_phoenixcraft_fragment(fragment_dir: Path, base_materials: set[str]) -> dict:
    """Merge PhoenixCraft GUI icons (CMD 60000-60999) into this pack (idempotent).

    Previously merged PhoenixCraft-range entries are stripped from every
    dispatcher/legacy model first (PC-only material files are removed when
    they end up empty), then the current fragment is applied fresh.

    - copies assets/phoenixcraft/** (textures + item models)
    - merges range_dispatch entries into existing assets/minecraft/items/*.json
      (both uncast and cast branches for FISHING_ROD) or creates new files
    - merges legacy overrides into assets/minecraft/models/item/*.json
    """
    manifest = json.loads((fragment_dir / "dispatcher_entries.json").read_text(encoding="utf-8"))
    src_ns = fragment_dir / "assets" / PC_NAMESPACE
    dst_ns = ASSETS_DIR / PC_NAMESPACE
    if dst_ns.exists():
        shutil.rmtree(dst_ns)
    shutil.copytree(src_ns, dst_ns)

    strip_phoenixcraft_entries(base_materials)

    merged_mats = 0
    merged_entries = 0
    for material, meta in manifest.get("materials", {}).items():
        raw_entries = list(meta.get("entries", []))
        if not raw_entries:
            continue
        for e in raw_entries:
            cmd = int(e["threshold"])
            if not (PC_CMD_MIN <= cmd <= PC_CMD_MAX):
                raise SystemExit(f"PhoenixCraft CMD {cmd} on {material} outside {PC_CMD_MIN}-{PC_CMD_MAX}")
        model_entries = [
            {
                "threshold": int(e["threshold"]),
                "model": {"type": "minecraft:model", "model": e["model"]},
            }
            for e in sorted(raw_entries, key=lambda x: int(x["threshold"]))
        ]
        legacy_new = [
            {
                "predicate": {"custom_model_data": int(e["threshold"])},
                "model": e["model"],
            }
            for e in sorted(raw_entries, key=lambda x: int(x["threshold"]))
        ]

        mat_file = f"{material.lower()}.json"
        modern_path = MINECRAFT_DIR / "items" / mat_file
        legacy_path = MINECRAFT_DIR / "models" / "item" / mat_file

        # ── modern dispatcher ──
        if modern_path.exists():
            data = json.loads(modern_path.read_text(encoding="utf-8"))
            root = data["model"]
            if root.get("type") == "minecraft:condition":
                dispatches = [root["on_false"], root["on_true"]]
            else:
                dispatches = [root]
            for dispatch in dispatches:
                existing = {int(e["threshold"]) for e in dispatch.get("entries", [])}
                for e in model_entries:
                    if e["threshold"] in existing:
                        raise SystemExit(f"{mat_file}: duplicate CMD {e['threshold']} in modern dispatcher")
                    dispatch.setdefault("entries", []).append(e)
                dispatch["entries"].sort(key=lambda e: int(e["threshold"]))
        else:
            fallback = meta.get("modern_fallback") or f"minecraft:item/{material.lower()}"
            data = {
                "model": {
                    "type": "minecraft:range_dispatch",
                    "property": "minecraft:custom_model_data",
                    "fallback": {"type": "minecraft:model", "model": fallback},
                    "entries": model_entries,
                }
            }
        write_json(modern_path, data)

        # ── legacy model overrides ──
        if legacy_path.exists():
            legacy = json.loads(legacy_path.read_text(encoding="utf-8"))
            overrides = list(legacy.get("overrides", []))
            cmd_overrides = [o for o in overrides if "custom_model_data" in o.get("predicate", {})]
            other_overrides = [o for o in overrides if "custom_model_data" not in o.get("predicate", {})]
            existing = {int(o["predicate"]["custom_model_data"]) for o in cmd_overrides}
            for o in legacy_new:
                cmd = int(o["predicate"]["custom_model_data"])
                if cmd in existing:
                    raise SystemExit(f"{mat_file}: duplicate CMD {cmd} in legacy overrides")
                cmd_overrides.append(o)
            cmd_overrides.sort(key=lambda o: int(o["predicate"]["custom_model_data"]))
            legacy["overrides"] = cmd_overrides + other_overrides
        else:
            if meta.get("is_item_form", True):
                legacy = {
                    "parent": "minecraft:item/generated",
                    "textures": {"layer0": f"minecraft:item/{material.lower()}"},
                    "overrides": legacy_new,
                }
            else:
                legacy = {
                    "parent": meta.get("legacy_parent", f"minecraft:block/{material.lower()}"),
                    "overrides": legacy_new,
                }
        write_json(legacy_path, legacy)

        merged_mats += 1
        merged_entries += len(model_entries)

    return {"materials": merged_mats, "entries": merged_entries}


def make_pack_icon() -> Path:
    """128x128 pack icon: underwater scene with the cosmic rod and the
    golden hooked-fish minigame glyph as a small "catch" effect."""
    size = 128
    icon = Image.new("RGBA", (size, size), (10, 22, 38, 255))
    draw = ImageDraw.Draw(icon)

    # Deep-water gradient in chunky pixel bands
    bands = [
        (12, (9, 20, 38)), (16, (10, 28, 48)), (18, (11, 36, 58)),
        (20, (10, 42, 62)), (24, (9, 38, 58)), (38, (8, 30, 48)),
    ]
    y = 0
    for h, col in bands:
        draw.rectangle([0, y, size - 1, min(size - 1, y + h - 1)], fill=(*col, 255))
        y += h
    # Soft diagonal light shafts (overlay so alpha blends properly)
    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    for i, alpha in enumerate((34, 22, 12)):
        x0 = 18 + i * 26
        odraw.polygon([(x0, 8), (x0 + 18, 8), (x0 + 58, 119), (x0 + 26, 119)],
                      fill=(90, 200, 255, alpha))

    # Rounded bubbles (pixel rings)
    for cx, cy, r, a in (
        (99, 22, 4, 150), (104, 44, 6, 120), (18, 38, 5, 115), (108, 70, 3, 135),
        (22, 74, 4, 95), (40, 18, 3, 100), (112, 30, 2, 140),
    ):
        odraw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(170, 236, 255, a), width=2)
        odraw.point((cx - r + 1, cy - r + 1), fill=(255, 255, 255, min(255, a + 70)))
    icon.alpha_composite(overlay)

    # Frame: dark outer, gold inner tooth, corner accents
    draw.rectangle([0, 0, size - 1, size - 1], outline=(40, 58, 90, 255), width=4)
    draw.rectangle([5, 5, size - 6, size - 6], outline=(255, 206, 74, 255), width=1)
    for x, y in ((4, 4), (size - 8, 4), (4, size - 8), (size - 8, size - 8)):
        draw.rectangle([x, y, x + 3, y + 3], fill=(255, 232, 156, 255))

    # Cosmic rod (animated texture frame 0 enlarged with nearest-neighbour)
    rod = render_rod("cosmic", enhanced=True, cast=False).resize((96, 96), Image.NEAREST)
    icon.alpha_composite(rod, (8, 10))

    # Golden hooked fish from the minigame glyph sheet, scaled up 3x
    sheet = build_ui_sheet()
    fish = sheet.crop((0, 16, 16, 32)).resize((48, 48), Image.NEAREST)
    icon.alpha_composite(fish, (72, 70))

    # Sparkles around rod tip and fish (overlay for soft arms)
    sp_overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sp_draw = ImageDraw.Draw(sp_overlay)
    for cx, cy, col in (
        (100, 20, (255, 246, 196, 230)), (112, 16, (255, 206, 74, 200)),
        (90, 90, (255, 255, 255, 220)), (76, 78, (255, 220, 120, 190)),
    ):
        sp_draw.point((cx, cy), fill=col)
        for dx, dy in ((3, 0), (-3, 0), (0, 3), (0, -3)):
            sp_draw.point((cx + dx, cy + dy), fill=(*col[:3], max(0, col[3] - 90)))
    icon.alpha_composite(sp_overlay)

    # A slim minigame progress bar along the bottom edge
    bar_y = 112
    for i in range(10):
        x = 19 + i * 9
        filled = i < 7
        col = (46, 204, 113, 255) if filled else (59, 74, 90, 255)
        edge = (140, 255, 190, 180) if filled else (100, 130, 160, 180)
        draw.rectangle([x, bar_y, x + 7, bar_y + 4], fill=col, outline=edge)
    draw.rectangle([110, bar_y - 1, 112, bar_y + 5], fill=(255, 206, 74, 255))

    path = PACK_DIR / "pack.png"
    icon.save(path, "PNG")
    return path


def validate_pack(items: list[ItemDef]) -> list[str]:
    """Run automated checks on the generated pack; returns a report of lines."""
    errors: list[str] = []
    report: list[str] = []

    # --- pack.mcmeta
    meta_path = PACK_DIR / "pack.mcmeta"
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        pack = meta["pack"]
        assert isinstance(pack["pack_format"], int)
        assert len(pack["supported_formats"]) == 2
        report.append(f"pack.mcmeta OK (pack_format={pack['pack_format']}, formats={pack['supported_formats']})")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"pack.mcmeta invalid: {exc}")

    # --- textures (32x32 static, or 32x(32*frames) vertical strips with .png.mcmeta)
    textures = sorted(TEXTURES_DIR.glob("*.png"))
    bad = []
    animated = 0
    for tex in textures:
        with Image.open(tex) as img:
            width, height = img.size
            if width != 32 or height == 0 or height % 32 != 0 or img.mode != "RGBA":
                bad.append(f"{tex.name}:{img.size}:{img.mode}")
            elif img.getbbox() is None:
                bad.append(f"{tex.name}:empty")
            elif any(
                img.crop((0, frame * 32, 32, (frame + 1) * 32)).crop((0, 0, 32, 1)).getbbox() is not None
                or img.crop((0, frame * 32, 32, (frame + 1) * 32)).crop((0, 31, 32, 32)).getbbox() is not None
                or img.crop((0, frame * 32, 32, (frame + 1) * 32)).crop((0, 0, 1, 32)).getbbox() is not None
                or img.crop((0, frame * 32, 32, (frame + 1) * 32)).crop((31, 0, 32, 32)).getbbox() is not None
                for frame in range(height // 32)
            ):
                bad.append(f"{tex.name}:touches border")
            elif height > 32:
                meta_file = tex.with_suffix(".png.mcmeta")
                if not meta_file.exists():
                    bad.append(f"{tex.name}:missing mcmeta")
                else:
                    try:
                        animation = json.loads(meta_file.read_text(encoding="utf-8"))["animation"]
                        assert int(animation["frametime"]) >= 1
                        animated += 1
                    except Exception as exc:  # noqa: BLE001
                        bad.append(f"{tex.name}:bad mcmeta ({exc})")
            elif tex.with_suffix(".png.mcmeta").exists():
                bad.append(f"{tex.name}:stale mcmeta")
    if bad:
        errors.append(f"Bad textures: {bad}")
    report.append(f"textures: {len(textures)} PNGs 32x32 RGBA ({animated} animated strips)")

    # --- custom models reference existing textures
    model_files = sorted(MODELS_DIR.glob("*.json"))
    for model_file in model_files:
        model = json.loads(model_file.read_text(encoding="utf-8"))
        layer = model.get("textures", {}).get("layer0", "")
        if layer.startswith("phoenixfish:item/"):
            tex = TEXTURES_DIR / f"{layer.split('/', 1)[1]}.png"
            if not tex.exists():
                errors.append(f"{model_file.name} references missing texture {layer}")
    report.append(f"phoenixfish models: {len(model_files)}")

    # --- dispatchers cover every ready item
    ready = [it for it in items if (TEXTURES_DIR / f"{item_name(it)}.png").exists()]
    grouped = unique_by_material(ready)
    modern_count = 0
    legacy_count = 0
    for material, group in grouped.items():
        mat_file = f"{material.lower()}.json"
        modern = json.loads((MINECRAFT_DIR / "items" / mat_file).read_text(encoding="utf-8"))
        legacy = json.loads((MINECRAFT_DIR / "models" / "item" / mat_file).read_text(encoding="utf-8"))
        modern_count += 1
        legacy_count += 1

        root = modern["model"]
        if material == "FISHING_ROD":
            if root.get("property") != "minecraft:fishing_rod/cast":
                errors.append(f"{mat_file}: modern dispatcher lost cast condition")
            dispatches = [root["on_false"], root["on_true"]]
            if root["on_true"].get("fallback", {}).get("model") != "minecraft:item/fishing_rod_cast":
                errors.append(f"{mat_file}: cast fallback must be vanilla fishing_rod_cast")
        else:
            dispatches = [root]

        legacy_cmds = {o["predicate"]["custom_model_data"]: o["model"] for o in legacy.get("overrides", []) if "custom_model_data" in o["predicate"]}
        for dispatch in dispatches:
            if dispatch.get("type") != "minecraft:range_dispatch":
                errors.append(f"{mat_file}: expected range_dispatch")
                continue
            thresholds = [e["threshold"] for e in dispatch["entries"]]
            if thresholds != sorted(thresholds) or len(thresholds) != len(set(thresholds)):
                errors.append(f"{mat_file}: thresholds not strictly ascending")
            base_thresholds = [t for t in thresholds if not (PC_CMD_MIN <= t <= PC_CMD_MAX)]
            if base_thresholds != [it.custom_model_data for it in group]:
                errors.append(f"{mat_file}: dispatcher CMD set mismatch")
            for entry in dispatch["entries"]:
                ref = entry["model"]["model"]
                if ref.startswith("phoenixfish:item/"):
                    if not (MODELS_DIR / f"{ref.split('/', 2)[-1]}.json").exists():
                        errors.append(f"{mat_file}: missing model {ref}")
                elif ref.startswith(f"{PC_NAMESPACE}:item/"):
                    pc_model = ASSETS_DIR / PC_NAMESPACE / "models" / "item" / f"{ref.split('/', 2)[-1]}.json"
                    if not pc_model.exists():
                        errors.append(f"{mat_file}: missing PhoenixCraft model {ref}")
        for it in group:
            if it.custom_model_data not in legacy_cmds:
                errors.append(f"{mat_file}: legacy overrides missing CMD {it.custom_model_data}")
            if legacy_cmds.get(it.custom_model_data) != f"phoenixfish:item/{item_name(it)}":
                errors.append(f"{mat_file}: legacy override mismatch for {it.id}")
    # ── PhoenixCraft-only materials (merged from the optional icon pack) ──
    base_mat_files = {f"{m.lower()}.json" for m in grouped}
    pc_only = 0
    for modern_path in sorted((MINECRAFT_DIR / "items").glob("*.json")):
        if modern_path.name in base_mat_files:
            continue
        data = json.loads(modern_path.read_text(encoding="utf-8"))
        root = data.get("model", {})
        if root.get("type") != "minecraft:range_dispatch":
            continue
        entries = root.get("entries", [])
        thresholds = [int(e["threshold"]) for e in entries]
        if not thresholds or thresholds != sorted(thresholds) or len(thresholds) != len(set(thresholds)):
            errors.append(f"{modern_path.name}: thresholds not strictly ascending")
        for e in entries:
            if not (PC_CMD_MIN <= int(e["threshold"]) <= PC_CMD_MAX):
                errors.append(f"{modern_path.name}: unexpected CMD {e['threshold']}")
            ref = e["model"]["model"]
            if ref.startswith(f"{PC_NAMESPACE}:item/"):
                if not (ASSETS_DIR / PC_NAMESPACE / "models" / "item" / f"{ref.split('/', 2)[-1]}.json").exists():
                    errors.append(f"{modern_path.name}: missing PhoenixCraft model {ref}")
        legacy_path = MINECRAFT_DIR / "models" / "item" / modern_path.name
        if not legacy_path.exists():
            errors.append(f"{modern_path.name}: missing legacy model file")
        else:
            legacy = json.loads(legacy_path.read_text(encoding="utf-8"))
            legacy_cmds = {int(o["predicate"]["custom_model_data"]) for o in legacy.get("overrides", [])
                           if "custom_model_data" in o.get("predicate", {})}
            if not set(thresholds).issubset(legacy_cmds):
                errors.append(f"{modern_path.name}: legacy overrides missing PhoenixCraft CMDs")
        pc_only += 1
    report.append(f"dispatchers: {modern_count} modern (items/) + {legacy_count} legacy (models/item/)"
                  + (f" (+{pc_only} PhoenixCraft-only materials)" if pc_only else ""))

    # --- font / GUI glyph providers
    font_dir = ASSETS_DIR / "phoenixfish" / "font"
    for json_file in sorted(list(font_dir.glob("*.json")) + [MINECRAFT_DIR / "font" / "default.json"]):
        if not json_file.exists():
            errors.append(f"missing font json {json_file}")
            continue
        try:
            providers = json.loads(json_file.read_text(encoding="utf-8")).get("providers", [])
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{json_file.name}: invalid JSON ({exc})")
            continue
        for provider in providers:
            if provider.get("type") == "bitmap":
                ref = provider.get("file", "")
                ns = ref.split(":", 1)[0] if ":" in ref else "minecraft"
                path = ref.split(":", 1)[1] if ":" in ref else ref
                tex_rel = path if path.lower().endswith(".png") else f"{path}.png"
                tex = ASSETS_DIR / ns / "textures" / tex_rel
                if not tex.exists():
                    errors.append(f"{json_file.name}: bitmap font texture missing: {tex.relative_to(ASSETS_DIR)}")
                    continue
                with Image.open(tex) as glyph_img:
                    rows = provider.get("chars", [])
                    cols_count = len(rows[0]) if rows else 0
                    if cols_count == 0 or glyph_img.width % cols_count or glyph_img.height % len(rows):
                        errors.append(f"{json_file.name}: glyph sheet {tex.name} {glyph_img.size} not divisible by {cols_count}x{len(rows)} grid")
    report.append("font providers: default + minigame glyph sheet verified")

    pending = [it for it in items if it not in ready]
    by_kind: dict[str, int] = {}
    for it in ready:
        by_kind[it.kind] = by_kind.get(it.kind, 0) + 1
    pending_kind: dict[str, int] = {}
    for it in pending:
        pending_kind[it.kind] = pending_kind.get(it.kind, 0) + 1
    report.append(f"items ready: {by_kind} | pending: {pending_kind}")
    report.extend(f"ERROR: {e}" for e in errors)
    if errors:
        raise SystemExit("\n".join(report))
    return report


def zip_pack(version: str) -> Path:
    """Build a reproducible zip (fixed timestamps/order) so identical contents
    always produce the same SHA1 — otherwise the resource-pack-sha1 changes on
    every build and forces clients to re-download an unchanged pack."""
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    out = DIST_DIR / f"PhoenixFish-ResourcePack-{version}.zip"

    def add_file(zf: zipfile.ZipFile, path: Path, arcname: str) -> None:
        info = zipfile.ZipInfo(arcname, date_time=(1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        zf.writestr(info, path.read_bytes())

    with zipfile.ZipFile(out, "w") as zf:
        for name in ("pack.mcmeta", "pack.png"):
            add_file(zf, PACK_DIR / name, name)
        for file in sorted(ASSETS_DIR.rglob("*")):
            if file.is_file():
                add_file(zf, file, file.relative_to(PACK_DIR).as_posix())
    return out


def main() -> None:
    items = load_items()
    fragment = find_pc_fragment()
    write_pack_meta(with_phoenixcraft=bool(fragment))
    make_pack_icon()
    generate_rods(items)
    make_rods_preview(items)
    generate_fish(items)
    make_fish_preview(items)
    generate_baits(items)
    make_baits_preview(items)
    generate_ui()
    make_ui_preview()
    generate_gui()
    make_gui_preview()
    all_items = items + gui_items()
    generate_models(all_items)
    pc_merge = None
    base_materials = set(unique_by_material(
        [it for it in all_items if (TEXTURES_DIR / f"{item_name(it)}.png").exists()]
    ).keys())
    if fragment is not None:
        pc_merge = merge_phoenixcraft_fragment(fragment, base_materials)
    else:
        # No PhoenixCraft fragment — remove stale merged assets and entries.
        strip_phoenixcraft_entries(base_materials)
        stale = ASSETS_DIR / PC_NAMESPACE
        if stale.exists():
            shutil.rmtree(stale)
    report = validate_pack(all_items)
    version = project_version()
    archive = zip_pack(version)
    print("PhoenixFish resource pack build report")
    for line in report:
        print("  -", line)
    if pc_merge:
        print(f"  - PhoenixCraft icon pack merged: {pc_merge['entries']} entries across {pc_merge['materials']} materials "
              f"(fragment: {fragment})")
    else:
        print("  - PhoenixCraft icon pack fragment not found — build is PhoenixFish-only "
              "(set PHOENIXCRAFT_ICONPACK_FRAGMENT to merge)")
    print(f"  - archive: {archive.relative_to(REPO_ROOT)} ({archive.stat().st_size} bytes)")
    print("  - previews: resourcepack/preview/{rods,fish,baits,minigame_ui,gui}.png")


if __name__ == "__main__":
    main()
