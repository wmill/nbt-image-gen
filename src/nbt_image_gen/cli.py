"""CLI: render NBT structures to orthographic PNGs + metadata JSON."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from .loader import load_structure
from .metadata import build_metadata
from .renderer import render_isometric, render_side, render_top

app = typer.Typer(add_completion=False, help=__doc__)

SIDE_DIRECTIONS = ("north", "south", "east", "west")


def _process_one(path: Path, out_root: Path, scale: int, iso_scale: int) -> None:
    structure = load_structure(path)
    target = out_root / path.stem
    target.mkdir(parents=True, exist_ok=True)

    render_top(structure, scale=scale).save(target / "top.png")
    for direction in SIDE_DIRECTIONS:
        render_side(structure, direction, scale=scale).save(target / f"{direction}.png")
    render_isometric(structure, scale=iso_scale).save(target / "iso.png")

    meta = build_metadata(structure, source_path=str(path))
    (target / "meta.json").write_text(json.dumps(meta, indent=2))

    typer.echo(f"\u2713 {path.name} \u2192 {target}")


@app.command()
def main(
    input: Path = typer.Argument(..., exists=True, help="An .nbt file or a directory of .nbt files"),
    out: Path = typer.Option(Path("nbt-out"), "--out", "-o", help="Output directory"),
    scale: int = typer.Option(8, "--scale", help="Pixels per block for orthographic views"),
    iso_scale: int = typer.Option(6, "--iso-scale", help="Pixels per projection unit for isometric view"),
) -> None:
    """Render orthographic projections + metadata for Minecraft NBT structures."""
    out.mkdir(parents=True, exist_ok=True)

    if input.is_file():
        files = [input]
    else:
        files = sorted(input.glob("*.nbt"))
        if not files:
            typer.echo(f"No .nbt files found in {input}", err=True)
            raise typer.Exit(code=1)

    for f in files:
        try:
            _process_one(f, out, scale=scale, iso_scale=iso_scale)
        except Exception as e:
            typer.echo(f"\u2717 {f.name}: {e}", err=True)


if __name__ == "__main__":
    app()
