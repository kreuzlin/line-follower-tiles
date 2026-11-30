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
and `overview.png`, all already scaled (x/y 4.8, plate 3.9 mm). The current model uses a
3.8 mm plate (ADR 0009); these files stay unchanged.

`check_tiles.py` compares the OpenSCAD output against these files:

* default (line 1 layer inlaid, 1 raised) and any variant with raised layers: outline
  and line footprint (x/y) against `tiles-raised/`
* flush line (`--raised-layers 0`): outline and line footprint (x/y) against `tiles-inlay/`

Heights are not compared with the reference (it has the original 3.9 mm plate); they are
checked against the specification (plate 19 x 0.2 = 3.8 mm, line 2 layers at
3.6 .. 4.0 mm, ADR 0011).

The original `Puzzle_Straight.stl` / `Puzzle_Turn.stl` are intentionally **not** in this
repository: their license is unclear (see ADR 0001 and the license issue).
