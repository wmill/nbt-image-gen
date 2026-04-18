"""Load Minecraft Structure Block NBT files into a numpy voxel grid."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import nbtlib
import numpy as np

AIR_NAMES = frozenset({"minecraft:air", "minecraft:cave_air", "minecraft:void_air"})
AIR = -1


@dataclass
class Structure:
    size: tuple[int, int, int]
    palette: list[str]
    grid: np.ndarray


def _unwrap(nbt_file) -> nbtlib.Compound:
    if "size" in nbt_file:
        return nbt_file
    if "" in nbt_file:
        return nbt_file[""]
    raise ValueError("NBT file has no recognizable structure root")


def load_structure(path: Path | str) -> Structure:
    path = Path(path)
    nbt_file = nbtlib.load(str(path))
    root = _unwrap(nbt_file)

    size_tag = root["size"]
    size: tuple[int, int, int] = (int(size_tag[0]), int(size_tag[1]), int(size_tag[2]))
    w, h, d = size

    palette = [str(entry["Name"]) for entry in root["palette"]]

    grid = np.full((w, h, d), AIR, dtype=np.int16)
    air_states = {i for i, name in enumerate(palette) if name in AIR_NAMES}

    for block in root["blocks"]:
        x, y, z = int(block["pos"][0]), int(block["pos"][1]), int(block["pos"][2])
        state = int(block["state"])
        if state in air_states:
            continue
        grid[x, y, z] = state

    return Structure(size=size, palette=palette, grid=grid)
