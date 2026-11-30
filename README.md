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
| Plate | 3.8 mm (19 layers of 0.2 mm), white |
| Line | 28.8 mm wide, black, 2 layers (0.4 mm): **1 layer inlaid** in the plate, **1 layer (0.2 mm) raised**; total height 4.0 mm |
| Play between tiles | 0.48 mm |

One colour change per tile (ADR 0011). The line always leaves a tile at an edge centre, at a right angle, so every tile fits
every other tile in any rotation.

## Quick start: print a tile

1. Pick a tile in [`tiles/`](tiles), e.g. `tiles/curve/curve.3mf`.
2. Open it in Bambu Studio. Printer (X2D 0.4), filaments (white / black PLA on the main
   nozzle), plate (Textured PEI) and print settings are already set in the file.
3. Slice and print. **Do not scale.**

Details and the fallback via STLs: [docs/printing.md](docs/printing.md).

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
| `scripts/check_3mf.py` | checks the print settings embedded in the 3MFs |
| `scripts/make_print_profile.py` | builds the embedded Bambu Studio settings from the system profiles (macOS) |
| `profiles/` | embedded project settings (X2D, Generic PLA) and how they were made |
| `tiles/<name>/` | print files: `<name>_base.stl`, `<name>_line.stl`, `<name>.3mf`, `<name>.png` |
| `reference/` | earlier Python generator and its tiles (test reference, unchanged) |

## Building

Requirements: OpenSCAD 2025 or newer with the Manifold backend (macOS:
`brew install --cask openscad`), Python 3.10+.

```sh
make venv        # Python packages into .venv
make             # export all tiles to out/, check, build and check 3MFs
make publish     # same, then copy to tiles/ (only if the check passes)
make raised      # variant: line fully on top (0.4 mm step) into out/raised
make inlay       # variant: flush line into out/inlay
make profile     # rebuild profiles/ from Bambu Studio (macOS, Bambu Studio installed)
```

Single tile, other parameters:

```sh
scripts/export.sh curve wave
OPENSCAD_ARGS="-D tab_grow=0.1" scripts/export.sh -o out/tight
OPENSCAD_ARGS="-D line_inlay_layers=0 -D line_raised_layers=2" scripts/export.sh -o out/raised
openscad -D 'pattern="loop"' -D 'part="line"' -o loop_line.stl scad/line_follower_tile.scad
```

## License

Not decided yet, all rights reserved; see [LICENSE](LICENSE) and [issue #8](https://github.com/kreuzlin/line-follower-tiles/issues/8).
