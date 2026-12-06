# Line follower puzzle tiles

Parametric [OpenSCAD](https://openscad.org) model of 3D-printed puzzle floor tiles for
robot line-follower courses. The tiles have the same puzzle connectors, grid and line
width as the original `Puzzle_Straight` / `Puzzle_Turn` models, so they fit tiles
printed from those, and come with 26 line patterns. New patterns take a few lines.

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

Every tile folder in [`tiles/`](tiles) has one ready-to-print 3MF per printer; the
printer is in the file name:

| Printer | Slicer | File | Guide |
|---|---|---|---|
| Bambu Lab X2D | Bambu Studio | `tiles/<name>/<name>_bambu_x2d.3mf` | [docs/printing.md](docs/printing.md) |
| Anycubic Kobra S1 | Anycubic Slicer Next | `tiles/<name>/<name>_anycubic_kobra_s1.3mf` | [docs/printing-kobra-s1.md](docs/printing-kobra-s1.md) |

1. Open the file for your printer as a project (e.g. `tiles/curve/curve_anycubic_kobra_s1.3mf`).
   Printer, filaments (white / black PLA), plate and print settings are already set.
2. Slice and print. **Do not scale, do not paint the line**: it is its own part.

The guides also describe the fallback via the two STLs.

Two tiles need attention when loading the filaments (ADR 0013):
- `curve_inverse` (white line on black): filament 1 is **black**, filament 2 **white**.
- `crossing_marker` (green turn marker): a third filament, **green PLA**, for the part
  `marker`. Kobra S1 file available; the X2D file follows ([#14](https://github.com/kreuzlin/line-follower-tiles/issues/14)).

## Blank tile, border and corner pieces

![Border pieces (blue) and a corner piece (orange) on two tiles](docs/img/edge_piece.png)

White pieces in one colour, without a line (coloured in the picture only to tell them
apart):

- **Blank tile**, [`tiles/blank/`](tiles/blank): a whole tile, 3.8 mm plate only, no line
  and no pocket, for free areas inside a course (ADR 0018).
- **Border piece**, [`tiles/edge/`](tiles/edge): as long as a tile, half a tile deep
  (95.8 mm), 3.8 mm thick, the outer 28.8 mm slope down to a 0.4 mm edge. The long side
  has the same connectors as a tile edge and fits any side of any tile; the short sides
  join the border pieces to each other (ADR 0016).
- **Corner piece**, [`tiles/edge_corner/`](tiles/edge_corner): 95.8 x 95.8 mm, for the square where
  two borders meet at a corner of the course. Its tab goes into the slot at the end of one
  border piece, its slot takes the tab at the end of the other; both outer sides slope
  down and meet in a mitre. The same piece fits all four corners (ADR 0017).

One blank tile, two border pieces (205 x 224 mm) or four corner pieces (224 x 197 mm) fit
on one plate:

| Printer | Blank tile | Border piece | Corner piece |
|---|---|---|---|
| Bambu Lab X2D | `tiles/blank/blank_bambu_x2d.3mf` | `tiles/edge/edge_bambu_x2d.3mf` | `tiles/edge_corner/edge_corner_bambu_x2d.3mf` |
| Anycubic Kobra S1 | `tiles/blank/blank_anycubic_kobra_s1.3mf` | `tiles/edge/edge_anycubic_kobra_s1.3mf` | `tiles/edge_corner/edge_corner_anycubic_kobra_s1.3mf` |
| Bambu Lab P1S and any other printer | `tiles/blank/blank.stl` | `tiles/edge/edge_x2.stl` (two), `edge.stl` (one) | `tiles/edge_corner/edge_corner_x4.stl` (four), `edge_corner.stl` (one) |

The 3MFs hold the full plate with the settings embedded. For the STLs: import, 0.2 mm
layers, PLA, the printer's standard profile, no supports.

## Documentation

- [docs/printing.md](docs/printing.md): printing on the Bambu Lab X2D
- [docs/printing-kobra-s1.md](docs/printing-kobra-s1.md): printing on the Anycubic Kobra S1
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
| `scad/edge_tile.scad` | one-colour pieces: blank tile, border and corner pieces |
| `scripts/export.sh` | export STLs, PNGs, overview with the OpenSCAD CLI |
| `scripts/make_3mf.py` | print-ready 3MF per tile and printer |
| `scripts/check_tiles.py` | checks against spec, reference, design rules, fit |
| `scripts/check_3mf.py` | checks the print settings embedded in the 3MFs |
| `scripts/make_print_profile.py` | builds the embedded X2D settings from the Bambu Studio system profiles (macOS) |
| `scripts/make_kobra_s1_profile.py` | builds the embedded Kobra S1 settings from the Anycubic Slicer Next system profiles |
| `profiles/` | embedded project settings (X2D Generic PLA, Kobra S1 Anycubic PLA) and how they were made |
| `tiles/<name>/` | print files: `<name>_bambu_x2d.3mf`, `<name>_anycubic_kobra_s1.3mf`, `<name>_base.stl`, `<name>_line.stl`, `<name>.png` |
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
make profile     # rebuild the X2D profile from Bambu Studio (macOS, Bambu Studio installed)
make profile-kobra-s1 ASN=/path/to/AnycubicSlicerNext   # rebuild the Kobra S1 profile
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
