# 0001 Rebuild the tile geometry parametrically instead of reusing the original STLs

Status: Accepted (2026-11-30)

## Context
The course uses puzzle tiles from two STL files, `Puzzle_Straight.stl` and
`Puzzle_Turn.stl`. They contain only two line patterns, are meant to be scaled in the
slicer (480 % / 480 % / 130 %), and their license and origin are unknown. New patterns
cannot be made from them without mesh editing.

## Decision
Rebuild the outline (body, tabs, slots) and the line from measured dimensions as
parametric geometry (see docs/geometry.md). Do not put the original STLs into this
repository; `.gitignore` lists them.

Verification (done with the Python reference generator, `reference/python/linetiles.py`):
the rebuilt outline and line match the original STLs within **0.01 mm** after scaling.
`scripts/check_tiles.py` now checks the OpenSCAD output against the written spec and
against the reference tiles with a tolerance of 0.05 mm; current results: 0.0000 mm
against the spec, ≤ 0.0043 mm against the reference.

## Consequences
- Any pattern can be designed; scaling is built in (files are at final size).
- The connector geometry is still derived from the originals; whether the result may be
  published under a free license is open ([#8](https://github.com/kreuzlin/line-follower-tiles/issues/8)).
- Changes to the connectors must keep compatibility (ADR 0005).
