# Geometry specification

All model coordinates are **tile units**, the same as the original
`Puzzle_Straight` / `Puzzle_Turn` models. The tile centre is (0, 0).
Source: `scad/lib/tile_geometry.scad`. Independent rebuild for the checks:
`spec_outline()` in `scripts/check_tiles.py`.

![Connector dimensions](img/connectors.png)

## Outline

| Element | Value (units) |
|---|---|
| Grid pitch | 40 |
| Square body | x, y from -19.95 to +19.95, corner radius 0.5 |
| Tab (male) at x = -10, neck | rectangle x -12.4 .. -7.6, y 19.45 .. 21.21 |
| Tab head | stadium between (-13.05, 22) and (-6.95, 22), radius 0.8 |
| Slot (female) at x = +10, neck | rectangle x 7.5 .. 12.5, y 18.99 .. 20.45 |
| Slot head | stadium between (7, 18) and (13, 18), radius 1.0 |

Connectors are drawn for the north edge (y+). The other three edges are rotations by
90, 180 and 270 degrees about the origin; the tile is 4-fold rotation symmetric.

**Outline = (body ∪ 4 tabs) − 4 slots.**

`tab_grow` (mm) offsets the tab with mitred corners: + = fatter (tighter fit),
− = looser. 0 = exactly like the original.

## Line

- Width 6 units.
- Ports (edge centres): N (0, 20), E (20, 0), S (0, −20), W (−20, 0).
- The line meets the edge at a right angle and is clipped to the body (±19.95), so the
  ends are straight. It is also clipped to the outline, so it can never fill a slot.
- Joins: round on arcs and curves, mitred (pointed) at sharp corners and on the zigzag.

## Heights: whole layers

Plate and line are whole numbers of layers (ADR 0009). The model takes layer counts,
not millimetres:

| Parameter | Default | Meaning |
|---|---|---|
| `layer_height` | 0.2 mm | layer height of the print profile |
| `plate_layers` | 19 | plate 0 .. 3.8 mm |
| `line_inlay_layers` | 1 | line layers in a pocket in the top plate layers |
| `line_raised_layers` | 1 | line layers above the plate |

Default (ADR 0011): the line is 3.6 .. 4.0 mm. The plate has a pocket in the shape of
the line in its top layer (3.6 .. 3.8 mm); the line fills it and stands 0.2 mm above the
plate. Layers 1 .. 18 are white, layer 19 is white around the pocket and black in it,
layer 20 is black: one colour change, in layer 19, white first (the 3MFs fix this
order, see docs/printing.md).

Variants: `0 / 2` = line on top (3.8 .. 4.2 mm, ADR 0003), `2 / 0` = flush line
(3.4 .. 3.8 mm). Each inlaid layer beyond the first adds two colour changes (the next
layer starts white again); the model warns when `line_inlay_layers > 1`.
If you change `layer_height`, adjust `plate_layers` (e.g. 0.28 mm: 14 layers = 3.92 mm).

## Export scale

| | Factor / value | Result |
|---|---|---|
| x/y | 4.8 mm per unit (480 %) | tile 218.88 x 218.88 mm, grid 192 mm, line 28.8 mm |
| Plate | `plate_layers * layer_height` = 19 x 0.2 = **3.8 mm** (original: 3 units x 130 % = 3.9 mm, ADR 0009) | z 0 .. 3.8 mm |
| Pocket | `line_inlay_layers * layer_height` = 1 x 0.2 mm, outline of the line | z 3.6 .. 3.8 mm |
| Line | `(line_inlay_layers + line_raised_layers) * layer_height` = 2 x 0.2 = 0.4 mm | z 3.6 .. 4.0 mm |
| Total height | plate + raised part | 4.0 mm (20 layers) |
| Play | 0.1 units | 0.48 mm between two tiles |

## Curve resolution

Circles use `$fn = 360` (1 degree per segment). Turtle arcs are sampled at
`arc_step = 1` degree, the same as the reference generator, so arcs match it point for point.

## Verification

`scripts/check_tiles.py` compares every exported tile with this specification and with
the reference tiles in `reference/` (max boundary deviation ≤ 0.05 mm). Last results:
outline vs. specification 0.0000 mm, outline vs. reference 0.0029 mm (the reference
uses 64 segments for the body corners), line vs. reference ≤ 0.0043 mm.
The reference tiles keep the original 3.9 mm plate, so only the x/y footprint is compared
with them; heights are checked against this specification, including that every height
is a whole number of layers, that the pocket is exactly the line footprint and no deeper,
and that base and line do not overlap.
