"""Resolve pre-1.13 numeric block IDs (MCEdit .schematic format) to modern block names."""

from __future__ import annotations

COLORS_16 = [
    "white", "orange", "magenta", "light_blue",
    "yellow", "lime", "pink", "gray",
    "light_gray", "cyan", "purple", "blue",
    "brown", "green", "red", "black",
]

WOODS_OLD = ["oak", "spruce", "birch", "jungle"]
WOODS_NEW = ["acacia", "dark_oak"]
WOODS_ALL = WOODS_OLD + WOODS_NEW

STONE_SLAB_MATERIALS = [
    "smooth_stone", "sandstone", "oak_planks", "cobblestone",
    "bricks", "stone_bricks", "nether_bricks", "quartz_block",
]

_SIMPLE: dict[int, str] = {
    0: "air",
    1: "stone",
    2: "grass_block",
    4: "cobblestone",
    7: "bedrock",
    8: "water", 9: "water",
    10: "lava", 11: "lava",
    13: "gravel",
    14: "gold_ore", 15: "iron_ore", 16: "coal_ore",
    20: "glass",
    21: "lapis_ore", 22: "lapis_block",
    23: "dispenser",
    25: "note_block",
    27: "golden_rail", 28: "detector_rail", 66: "rail",
    30: "cobweb",
    32: "dead_bush", 31: "grass",
    37: "yellow_wool", 38: "red_wool", 39: "brown_mushroom", 40: "red_mushroom",
    55: "redstone_block", 59: "wheat", 63: "oak_planks", 68: "oak_planks",
    69: "cobblestone", 75: "redstone_torch", 83: "bamboo",
    90: "obsidian", 92: "white_wool", 93: "redstone_block", 94: "redstone_block",
    97: "stone", 99: "brown_wool", 100: "red_wool", 104: "oak_planks", 105: "oak_planks",
    106: "oak_leaves", 111: "lime_wool", 115: "red_wool", 119: "obsidian",
    127: "oak_planks", 132: "oak_planks", 141: "oak_planks", 142: "oak_planks",
    144: "stone", 147: "gold_block", 148: "iron_block",
    149: "redstone_block", 150: "redstone_block", 157: "golden_rail",
    175: "yellow_wool", 176: "white_wool", 177: "white_wool", 178: "redstone_block",
    181: "red_sandstone", 182: "red_sandstone",
    198: "end_stone", 199: "purple_wool", 200: "purple_wool",
    201: "purpur_block", 202: "purpur_block", 203: "purpur_block", 204: "purpur_block",
    205: "purpur_block", 206: "end_stone_bricks",
    207: "wheat", 208: "dirt_path", 209: "end_stone",
    210: "red_sandstone", 211: "red_sandstone",
    212: "ice", 213: "magma_block", 214: "nether_bricks",
    215: "red_nether_bricks", 216: "bone_block",
    217: "white_wool",
    218: "observer",
    33: "piston", 29: "sticky_piston", 34: "piston_head",
    41: "gold_block", 42: "iron_block",
    45: "bricks",
    26: "red_wool",  # bed
    46: "tnt", 47: "bookshelf", 48: "mossy_cobblestone", 49: "obsidian",
    50: "torch", 51: "fire", 52: "spawner",
    53: "oak_stairs", 54: "chest",
    56: "diamond_ore", 57: "diamond_block", 58: "crafting_table",
    60: "farmland", 61: "furnace", 62: "furnace",
    64: "oak_door", 65: "ladder", 67: "cobblestone_stairs",
    70: "stone_pressure_plate", 71: "iron_door", 72: "oak_pressure_plate",
    73: "redstone_ore", 74: "redstone_ore", 76: "redstone_torch",
    77: "stone_button", 78: "snow", 79: "ice", 80: "snow_block",
    81: "cactus", 82: "clay",
    84: "jukebox", 85: "oak_fence", 86: "pumpkin",
    87: "netherrack", 88: "soul_sand", 89: "glowstone",
    91: "jack_o_lantern",
    96: "oak_trapdoor",
    101: "iron_bars", 102: "glass_pane", 103: "melon",
    107: "oak_fence_gate", 108: "brick_stairs", 109: "stone_brick_stairs",
    110: "mycelium",
    112: "nether_bricks", 113: "nether_brick_fence", 114: "nether_brick_stairs",
    116: "enchanting_table", 117: "brewing_stand", 118: "cauldron",
    120: "end_portal_frame", 121: "end_stone", 122: "dragon_egg",
    123: "redstone_lamp", 124: "redstone_lamp",
    128: "sandstone_stairs", 129: "emerald_ore", 130: "ender_chest",
    131: "tripwire_hook", 133: "emerald_block",
    134: "spruce_stairs", 135: "birch_stairs", 136: "jungle_stairs",
    137: "command_block", 138: "beacon", 139: "cobblestone_wall",
    140: "flower_pot",
    143: "oak_button", 145: "anvil", 146: "trapped_chest",
    151: "daylight_detector", 152: "redstone_block",
    153: "nether_quartz_ore", 154: "hopper",
    155: "quartz_block", 156: "quartz_stairs", 158: "dropper",
    163: "acacia_stairs", 164: "dark_oak_stairs",
    165: "slime_block", 166: "barrier", 167: "iron_trapdoor",
    168: "prismarine", 169: "sea_lantern", 170: "hay_block",
    172: "terracotta", 173: "coal_block", 174: "packed_ice",
    179: "red_sandstone", 180: "red_sandstone_stairs",
    183: "spruce_fence_gate", 184: "birch_fence_gate",
    185: "jungle_fence_gate", 186: "dark_oak_fence_gate", 187: "acacia_fence_gate",
    188: "spruce_fence", 189: "birch_fence",
    190: "jungle_fence", 191: "dark_oak_fence", 192: "acacia_fence",
    193: "spruce_door", 194: "birch_door",
    195: "jungle_door", 196: "acacia_door", 197: "dark_oak_door",
}


