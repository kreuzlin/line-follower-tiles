# Reference material

Unchanged copies from `line_follower_tiles_v2.zip` (the earlier Python-based generator).
They are the reference implementation and the test data for `scripts/check_tiles.py`.
Do not edit these files.

| Path | Content |
|------|---------|
| `python/linetiles.py` | Python generator (shapely + manifold3d), verified against the original STLs. v2 adds `--raised` |
| `README-original.md` | README that came with the zip |
| `tiles-inlay/` | 17 tiles, line as a 0.6 mm deep flush inlay (zip folder `tiles/`, `python3 linetiles.py`) |
| `tiles-raised/` | 17 tiles, line 0.4 mm raised on top of the plate (zip folder `tiles_raised/`, `python3 linetiles.py --raised --line-depth 0.4 -o tiles_raised`) |

Each tile folder holds `<name>_base.stl`, `<name>_line.stl`, `<name>.3mf`, `<name>.png`
and `overview.png`, all already scaled (x/y 4.8, plate 3.9 mm).

`check_tiles.py` compares the OpenSCAD output against these files:

* raised mode (default): outline, line and heights against `tiles-raised/`
  (plate 0..3.9 mm, line 3.9..4.3 mm)
* inlay mode (`--mode inlay`): outline and line footprint against `tiles-inlay/`.
  Heights are checked against the chosen line depth; the reference inlay is 0.6 mm deep,
  the OpenSCAD default is `line_layers * layer_height` = 0.4 mm.

The original `Puzzle_Straight.stl` / `Puzzle_Turn.stl` are intentionally **not** in this
repository: their license is unclear (see ADR 0001 and the license issue).
