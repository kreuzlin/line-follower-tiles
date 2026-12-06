# 0018 Blank tile without a line

Status: Accepted (2026-12-06); not yet printed

## Context
A course also needs tiles that are completely white, without a line, for free areas
between the tracks.

## Decision
The blank tile is a one-colour piece like the border and corner pieces, not a pattern:
a pattern without a line has no `line` part, and the tile pipeline (export, checks,
3MF with two parts and a custom filament order) expects one.

- `scad/edge_tile.scad`, `part = "blank"`: the tile outline from
  `scad/lib/tile_geometry.scad`, extruded to the plate thickness (3.8 mm), no pocket.
- **Files** in `tiles/blank/`: `blank.stl`, `blank_bambu_x2d.3mf`,
  `blank_anycubic_kobra_s1.3mf`, `blank.png`. The 3MFs hold one object with the single
  part `blank` on filament 1 and the default filament order; the printer's 2-filament
  profile is used, filament 2 stays unused. `scripts/make_3mf.py` writes a one-part
  3MF for pieces with one piece per plate (`PLAIN`).
- **Checks**: `scripts/check_tiles.py` compares the outline with the tile specification
  and checks that the piece is a flat plate; `scripts/check_3mf.py` the 3MFs.

## Consequences
- Same connectors and play as every tile, any rotation fits.
- No 3MF for the P1S (no P1S profile in the repository); it prints `blank.stl` with its
  standard profile.
- The blank tile is not part of `tiles/overview.png`, which shows the patterns.
