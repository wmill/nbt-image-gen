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

_STRIP_SUFFIXES = (
    "_stairs", "_slab", "_fence_gate", "_fence", "_pressure_plate",
    "_button", "_trapdoor", "_wall_sign", "_sign", "_wall_banner", "_banner", "_wall",
    "_pane",
)

# suffix → replacement (applied after _STRIP_PREFIXES / _PARENT_REWRITES miss)
_SUFFIX_REWRITES = (
    ("_wood", "_log"),
    ("_hyphae", "_stem"),
)

_STRIP_PREFIXES = ("stripped_", "potted_")

_COLORS_16 = (
    "white", "orange", "magenta", "light_blue", "yellow", "lime", "pink",
    "gray", "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black",
)

# Any `{color}_{pattern}` name falls back to `{color}_wool`
_COLOR_WOOL_PATTERNS = frozenset({"bed", "carpet", "banner", "wall_banner", "shulker_box", "glazed_terracotta", "candle"})

# Any `{color}_concrete_powder` falls back to `{color}_concrete`
_COLOR_CONCRETE_PATTERNS = frozenset({"concrete_powder"})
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
    # Wood-material doors/stairs not covered by suffix stripping
    "spruce_door": "spruce_planks",
    "birch_door": "birch_planks",
    "jungle_door": "jungle_planks",
    "acacia_door": "acacia_planks",
    "dark_oak_door": "dark_oak_planks",
    "mangrove_door": "mangrove_planks",
    "cherry_door": "cherry_planks",
    "crimson_door": "crimson_planks",
    "warped_door": "warped_planks",
    "quartz": "quartz_block",
    "quartz_pillar": "quartz_block",
    "chiseled_quartz_block": "quartz_block",
    "smooth_quartz": "quartz_block",
    "prismarine_brick": "prismarine_bricks",
    "dark_prismarine": "prismarine",
    # Doors without wood prefix (legacy "wooden_door" already maps above, but also plain names)
    "piston": "iron_block",
    "sticky_piston": "iron_block",
    "piston_head": "iron_block",
    "dispenser": "cobblestone",
    "dropper": "cobblestone",
    "hopper": "iron_block",
    "furnace": "cobblestone",
    "crafting_table": "oak_planks",
    "bookshelf": "oak_planks",
    "chest": "oak_planks",
    "trapped_chest": "oak_planks",
    "note_block": "oak_planks",
    "spawner": "cobblestone",
    "enchanting_table": "obsidian",
    "brewing_stand": "iron_block",
    "cauldron": "iron_block",
    "anvil": "iron_block",
    "ladder": "oak_planks",
    "redstone_torch": "redstone_block",
    "torch": "oak_planks",
    "flower_pot": "bricks",
    "tripwire_hook": "iron_block",
    "command_block": "stone",
    "end_portal_frame": "end_stone",
    "dragon_egg": "obsidian",
    "slime_block": "slime_block",
    "beacon": "glass",
    "barrier": "bedrock",
    "cobweb": "white_wool",
    "sand_slab": "sandstone",
    "magma_block": "lava",
    "observer": "polished_andesite",
    "bamboo": "warped_planks",
    "wheat": "hay_block",
    "end_stone_bricks": "end_stone",
    # Singular-to-plural mismatches
    "brick": "bricks",
    # Modern decoration / utility blocks mapped to closest palette entry
    "barrel": "oak_log",
    "vine": "oak_leaves",
    "grindstone": "stone",
    "stonecutter": "stone",
    "smoker": "stone",
    "blast_furnace": "stone",
    "loom": "oak_planks",
    "cartography_table": "oak_planks",
    "fletching_table": "oak_planks",
    "smithing_table": "oak_planks",
    "lectern": "oak_planks",
    "composter": "oak_planks",
    "bell": "gold_block",
    "campfire": "oak_planks",
    "soul_campfire": "soul_soil",
    "lantern": "iron_block",
    "soul_lantern": "iron_block",
    "sugar_cane": "lime_wool",
    "kelp": "green_wool",
    "kelp_plant": "green_wool",
    "seagrass": "lime_wool",
    "tall_seagrass": "lime_wool",
    "cornflower": "blue_wool",
    "dandelion": "yellow_wool",
    "poppy": "red_wool",
    "blue_orchid": "blue_wool",
    "allium": "magenta_wool",
    "azure_bluet": "white_wool",
    "orange_tulip": "orange_wool",
    "pink_tulip": "pink_wool",
    "red_tulip": "red_wool",
    "white_tulip": "white_wool",
    "oxeye_daisy": "white_wool",
    "lily_of_the_valley": "white_wool",
    "wither_rose": "black_wool",
    "sunflower": "yellow_wool",
    "lilac": "magenta_wool",
    "rose_bush": "red_wool",
    "peony": "pink_wool",
    "red_mushroom": "red_wool",
    "brown_mushroom": "brown_wool",
    "red_mushroom_block": "red_wool",
    "brown_mushroom_block": "brown_wool",
    "mushroom_stem": "white_wool",
    "sculk_sensor": "sculk",
    "sculk_catalyst": "sculk",
    "sculk_shrieker": "sculk",
    "wall_torch": "torch",
    "redstone_wall_torch": "redstone_torch",
    "soul_torch": "torch",
    "soul_wall_torch": "torch",
    "infested_stone": "stone",
    "infested_cobblestone": "cobblestone",
    "infested_stone_bricks": "stone_bricks",
    "infested_deepslate": "deepslate",
    "rail": "iron_block",
    "activator_rail": "iron_block",
    "powered_rail": "gold_block",
    "golden_rail": "gold_block",
    "detector_rail": "iron_block",
    "redstone_wire": "redstone_block",
    "standing_sign": "oak_planks",
    "wall_sign": "oak_planks",
    # Small redstone / utility blocks
    "lever": "oak_planks",
    "repeater": "oak_planks",
    "comparator": "oak_planks",
    "chain": "iron_block",
    # Saplings: map to leaves of the same wood if present, else oak_leaves
    "acacia_sapling": "acacia_leaves",
    "oak_sapling": "oak_leaves",
    "spruce_sapling": "spruce_leaves",
    "birch_sapling": "birch_leaves",
    "jungle_sapling": "jungle_leaves",
    "dark_oak_sapling": "dark_oak_leaves",
    "mangrove_propagule": "mangrove_leaves",
    "cherry_sapling": "cherry_leaves",
    "azalea_bush": "azalea_leaves",
    # Crop blocks map to a greenish/brownish equivalent
    "potatoes": "grass",
    "carrots": "grass",
    "beetroots": "grass",
    "cocoa": "oak_leaves",
    "melon_stem": "grass",
    "pumpkin_stem": "grass",
    "attached_melon_stem": "grass",
    "attached_pumpkin_stem": "grass",
    "tripwire": "white_wool",
    # Damaged / legacy slab names
    "damaged_anvil": "anvil",
    "chipped_anvil": "anvil",
    "grass_path": "dirt_path",
    "petrified_oak_slab": "oak_planks",
    "heavy_weighted_pressure_plate": "iron_block",
    "light_weighted_pressure_plate": "gold_block",
    # Mob heads (show as bone-ish gray; keeps bbox meaningful)
    "player_head": "bone_block",
    "player_wall_head": "bone_block",
    "zombie_head": "lime_wool",
    "zombie_wall_head": "lime_wool",
    "skeleton_skull": "bone_block",
    "skeleton_wall_skull": "bone_block",
    "wither_skeleton_skull": "coal_block",
    "wither_skeleton_wall_skull": "coal_block",
    "creeper_head": "lime_wool",
    "creeper_wall_head": "lime_wool",
    "dragon_head": "black_wool",
    "dragon_wall_head": "black_wool",
    "piglin_head": "pink_wool",
    "piglin_wall_head": "pink_wool",
    # Coral / ocean fillers
    "bubble_column": "water",
    "sea_pickle": "lime_wool",
    "fire_coral_block": "red_wool",
    "brain_coral_block": "pink_wool",
    "bubble_coral_block": "magenta_wool",
    "horn_coral_block": "yellow_wool",
    "tube_coral_block": "blue_wool",
    "dead_fire_coral_block": "gray_wool",
    "dead_brain_coral_block": "gray_wool",
    "dead_bubble_coral_block": "gray_wool",
    "dead_horn_coral_block": "gray_wool",
    "dead_tube_coral_block": "gray_wool",
    # Portals
    "end_portal": "obsidian",
    "nether_portal": "purple_wool",
    # Infested (sibling of their parent)
    "infested_cracked_stone_bricks": "cracked_stone_bricks",
    "infested_mossy_stone_bricks": "mossy_stone_bricks",
    "infested_chiseled_stone_bricks": "chiseled_stone_bricks",
    # Plain / modern additions
    "shulker_box": "light_gray_wool",
    "light": "glass",
    # Polished blackstone family
    "polished_blackstone": "blackstone",
    "polished_blackstone_bricks": "blackstone",
    "polished_blackstone_brick": "blackstone",
    "chiseled_polished_blackstone": "blackstone",
    "cracked_polished_blackstone_bricks": "blackstone",
    "gilded_blackstone": "blackstone",
    # Copper oxidation stages — rough color bands
    "exposed_copper": "copper_block",
    "weathered_copper": "lime_terracotta",
    "oxidized_copper": "cyan_wool",
    "waxed_copper_block": "copper_block",
    "waxed_exposed_copper": "copper_block",
    "waxed_weathered_copper": "lime_terracotta",
    "waxed_oxidized_copper": "cyan_wool",
    "cut_copper": "copper_block",
    "exposed_cut_copper": "copper_block",
    "weathered_cut_copper": "lime_terracotta",
    "oxidized_cut_copper": "cyan_wool",
    # Candles fall back to wool of their color (plain candle = beeswax yellow)
    "candle": "yellow_wool",
}

