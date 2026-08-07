"""Load Minecraft structure files (.nbt, .schematic, .schem) into a numpy voxel grid."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import nbtlib
import numpy as np

from .legacy_ids import resolve_legacy

AIR_NAMES = frozenset({"minecraft:air", "minecraft:cave_air", "minecraft:void_air"})
AIR = -1

SUPPORTED_EXTENSIONS = (".nbt", ".schematic", ".schem")


@dataclass
class Structure:
    size: tuple[int, int, int]
    palette: list[str]
    grid: np.ndarray


def rotate_y(structure: Structure, k: int) -> Structure:
    """Rotate the structure k*90° about the Y axis (in the x/z plane)."""
    grid = np.rot90(structure.grid, k=k, axes=(0, 2)).copy()
    w, h, d = grid.shape
    return Structure(size=(w, h, d), palette=structure.palette, grid=grid)


def load_structure(path: Path | str) -> Structure:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".nbt":
        return _load_vanilla_nbt(path)
    if suffix == ".schematic":
        return _load_mcedit_schematic(path)
    if suffix == ".schem":
        return _load_sponge_schem(path)
    raise ValueError(f"Unsupported extension: {suffix}")


def _unwrap(nbt_file, require_key: str) -> nbtlib.Compound:
    if require_key in nbt_file:
        return nbt_file
    if "" in nbt_file and require_key in nbt_file[""]:
        return nbt_file[""]
    if "Schematic" in nbt_file and require_key in nbt_file["Schematic"]:
        return nbt_file["Schematic"]
    raise ValueError(f"NBT file missing expected key: {require_key}")


def _mark_air(grid: np.ndarray, palette: list[str]) -> np.ndarray:
    for i, name in enumerate(palette):
        if name in AIR_NAMES:
            grid = np.where(grid == i, AIR, grid)
    return grid.astype(np.int16)


# ---- Vanilla Structure Block (.nbt) ----


def _load_vanilla_nbt(path: Path) -> Structure:
    nbt_file = nbtlib.load(str(path))
    root = _unwrap(nbt_file, "size")

    size_tag = root["size"]
    size = (int(size_tag[0]), int(size_tag[1]), int(size_tag[2]))
    w, h, d = size

    palette = [str(entry["Name"]) for entry in root["palette"]]
    grid = np.full((w, h, d), AIR, dtype=np.int16)
    air_states = {i for i, n in enumerate(palette) if n in AIR_NAMES}

    for block in root["blocks"]:
        x, y, z = int(block["pos"][0]), int(block["pos"][1]), int(block["pos"][2])
        state = int(block["state"])
        if state in air_states:
            continue
        grid[x, y, z] = state

    return Structure(size=size, palette=palette, grid=grid)


# ---- MCEdit classic .schematic (numeric ids + data, gzipped NBT) ----


def _load_mcedit_schematic(path: Path) -> Structure:
    nbt_file = nbtlib.load(str(path))
    root = _unwrap(nbt_file, "Blocks")

    W = int(root["Width"])
    H = int(root["Height"])
    L = int(root["Length"])

    blocks_low = np.asarray(root["Blocks"], dtype=np.int8).view(np.uint8).astype(np.uint16)
    data_bytes = np.asarray(root["Data"], dtype=np.int8).view(np.uint8).astype(np.uint16)

    if "AddBlocks" in root:
        add = np.asarray(root["AddBlocks"], dtype=np.int8).view(np.uint8)
        high = np.zeros(len(add) * 2, dtype=np.uint16)
        high[0::2] = add & 0x0F
        high[1::2] = (add >> 4) & 0x0F
        high = high[: len(blocks_low)]
        block_ids = (high << 8) | blocks_low
    else:
        block_ids = blocks_low

    combined = (block_ids.astype(np.uint32) << 8) | data_bytes.astype(np.uint32)
    unique_combos, inverse = np.unique(combined, return_inverse=True)

    palette: list[str] = []
    for combo in unique_combos.tolist():
        bid = combo >> 8
        dv = combo & 0xFF
        palette.append(resolve_legacy(bid, dv))

    grid_hlw = inverse.reshape((H, L, W))  # (y, z, x)
    grid = grid_hlw.transpose(2, 0, 1).astype(np.int16)  # (x, y, z)
    grid = _mark_air(grid, palette)

    return Structure(size=(W, H, L), palette=palette, grid=grid)


# ---- Sponge Schematic .schem (string palette + varint block data) ----


def _decode_varints(raw: bytes) -> np.ndarray:
    values: list[int] = []
    i = 0
    n = len(raw)
    while i < n:
        value = 0
        shift = 0
        while True:
            b = raw[i]
            i += 1
            value |= (b & 0x7F) << shift
            if (b & 0x80) == 0:
                break
            shift += 7
        values.append(value)
    return np.asarray(values, dtype=np.int32)


def _load_sponge_schem(path: Path) -> Structure:
    nbt_file = nbtlib.load(str(path))
    # v3 wraps everything under "Schematic"; v1/v2 use root
    root = _unwrap(nbt_file, "Width")

    W = int(root["Width"])
    H = int(root["Height"])
    L = int(root["Length"])

    # v3 nests the palette and block data under "Blocks"
    block_container = root["Blocks"] if "Blocks" in root and isinstance(root["Blocks"], nbtlib.Compound) else root

    palette_map = block_container["Palette"]
    # Sort palette entries by their integer index so `palette[i]` matches the BlockData encoding
    entries = sorted(((str(name), int(idx)) for name, idx in palette_map.items()), key=lambda kv: kv[1])
    max_idx = entries[-1][1] if entries else -1
    palette: list[str] = ["minecraft:air"] * (max_idx + 1)
    for name, idx in entries:
        palette[idx] = _strip_blockstate(name)

    data_key = "Data" if "Data" in block_container else "BlockData"
    raw = np.asarray(block_container[data_key], dtype=np.int8).view(np.uint8).tobytes()
    indices = _decode_varints(raw)
    expected = W * H * L
    if indices.size != expected:
        raise ValueError(f"BlockData length {indices.size} != W*H*L {expected}")

    grid_hlw = indices.reshape((H, L, W))  # (y, z, x)
    grid = grid_hlw.transpose(2, 0, 1).astype(np.int16)  # (x, y, z)
    grid = _mark_air(grid, palette)

    return Structure(size=(W, H, L), palette=palette, grid=grid)


def _strip_blockstate(name: str) -> str:
    """Drop the `[prop=val,...]` suffix from a Sponge palette key."""
    bracket = name.find("[")
    return name[:bracket] if bracket != -1 else name
