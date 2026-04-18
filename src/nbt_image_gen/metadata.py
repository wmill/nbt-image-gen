"""Derive metadata (bounding box, base/ground heuristic, histogram) from a Structure."""

from __future__ import annotations

from collections import Counter

import numpy as np

from .loader import AIR, Structure


def non_air_bbox(grid: np.ndarray) -> dict | None:
    coords = np.argwhere(grid != AIR)
    if coords.size == 0:
        return None
    mn = coords.min(axis=0)
    mx = coords.max(axis=0)
    return {
        "min_x": int(mn[0]),
        "min_y": int(mn[1]),
        "min_z": int(mn[2]),
        "max_x": int(mx[0]),
        "max_y": int(mx[1]),
        "max_z": int(mx[2]),
    }


def has_base(grid: np.ndarray, bbox: dict | None) -> dict:
    if bbox is None:
        return {"has_base": False, "reason": "structure is empty", "bottom_fill": 0.0, "median_fill": 0.0}

    sub = grid[
        bbox["min_x"] : bbox["max_x"] + 1,
        bbox["min_y"] : bbox["max_y"] + 1,
        bbox["min_z"] : bbox["max_z"] + 1,
    ]
    footprint = sub.shape[0] * sub.shape[2]
    if footprint == 0:
        return {"has_base": False, "reason": "empty footprint", "bottom_fill": 0.0, "median_fill": 0.0}

    layer_fills = [float((sub[:, y, :] != AIR).sum() / footprint) for y in range(sub.shape[1])]
    bottom_fill = layer_fills[0]
    median_fill = float(np.median(layer_fills))

    verdict = bottom_fill >= 0.85 and bottom_fill > median_fill * 1.3
    if verdict:
        reason = f"bottom layer {bottom_fill:.0%} filled vs median {median_fill:.0%} — likely has base"
    else:
        reason = f"bottom layer {bottom_fill:.0%} filled vs median {median_fill:.0%} — likely sits on ground"

    return {
        "has_base": verdict,
        "reason": reason,
        "bottom_fill": round(bottom_fill, 3),
        "median_fill": round(median_fill, 3),
    }


def block_histogram(structure: Structure, top_n: int = 10) -> list[dict]:
    grid = structure.grid
    palette = structure.palette
    counts: Counter[str] = Counter()
    unique, n = np.unique(grid, return_counts=True)
    for state, count in zip(unique.tolist(), n.tolist()):
        if state == AIR:
            continue
        counts[palette[state]] += int(count)
    total = sum(counts.values())
    items = counts.most_common(top_n)
    return [
        {"name": name, "count": count, "fraction": round(count / total, 3) if total else 0.0}
        for name, count in items
    ]


def build_metadata(structure: Structure, source_path: str | None = None) -> dict:
    bbox = non_air_bbox(structure.grid)
    base_info = has_base(structure.grid, bbox)
    hist = block_histogram(structure, top_n=10)
    w, h, d = structure.size
    total_blocks = int((structure.grid != AIR).sum())

    return {
        "source": source_path,
        "size": {"width": w, "height": h, "depth": d},
        "non_air_block_count": total_blocks,
        "non_air_bbox": bbox,
        "placement": base_info,
        "top_blocks": hist,
    }