_unknown_reported: set[str] = set()


@cache
def _load_colors() -> dict[str, RGB]:
    raw = json.loads(_COLORS_PATH.read_text())
    return {name: (int(r), int(g), int(b)) for name, (r, g, b) in raw.items()}


def _normalize(name: str) -> str:
    name = name.removeprefix("minecraft:")
    for prefix in _STRIP_PREFIXES:
        if name.startswith(prefix):
            name = name[len(prefix):]
            break
    # Chain rewrites (up to a few hops) so e.g. redstone_wall_torch → redstone_torch → redstone_block.
    for _ in range(4):
        if name in _PARENT_REWRITES:
            name = _PARENT_REWRITES[name]
            continue
        break
    wool_match = _color_prefix_fallback(name)
    if wool_match:
        return wool_match
    for suffix, replacement in _SUFFIX_REWRITES:
        if name.endswith(suffix):
            return name[: -len(suffix)] + replacement
    for suffix in _STRIP_SUFFIXES:
        if name.endswith(suffix):
            stripped = name[: -len(suffix)]
            return _PARENT_REWRITES.get(stripped, stripped)
    return name


def _color_prefix_fallback(name: str) -> str | None:
    for color in _COLORS_16:
        prefix = f"{color}_"
        if not name.startswith(prefix):
            continue
        rest = name[len(prefix):]
        if rest in _COLOR_WOOL_PATTERNS:
            return f"{color}_wool"
        if rest in _COLOR_CONCRETE_PATTERNS:
            return f"{color}_concrete"
    return None


def _hashed_color(name: str) -> RGB:
    digest = hashlib.md5(name.encode()).digest()
    hue = digest[0] / 255.0
    r, g, b = colorsys.hls_to_rgb(hue, 0.55, 0.45)
    return int(r * 255), int(g * 255), int(b * 255)


def color_for(name: str) -> RGB:
    colors = _load_colors()
    raw = name.removeprefix("minecraft:")
    if raw in colors:
        return colors[raw]

    normalized = _normalize(name)
    if normalized in colors:
        return colors[normalized]

    base = normalized
    if base + "_planks" in colors:
        return colors[base + "_planks"]
    if base.endswith("_log") and base.replace("_log", "_planks") in colors:
        return colors[base.replace("_log", "_planks")]

    if name not in _unknown_reported:
        _unknown_reported.add(name)
        print(f"[palette] unknown block, using hashed color: {name}", file=sys.stderr)
    return _hashed_color(name)
