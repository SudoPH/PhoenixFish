"""Generate item model JSONs and material dispatchers for the resource pack.

The plugin selects custom models with `ItemMeta#setCustomModelData(int)`.
Two file formats cover every supported server version with the same textures:

* Modern (Minecraft 1.21.4+ and 26.x): `assets/minecraft/items/<material>.json`
  uses `minecraft:range_dispatch` over `minecraft:custom_model_data`.
  Fishing rods keep the vanilla cast handling (`minecraft:fishing_rod/cast`).
* Legacy (Minecraft 1.21 - 1.21.3): `assets/minecraft/models/item/<material>.json`
  keeps the vanilla model and adds `overrides` with the same CMD values.

Custom models/textures live in the `phoenixfish` namespace so nothing collides
with vanilla or other packs.
"""

from __future__ import annotations

from pathlib import Path

from common import (
    MINECRAFT_DIR,
    MODELS_DIR,
    TEXTURES_DIR,
    ItemDef,
    item_name,
    load_items,
    unique_by_material,
    write_json,
)

ROD_PARENT = "minecraft:item/handheld_rod"
GENERATED_PARENT = "minecraft:item/generated"


def texture_exists(item: ItemDef) -> bool:
    return (TEXTURES_DIR / f"{item_name(item)}.png").exists()


def write_custom_models(item: ItemDef) -> list[Path]:
    written: list[Path] = []
    base = item_name(item)
    if item.kind == "rod":
        model = {
            "parent": ROD_PARENT,
            "textures": {"layer0": f"phoenixfish:item/{base}"},
        }
        written.append(_write_model(base, model))
        if (TEXTURES_DIR / f"{base}_cast.png").exists():
            cast_model = {
                "parent": ROD_PARENT,
                "textures": {"layer0": f"phoenixfish:item/{base}_cast"},
            }
            written.append(_write_model(f"{base}_cast", cast_model))
    else:
        model = {
            "parent": GENERATED_PARENT,
            "textures": {"layer0": f"phoenixfish:item/{base}"},
        }
        written.append(_write_model(base, model))
    return written


def _write_model(name: str, payload: dict) -> Path:
    path = MODELS_DIR / f"{name}.json"
    write_json(path, payload)
    return path


def _model_ref(name: str) -> dict:
    return {"type": "minecraft:model", "model": f"phoenixfish:item/{name}"}


def _vanilla_ref(model: str) -> dict:
    return {"type": "minecraft:model", "model": model}


def _range_entries(items: list[ItemDef], cast: bool = False) -> list[dict]:
    entries = []
    for item in sorted(items, key=lambda it: it.custom_model_data):
        if item.kind == "rod":
            model_name = f"{item_name(item)}_cast" if cast else item_name(item)
        else:
            model_name = item_name(item)
        entries.append({"threshold": item.custom_model_data, "model": _model_ref(model_name)})
    return entries


def build_modern_dispatcher(material: str, items: list[ItemDef]) -> dict:
    mat = material.lower()
    if material == "FISHING_ROD":
        uncast = {
            "type": "minecraft:range_dispatch",
            "property": "minecraft:custom_model_data",
            "fallback": _vanilla_ref("minecraft:item/fishing_rod"),
            "entries": _range_entries(items, cast=False),
        }
        cast = {
            "type": "minecraft:range_dispatch",
            "property": "minecraft:custom_model_data",
            "fallback": _vanilla_ref("minecraft:item/fishing_rod_cast"),
            "entries": _range_entries(items, cast=True),
        }
        return {
            "model": {
                "type": "minecraft:condition",
                "property": "minecraft:fishing_rod/cast",
                "on_false": uncast,
                "on_true": cast,
            }
        }
    return {
        "model": {
            "type": "minecraft:range_dispatch",
            "property": "minecraft:custom_model_data",
            "fallback": _vanilla_ref(f"minecraft:item/{mat}"),
            "entries": _range_entries(items),
        }
    }


def build_legacy_model(material: str, items: list[ItemDef]) -> dict:
    mat = material.lower()
    is_rod = material == "FISHING_ROD"
    overrides = []
    for item in sorted(items, key=lambda it: it.custom_model_data):
        overrides.append(
            {
                "predicate": {"custom_model_data": item.custom_model_data},
                "model": f"phoenixfish:item/{item_name(item)}",
            }
        )
    if is_rod:
        overrides.append({"predicate": {"cast": 1}, "model": "minecraft:item/fishing_rod_cast"})
    return {
        "parent": ROD_PARENT if is_rod else GENERATED_PARENT,
        "textures": {"layer0": f"minecraft:item/{mat}"},
        "overrides": overrides,
    }


def generate_models(items: list[ItemDef] | None = None) -> tuple[list[Path], list[ItemDef]]:
    """Generate models for every item that has a texture.

    Returns (written_paths, pending_items_without_textures).
    """
    items = items if items is not None else load_items()
    written: list[Path] = []
    ready: list[ItemDef] = []
    pending: list[ItemDef] = []

    for item in items:
        if texture_exists(item):
            ready.append(item)
        else:
            pending.append(item)

    for item in ready:
        if item.kind == "rod" and not (TEXTURES_DIR / f"{item_name(item)}_cast.png").exists():
            raise FileNotFoundError(f"Rod '{item.id}' is missing its cast texture")

    # Safety: CMD values must be unique per material, otherwise dispatch is ambiguous.
    grouped = unique_by_material(ready)
    for material, group in grouped.items():
        seen: dict[int, str] = {}
        for item in group:
            if item.custom_model_data in seen:
                raise ValueError(
                    f"Duplicate CMD {item.custom_model_data} for {material}: "
                    f"'{seen[item.custom_model_data]}' and '{item.id}'"
                )
            seen[item.custom_model_data] = item.id

    for item in ready:
        written.extend(write_custom_models(item))

    for material, group in grouped.items():
        mat_file = f"{material.lower()}.json"
        modern_path = MINECRAFT_DIR / "items" / mat_file
        write_json(modern_path, build_modern_dispatcher(material, group))
        written.append(modern_path)
        legacy_path = MINECRAFT_DIR / "models" / "item" / mat_file
        write_json(legacy_path, build_legacy_model(material, group))
        written.append(legacy_path)

    return written, pending


if __name__ == "__main__":
    paths, pending = generate_models()
    print(f"models: wrote {len(paths)} files ({len(pending)} items still without textures)")
