"""Map Minecraft block names to RGB colors, with suffix normalization and hashed fallback."""

from __future__ import annotations

import colorsys
import hashlib
import json
import sys
from functools import cache
from pathlib import Path

RGB = tuple[int, int, int]

_COLORS_PATH = Path(__file__).parent / "colors.json"

_STRIP_SUFFIXES = ("_stairs", "_slab", "_wall", "_fence", "_fence_gate", "_pressure_plate", "_button", "_trapdoor")
_PARENT_REWRITES = {
    "smooth_stone_slab": "smooth_stone",
    "cobblestone_wall": "cobblestone",
    "mossy_cobblestone_wall": "mossy_cobblestone",
    # Pre-1.13 legacy block ids used in older schematic files
    "stonebrick": "stone_bricks",
    "stone_brick": "stone_bricks",
    "mossy_stone_brick": "mossy_stone_bricks",
    "cracked_stone_brick": "cracked_stone_bricks",
    "chiseled_stone_brick": "chiseled_stone_bricks",
    "deepslate_brick": "deepslate_bricks",
    "deepslate_tile": "deepslate_tiles",
    "nether_brick": "nether_bricks",
    "wooden_door": "oak_door",
    "wooden_pressure_plate": "oak_planks",
    "wooden_button": "oak_planks",
    "wooden_trapdoor": "oak_planks",
    "fence": "oak_planks",
    "fence_gate": "oak_planks",
    "log": "oak_log",
    "log2": "oak_log",
    "planks": "oak_planks",
    "leaves": "oak_leaves",
    "leaves2": "oak_leaves",
    "still_water": "water",
    "flowing_water": "water",
    "still_lava": "lava",
    "flowing_lava": "lava",
    "iron_bars": "iron_block",
    "jukebox": "oak_planks",
    "ender_chest": "obsidian",
    "nether_brick_fence": "nether_bricks",
    "red_nether_brick": "red_nether_bricks",
    "wool": "white_wool",
    "carpet": "white_wool",
    "stained_glass": "glass",
    "concrete": "light_gray_concrete",
    "concrete_powder": "light_gray_concrete",
}

_unknown_reported: set[str] = set()


@cache
def _load_colors() -> dict[str, RGB]:
    raw = json.loads(_COLORS_PATH.read_text())
    return {name: (int(r), int(g), int(b)) for name, (r, g, b) in raw.items()}


def _normalize(name: str) -> str:
    name = name.removeprefix("minecraft:")
    if name in _PARENT_REWRITES:
        return _PARENT_REWRITES[name]
    for suffix in _STRIP_SUFFIXES:
        if name.endswith(suffix):
            stripped = name[: -len(suffix)]
            return _PARENT_REWRITES.get(stripped, stripped)
    return name


def _hashed_color(name: str) -> RGB:
    digest = hashlib.md5(name.encode()).digest()
    hue = digest[0] / 255.0
    r, g, b = colorsys.hls_to_rgb(hue, 0.55, 0.45)
    return int(r * 255), int(g * 255), int(b * 255)


def color_for(name: str) -> RGB:
    colors = _load_colors()
    normalized = _normalize(name)
    if normalized in colors:
        return colors[normalized]

    # Try re-adding common material suffixes in case normalize stripped too aggressively
    base = normalized
    if base + "_planks" in colors:
        return colors[base + "_planks"]
    if base.endswith("_log") and base.replace("_log", "_planks") in colors:
        return colors[base.replace("_log", "_planks")]

    if name not in _unknown_reported:
        _unknown_reported.add(name)
        print(f"[palette] unknown block, using hashed color: {name}", file=sys.stderr)
    return _hashed_color(name)
