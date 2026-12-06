# 0017 Corner piece: a quarter tile that joins two borders

Status: Accepted (2026-12-06); not yet printed

## Context
With border pieces (ADR 0016) on two sides of a corner tile, a square of half a grid pitch
(95.76 mm) stays open at the corner of the course. The piece for it should attach to the
neighbouring border pieces, and four of them should print on one plate.

At such a corner the end of one border piece shows a slot, the end of the other a tab
(each border piece has a tab on one short side and a slot on the other).

## Decision
`scad/edge_tile.scad` gets the parts `corner` and `corner_x4`:

- **Outline**: the quarter of a tile with x <= 0 and y <= 0, from the tile outline in
  `scad/lib/tile_geometry.scad`. It keeps the tab of the tile's west edge and the slot of
  its south edge. In the grid this is the quarter of the (missing) tile diagonally outside
  the corner tile, so the tab meets the slot of the border piece on one side and the slot
  meets the tab of the border piece on the other, with the usual 0.48 mm play. Because
  tiles and border pieces repeat under a quarter turn, the same piece fits all four
  corners of a course.
- **Slopes**: both outer sides slope like the border pieces (28.8 mm, from 3.8 mm down to
  0.4 mm) and continue their slopes; the two slopes meet in a mitre along the diagonal.
  Both connectors lie in the full plate thickness.
- **Corners**: the outer corner and the two corners at the ends of the outer edges are
  rounded like the outer corners of the border pieces.
- **Print layout**: `part = "corner_x4"` lays out four pieces in a 2 x 2 grid, 5 mm apart
  (223.9 x 196.5 mm), which fits a 250 x 250 mm bed and stays clear of the blocked front
  left corner of the P1S.
- **Files** in `tiles/edge_corner/` (`corner` is already the name of a tile pattern):
  `edge_corner.stl`, `edge_corner_x4.stl`, `edge_corner_bambu_x2d.3mf`,
  `edge_corner_anycubic_kobra_s1.3mf` (four parts `edge_corner_1` .. `edge_corner_4` on
  filament 1), `edge_corner.png`. As for the border piece there is no 3MF for the P1S;
  it prints `edge_corner_x4.stl` with its standard profile.
- **Checks**: `scripts/check_tiles.py` checks the outline against the tile specification,
  the fit to both border pieces (no overlap, play, and that the connectors really
  interlock), both slopes and the four-piece layout; `scripts/check_3mf.py` the 3MFs.
  `scripts/make_3mf.py` now takes the number of pieces per plate from `PLAIN`.

## Consequences
- A course border needs one corner piece per outer corner. Inner corners of a course
  that is not rectangular are not covered.
- The mitre prints as steps like the slopes of the border pieces.
