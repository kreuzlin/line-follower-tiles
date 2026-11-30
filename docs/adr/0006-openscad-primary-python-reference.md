# 0006 OpenSCAD as the primary source, Python generator as reference and checker

Status: Accepted (2026-11-30)

## Context
The first version was a Python generator (shapely + manifold3d). OpenSCAD is better
known among makers, has a Customizer UI, and needs no Python packages to make a tile.

## Decision
The model lives in OpenSCAD (`scad/`). The Python generator stays unchanged in
`reference/python/` together with its output (`reference/tiles-inlay`,
`reference/tiles-raised`). Python is used for checks (`check_tiles.py`) and to write
the Bambu 3MF (`make_3mf.py` uses `write_3mf()` from the reference).

## Consequences
- Two implementations of the same geometry; they check each other (≤ 0.05 mm).
- New patterns are added in OpenSCAD only. A new pattern has no reference tile; the
  check then skips the reference comparison with a warning and still checks the spec
  and the design rules.
- The stroke of the line is implemented in OpenSCAD as chunked polygons with
  per-vertex offsets; a first version that unioned one rectangle per segment produced
  non-manifold STLs on arcs (float32 vertex collapse), which the watertight check caught.
