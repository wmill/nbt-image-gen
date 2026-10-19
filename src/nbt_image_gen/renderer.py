"""Orthographic and isometric renderers for voxel grids."""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from .loader import AIR, AIR_NAMES, Structure, rotate_y
from .palette import color_for

# rot90 about Y moves the fixed SE camera around the structure in this order.
ISO_CORNERS = ("se", "ne", "nw", "sw")


def _build_palette_rgb(structure: Structure) -> np.ndarray:
    arr = np.zeros((len(structure.palette), 3), dtype=np.uint8)
    for i, name in enumerate(structure.palette):
        if name in AIR_NAMES:
            continue
        arr[i] = color_for(name)
    return arr


def _first_hit(grid: np.ndarray, axis: int, reverse: bool) -> np.ndarray:
    g = np.flip(grid, axis=axis) if reverse else grid
    mask = g != AIR
    idx = mask.argmax(axis=axis)
    hit = mask.any(axis=axis)
    idx_exp = np.expand_dims(idx, axis=axis)
    values = np.take_along_axis(g, idx_exp, axis=axis).squeeze(axis=axis)
    return np.where(hit, values, AIR)


def _slice_to_rgba(slice_2d: np.ndarray, palette_rgb: np.ndarray) -> np.ndarray:
    h, w = slice_2d.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    air_mask = slice_2d == AIR
    safe_idx = np.where(air_mask, 0, slice_2d)
    rgba[..., :3] = palette_rgb[safe_idx]
    rgba[..., 3] = np.where(air_mask, 0, 255)
    return rgba


def _to_pil(rgba: np.ndarray, scale: int) -> Image.Image:
    img = Image.fromarray(rgba, mode="RGBA")
    if scale != 1:
        img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    return img


def render_top(structure: Structure, scale: int = 8) -> Image.Image:
    palette_rgb = _build_palette_rgb(structure)
    slice_xz = _first_hit(structure.grid, axis=1, reverse=True)  # (W, D)
    img_slice = slice_xz.T  # (D, W), row=z (0=north=top), col=x (0=west=left)
    return _to_pil(_slice_to_rgba(img_slice, palette_rgb), scale)


def render_side(structure: Structure, direction: str, scale: int = 8) -> Image.Image:
    palette_rgb = _build_palette_rgb(structure)
    grid = structure.grid

    if direction == "north":
        # Observer north (+Z scan). Facing south: east (+X) appears LEFT.
        slice_xy = _first_hit(grid, axis=2, reverse=False)  # (W, H)
        img_slice = slice_xy.T[::-1, ::-1]  # (H, W), flip y (ground at bottom), flip x (east on left)
    elif direction == "south":
        # Observer south (-Z scan). Facing north: east (+X) appears RIGHT.
        slice_xy = _first_hit(grid, axis=2, reverse=True)  # (W, H)
        img_slice = slice_xy.T[::-1, :]  # (H, W)
    elif direction == "east":
        # Observer east (-X scan). Facing west: north (-Z) appears RIGHT.
        slice_zy = _first_hit(grid, axis=0, reverse=True)  # (H, D)
        img_slice = slice_zy[::-1, ::-1]  # (H, D)
    elif direction == "west":
        # Observer west (+X scan). Facing east: south (+Z) appears RIGHT.
        slice_zy = _first_hit(grid, axis=0, reverse=False)  # (H, D)
        img_slice = slice_zy[::-1, :]  # (H, D)
    else:
        raise ValueError(f"unknown direction: {direction}")

    return _to_pil(_slice_to_rgba(img_slice, palette_rgb), scale)


def render_isometric_views(structure: Structure, scale: int = 6) -> dict[str, Image.Image]:
    """Isometric renders from all four compass corners, keyed by corner name."""
    return {
        corner: render_isometric(rotate_y(structure, k), scale=scale)
        for k, corner in enumerate(ISO_CORNERS)
    }


def render_isometric(structure: Structure, scale: int = 6) -> Image.Image:
    """2:1 pixel-art isometric projection.

    +X goes right-and-down on screen; +Z goes left-and-down; +Y goes up.
    Visible faces per cube: top (+Y), left (+Z), right (+X).
    """
    palette_rgb = _build_palette_rgb(structure)
    grid = structure.grid
    W, H, D = grid.shape

    img_w_units = 2 * (W + D)
    img_h_units = W + D + 2 * H
    off_x = 2 * D
    off_y = 2 * H

    img = Image.new("RGBA", (img_w_units * scale, img_h_units * scale), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    def project(px: float, py: float, pz: float) -> tuple[int, int]:
        sx = (px - pz) * 2 + off_x
        sy = (px + pz) - 2 * py + off_y
        return int(sx * scale), int(sy * scale)

    def is_air(nx: int, ny: int, nz: int) -> bool:
        if not (0 <= nx < W and 0 <= ny < H and 0 <= nz < D):
            return True
        return int(grid[nx, ny, nz]) == AIR

    # Paint back to front for the +X/+Y/+Z camera. Faces within a y layer
    # can overlap too, so both horizontal axes must also increase.
    for y in range(H):
        for z in range(D):
            for x in range(W):
                state = int(grid[x, y, z])
                if state == AIR:
                    continue
                r, g, b = (int(v) for v in palette_rgb[state])
                top_c = (r, g, b, 255)
                left_c = (int(r * 0.85), int(g * 0.85), int(b * 0.85), 255)
                right_c = (int(r * 0.65), int(g * 0.65), int(b * 0.65), 255)

                bbl = project(x, y, z)
                bbr = project(x + 1, y, z)
                bfl = project(x, y, z + 1)
                bfr = project(x + 1, y, z + 1)
                tbl = project(x, y + 1, z)
                tbr = project(x + 1, y + 1, z)
                tfl = project(x, y + 1, z + 1)
                tfr = project(x + 1, y + 1, z + 1)

                if is_air(x, y + 1, z):
                    draw.polygon([tbl, tbr, tfr, tfl], fill=top_c)
                if is_air(x, y, z + 1):
                    draw.polygon([bfl, bfr, tfr, tfl], fill=left_c)
                if is_air(x + 1, y, z):
                    draw.polygon([bbr, bfr, tfr, tbr], fill=right_c)

    return img
