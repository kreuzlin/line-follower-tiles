# Line follower puzzle tiles

Parametric [OpenSCAD](https://openscad.org) model of 3D-printed puzzle floor tiles for
robot line-follower courses. The tiles have the same puzzle connectors, grid and line
width as the original `Puzzle_Straight` / `Puzzle_Turn` models, so they fit tiles
printed from those, and come with 17 line patterns. New patterns take a few lines.

![All tiles](tiles/overview.png)

## Dimensions

| | |
|---|---|
| Tile (incl. tabs) | 218.88 x 218.88 mm |
| Grid pitch | 192 mm |
| Plate | 3.9 mm, white |
| Line | 28.8 mm wide, black, **0.4 mm raised** (2 layers at 0.2 mm) |
| Play between tiles | 0.48 mm |

The line always leaves a tile at an edge centre, at a right angle, so every tile fits
every other tile in any rotation.

## Quick start: print a tile

1. Pick a tile in [`tiles/`](tiles), e.g. `tiles/curve/curve.3mf`.
2. Open the 3MF in Bambu Studio (X2D): part `base` = filament 1 (white),
   part `line` = filament 2 (black, matte if possible). **Do not scale.**
3. Put both filaments on the main nozzle and slice.

Details, fallback via STLs and fast settings: [docs/printing.md](docs/printing.md).

## Documentation

- [docs/printing.md](docs/printing.md): printing on the Bambu Lab X2D
- [docs/new-pattern.md](docs/new-pattern.md): add a pattern, design rules
- [docs/geometry.md](docs/geometry.md): geometry specification with sketch
- [docs/adr/](docs/adr): architecture decision records
- [Open issues](https://github.com/kreuzlin/line-follower-tiles/issues): test prints, open decisions

## Repository layout

| Path | Content |
|---|---|
| `scad/line_follower_tile.scad` | main model, Customizer parameters |
| `scad/patterns.scad` | pattern library |
| `scad/lib/` | outline, turtle and stroke, tile parts |
| `scad/overview.scad` | all tiles side by side |
| `scripts/export.sh` | export STLs, PNGs, overview with the OpenSCAD CLI |
| `scripts/make_3mf.py` | Bambu Studio 3MF per tile |
| `scripts/check_tiles.py` | checks against spec, reference, design rules, fit |
| `tiles/<name>/` | print files: `<name>_base.stl`, `<name>_line.stl`, `<name>.3mf`, `<name>.png` |
| `reference/` | earlier Python generator and its tiles (test reference, unchanged) |

## Building

Requirements: OpenSCAD 2025 or newer with the Manifold backend (macOS:
`brew install --cask openscad`), Python 3.10+.

```sh
make venv        # Python packages into .venv
make             # export all tiles to out/, check, build 3MFs
make publish     # same, then copy to tiles/ (only if the check passes)
make inlay       # flush-inlay variant into out/inlay
```

Single tile, other parameters:

```sh
scripts/export.sh curve wave
OPENSCAD_ARGS="-D tab_grow=0.1" scripts/export.sh -o out/tight
openscad -D 'pattern="loop"' -D 'part="line"' -o loop_line.stl scad/line_follower_tile.scad
```

## License

Not decided yet, all rights reserved; see [LICENSE](LICENSE) and [issue #8](https://github.com/kreuzlin/line-follower-tiles/issues/8).
