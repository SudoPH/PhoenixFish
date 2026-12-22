"""Shared helpers for the PhoenixFish resource pack generator.

All textures are 32x32 RGBA pixel art (nearest-neighbour, no anti-aliasing)
so they stay crisp in Minecraft's inventory and hand rendering.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

import yaml
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
PACK_DIR = REPO_ROOT / "resourcepack"
ASSETS_DIR = PACK_DIR / "assets"
MINECRAFT_DIR = ASSETS_DIR / "minecraft"
PHOENIXFISH_DIR = ASSETS_DIR / "phoenixfish"
RESOURCES_DIR = REPO_ROOT / "src" / "main" / "resources"
TEXTURES_DIR = PHOENIXFISH_DIR / "textures" / "item"
MODELS_DIR = PHOENIXFISH_DIR / "models" / "item"
PREVIEW_DIR = PACK_DIR / "preview"
DIST_DIR = PACK_DIR / "dist"

TEXTURE_SIZE = 32

RGBA = tuple[int, int, int, int]


def rgba(hex_color: str, alpha: int = 255) -> RGBA:
    """Convert '#RRGGBB' (or 'RRGGBB') to an RGBA tuple."""
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


@dataclass(frozen=True)
class ItemDef:
    id: str
    kind: str  # "rod" | "bait" | "fish"
    material: str  # Bukkit material name, e.g. FISHING_ROD
    custom_model_data: int
    display_name: str = ""


def _strip_colors(text: str) -> str:
    """Best-effort removal of MiniMessage tags for readable previews."""
    import re

    return re.sub(r"<[^>]+>", "", text or "")


def load_items(resources_dir: Path = RESOURCES_DIR) -> list[ItemDef]:
    """Read every custom item (CMD > 0) from the plugin's YAML configs.

    These YAML files are the single source of truth: textures/models are keyed
    by the same IDs and custom-model-data values the plugin uses in game.
    """
    specs = [
        ("rods.yml", "rods", "rod"),
        ("baits.yml", "baits", "bait"),
        ("fish.yml", "fishes", "fish"),
    ]
    items: list[ItemDef] = []
    for filename, section_key, kind in specs:
        data = yaml.safe_load((resources_dir / filename).read_text(encoding="utf-8"))
        entries = data.get(section_key) or {}
        for item_id, cfg in entries.items():
            if not isinstance(cfg, dict):
                continue
            cmd = cfg.get("custom-model-data", 0)
            if not isinstance(cmd, int) or cmd <= 0:
                continue
            items.append(
                ItemDef(
                    id=item_id,
                    kind=kind,
                    material=str(cfg.get("material", "")).upper(),
                    custom_model_data=cmd,
                    display_name=_strip_colors(str(cfg.get("display-name", item_id))),
                )
            )
    return items


def item_name(item: ItemDef) -> str:
    """Texture/model base name for an item: rods get a rod_ prefix, others use their ID."""
    return f"rod_{item.id}" if item.kind == "rod" else item.id


class Canvas:
    """Tiny pixel canvas keyed by palette characters."""

    def __init__(self, size: int = TEXTURE_SIZE):
        self.size = size
        self.cells: list[list[str]] = [["."] * size for _ in range(size)]

    def put(self, x: int, y: int, key: str) -> None:
        if 0 <= x < self.size and 0 <= y < self.size:
            self.cells[y][x] = key

    def get(self, x: int, y: int) -> str:
        if 0 <= x < self.size and 0 <= y < self.size:
            return self.cells[y][x]
        return "."

    def stroke(
        self,
        points: Sequence[tuple[float, float]],
        layers: Sequence[str],
        spacing: float = 0.88,
        mapper=None,
    ) -> list[list[tuple[int, int]]]:
        """Draw a thick polyline, shading across its width with `layers`.

        Layers run from the upper-left side of the stroke to the lower-right
        side (light -> shadow -> outline), which matches Minecraft's
        top-left light convention. Returns the written coordinates per layer.
        """
        n = len(layers)
        written: list[set[tuple[int, int]]] = [set() for _ in range(n)]
        step = 0.2
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            dx, dy = x1 - x0, y1 - y0
            length = math.hypot(dx, dy)
            if length == 0:
                continue
            ux, uy = dx / length, dy / length
            nx, ny = -uy, ux
            t = 0.0
            while t <= length + 1e-6:
                px, py = x0 + ux * t, y0 + uy * t
                for i in range(n):
                    offset = (i - (n - 1) / 2.0) * spacing
                    x = int(round(px + nx * offset))
                    y = int(round(py + ny * offset))
                    if mapper is not None:
                        x, y = mapper(x, y)
                    self.put(x, y, layers[i])
                    if 0 <= x < self.size and 0 <= y < self.size:
                        written[i].add((x, y))
                t += step
        return [sorted(cells) for cells in written]

    def add_aura(self, key: str = "G") -> None:
        """Dilate the silhouette by one pixel with `key` (semi-transparent glow)."""
        halo: list[tuple[int, int]] = []
        for y in range(self.size):
            for x in range(self.size):
                if self.cells[y][x] != ".":
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < self.size and 0 <= ny < self.size and self.cells[ny][nx] != ".":
                        halo.append((x, y))
                        break
        for x, y in halo:
            self.cells[y][x] = key

    def to_image(self, palette: dict[str, RGBA]) -> Image.Image:
        image = Image.new("RGBA", (self.size, self.size), (0, 0, 0, 0))
        px = image.load()
        missing = set()
        for y in range(self.size):
            for x in range(self.size):
                key = self.cells[y][x]
                if key == ".":
                    continue
                if key not in palette:
                    missing.add(key)
                    continue
                px[x, y] = palette[key]
        if missing:
            raise KeyError(f"Palette is missing keys: {sorted(missing)}")
        return image


def save_texture(image: Image.Image, name: str, directory: Path = TEXTURES_DIR) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{name}.png"
    image.save(path, "PNG", optimize=True)
    return path


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def upscale(image: Image.Image, factor: int) -> Image.Image:
    return image.resize((image.width * factor, image.height * factor), Image.NEAREST)


def checker_backdrop(width: int, height: int, dark=(38, 42, 50, 255), light=(46, 50, 59, 255), cell: int = 16) -> Image.Image:
    """Dark checkerboard matching Minecraft's inventory slot vibe."""
    bg = Image.new("RGBA", (width, height), dark)
    px = bg.load()
    for y in range(height):
        for x in range(width):
            if ((x // cell) + (y // cell)) % 2 == 0:
                px[x, y] = light
    return bg


def paste_centered(sheet: Image.Image, tile: Image.Image, x: int, y: int, w: int, h: int, pad: int = 0) -> None:
    sheet.alpha_composite(tile, (x + (w - tile.width) // 2 + pad, y + (h - tile.height) // 2 + pad))


def unique_by_material(items: Iterable[ItemDef]) -> dict[str, list[ItemDef]]:
    grouped: dict[str, list[ItemDef]] = {}
    for item in items:
        grouped.setdefault(item.material, []).append(item)
    for group in grouped.values():
        group.sort(key=lambda it: it.custom_model_data)
    return grouped
