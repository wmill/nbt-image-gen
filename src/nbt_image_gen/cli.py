"""CLI: render NBT structures to orthographic PNGs + metadata JSON."""

from __future__ import annotations

import json
from pathlib import Path

import typer

from .loader import SUPPORTED_EXTENSIONS, load_structure
from .metadata import build_metadata
from .renderer import render_isometric, render_isometric_views, render_side, render_top

app = typer.Typer(add_completion=False, help=__doc__)

SIDE_DIRECTIONS = ("north", "south", "east", "west")


def _process_one(
    path: Path, out_root: Path, scale: int, iso_scale: int, iso4: bool = False, prefix: str = ""
) -> None:
    structure = load_structure(path)
    target = out_root / path.stem
    target.mkdir(parents=True, exist_ok=True)

    if iso4:
        for corner, img in render_isometric_views(structure, scale=iso_scale).items():
            img.save(target / f"iso_{corner}.png")
        typer.echo(f"{prefix}\u2713 {path.name} \u2192 {target}")
        return

    render_top(structure, scale=scale).save(target / "top.png")
    for direction in SIDE_DIRECTIONS:
        render_side(structure, direction, scale=scale).save(target / f"{direction}.png")
    render_isometric(structure, scale=iso_scale).save(target / "iso.png")

    meta = build_metadata(structure, source_path=str(path))
    (target / "meta.json").write_text(json.dumps(meta, indent=2))

    typer.echo(f"{prefix}\u2713 {path.name} \u2192 {target}")


@app.command()
def main(
    input: Path = typer.Argument(..., exists=True, help="A structure file (.nbt/.schematic/.schem) or a directory"),
    out: Path = typer.Option(Path("nbt-out"), "--out", "-o", help="Output directory"),
    scale: int = typer.Option(8, "--scale", help="Pixels per block for orthographic views"),
    iso_scale: int = typer.Option(6, "--iso-scale", help="Pixels per projection unit for isometric view"),
    iso4: bool = typer.Option(
        False, "--iso4", help="Render only 4 isometric views (SE/NE/NW/SW), skipping orthographic views and meta.json"
    ),
) -> None:
    """Render orthographic projections + metadata for Minecraft structure files."""
    out.mkdir(parents=True, exist_ok=True)

    if input.is_file():
        files = [input]
    else:
        files = sorted(
            f for f in input.iterdir()
            if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
        )
        if not files:
            typer.echo(f"No supported structure files found in {input}", err=True)
            raise typer.Exit(code=1)

    total = len(files)
    for i, f in enumerate(files, 1):
        prefix = f"[{i}/{total}] " if total > 1 else ""
        try:
            _process_one(f, out, scale=scale, iso_scale=iso_scale, iso4=iso4, prefix=prefix)
        except Exception as e:
            typer.echo(f"{prefix}\u2717 {f.name}: {e}", err=True)


if __name__ == "__main__":
    app()
