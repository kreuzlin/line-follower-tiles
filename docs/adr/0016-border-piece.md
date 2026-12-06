# 0016 Border piece: half a tile, one colour, sloping outer edge

Status: Accepted (2026-12-04); printed and fitted on a Bambu Lab P1S (2026-12-06)

## Context
A course needs a border outside the outermost tiles: white, without a line, narrower than
a tile, and sloping down to the floor on the outside. Two of them should print on one
plate. They are one colour, so they are meant mainly for a one-colour printer
(Bambu Lab P1S); the other printers should be supported as well.

## Decision
`scad/edge_tile.scad` builds the border piece from the tile outline
(`scad/lib/tile_geometry.scad`), so it stays compatible when the connectors change:

- **Outline**: the half of a tile below y = 0. That keeps one whole tile edge (tab and
  slot, towards the course), and one connector on each short side (tab on the west side,
  slot on the east side), so border pieces also join each other. Depth 95.76 mm (half the
  grid pitch), length 191.52 mm, the same 0.48 mm play as between tiles.
- **Slope**: the outer 28.8 mm (6 tile units) go straight down from the plate thickness
  (3.8 mm) to an outer edge of 2 layers (0.4 mm), 6.7 degrees. 6 units, not 30 mm, so the
  connectors of the short sides stay in the full plate thickness.
- **Print layout**: `part = "pair"` lays out two pieces 5 mm apart (205.2 x 223.9 mm).
  That fits a 250 x 250 mm bed and stays clear of the blocked front left corner of the
  P1S.
- **Files** in `tiles/edge/`: `edge.stl` (one piece), `edge_x2.stl` (two pieces), and
  print-ready 3MFs for the printers that have a profile in this repository
  (`edge_bambu_x2d.3mf`, `edge_anycubic_kobra_s1.3mf`). In the 3MFs the two pieces are the
  parts `edge_1` and `edge_2` of one object, both on filament 1; the printer's 2-filament
  profile is used and filament 2 stays unused. No custom filament order.
- **Checks**: `scripts/check_tiles.py` checks the piece against the tile specification
  (outline, fit to a tile and to the next border piece, slope, two pieces on a 250 mm
  bed), `scripts/check_3mf.py` the 3MFs like those of the tiles.

## Consequences
- No print-ready 3MF for the P1S: a profile must be written by Bambu Studio itself
  (as `scripts/make_print_profile.py` does for the X2D), nothing is hand-built. The P1S
  prints `edge_x2.stl` with its standard 0.20 mm profile; a one-colour piece needs none
  of the changes the tiles need (filament order, prime tower).
- The slope prints as 17 steps of 0.2 mm, each 1.7 mm wide.
- Where two borders meet at a corner of the course, a 96 x 96 mm square stays open; the
  corner piece of [ADR 0017](0017-corner-piece.md) fills it.