def _build_variants() -> dict[tuple[int, int], str]:
    v: dict[tuple[int, int], str] = {}

    # 1 (stone)
    for i, n in enumerate(["stone", "granite", "polished_granite", "diorite", "polished_diorite", "andesite", "polished_andesite"]):
        v[(1, i)] = n

    # 3 (dirt)
    for i, n in enumerate(["dirt", "coarse_dirt", "podzol"]):
        v[(3, i)] = n

    # 5 (planks)
    for i, w in enumerate(WOODS_ALL):
        v[(5, i)] = f"{w}_planks"

    # 12 (sand)
    v[(12, 0)] = "sand"
    v[(12, 1)] = "red_sand"

    # 17 (log): low 2 bits = wood type, high bits = axis — ignore axis
    for w_idx, w in enumerate(WOODS_OLD):
        for high in range(4):
            v[(17, w_idx + (high << 2))] = f"{w}_log"

    # 18 (leaves): low 2 bits = wood type, high bits = decay flags
    for w_idx, w in enumerate(WOODS_OLD):
        for high in range(4):
            v[(18, w_idx + (high << 2))] = f"{w}_leaves"

    # 24 (sandstone)
    for i, n in enumerate(["sandstone", "chiseled_sandstone", "smooth_sandstone"]):
        v[(24, i)] = n

    # 35 (wool)
    for i, c in enumerate(COLORS_16):
        v[(35, i)] = f"{c}_wool"

    # 43/44 (stone slab materials) — bit 3 is the top-half flag, low 3 bits are material
    for flag in (0, 8):
        for i, m in enumerate(STONE_SLAB_MATERIALS):
            v[(43, i + flag)] = m
            v[(44, i + flag)] = m

    # 95 (stained glass)
    for i, c in enumerate(COLORS_16):
        v[(95, i)] = f"{c}_stained_glass"

    # 98 (stonebrick)
    for i, n in enumerate(["stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks", "chiseled_stone_bricks"]):
        v[(98, i)] = n

    # 125/126 (wooden slabs) — bit 3 is top-half flag
    for flag in (0, 8):
        for i, w in enumerate(WOODS_ALL):
            v[(125, i + flag)] = f"{w}_planks"
            v[(126, i + flag)] = f"{w}_planks"

    # 159 (colored terracotta, previously "stained hardened clay")
    for i, c in enumerate(COLORS_16):
        v[(159, i)] = f"{c}_terracotta"

    # 160 (stained glass pane)
    for i, c in enumerate(COLORS_16):
        v[(160, i)] = f"{c}_stained_glass"

    # 161 (leaves2): low bit = 0=acacia, 1=dark_oak
    for high in range(4):
        v[(161, 0 + (high << 2))] = "acacia_leaves"
        v[(161, 1 + (high << 2))] = "dark_oak_leaves"

    # 162 (log2)
    for high in range(4):
        v[(162, 0 + (high << 2))] = "acacia_log"
        v[(162, 1 + (high << 2))] = "dark_oak_log"

    # 168 (prismarine)
    for i, n in enumerate(["prismarine", "prismarine_bricks", "dark_prismarine"]):
        v[(168, i)] = n

    # 171 (carpet — reuse wool colors)
    for i, c in enumerate(COLORS_16):
        v[(171, i)] = f"{c}_wool"

    # 219–234 (colored shulker boxes) and 235–250 (glazed terracotta):
    # the data byte is a facing/rotation, not a material. Register all 16 data
    # values per id so the lookup succeeds regardless of orientation.
    for i, c in enumerate(COLORS_16):
        for d in range(16):
            v[(219 + i, d)] = f"{c}_shulker_box"
            v[(235 + i, d)] = f"{c}_glazed_terracotta"

    # 251 (concrete), 252 (concrete_powder) — data value is the color index
    for i, c in enumerate(COLORS_16):
        v[(251, i)] = f"{c}_concrete"
        v[(252, i)] = f"{c}_concrete_powder"

    return v


_VARIANTS = _build_variants()


def resolve_legacy(block_id: int, data: int) -> str:
    """Return a modern block name (minecraft: prefixed) for a legacy id+data pair."""
    for key in ((block_id, data), (block_id, data & 0x0f)):
        name = _VARIANTS.get(key)
        if name:
            return f"minecraft:{name}"

    name = _SIMPLE.get(block_id)
    if name:
        return f"minecraft:{name}"

    return f"minecraft:legacy_{block_id}_{data}"
