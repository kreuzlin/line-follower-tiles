# 0011 Line half inlaid: 1 layer in the plate, 1 layer raised

Status: Accepted (2026-11-30), decision of the owner. Supersedes [ADR 0003](0003-raised-line-two-layers.md).

## Context
ADR 0003 put the 2-layer line (0.4 mm) completely on top of the 3.8 mm plate
(3.8 .. 4.2 mm). A test print of `zigzag` with the print-ready 3MF (ADR 0010) went well:
one colour change, 1 h 58 min, clean print. But the line stands 0.4 mm proud, which may
disturb fast robots ([#2](https://github.com/kreuzlin/line-follower-tiles/issues/2)).

A flush inlay avoids the step, but every inlaid layer contains both colours. Bambu Studio
prints the filaments of one layer one after the other, so with n inlaid layers the
order is white, black (layer 1), then white again in the next layer: 2n - 1 colour
changes instead of one.

## Decision
The line stays 2 layers thick; 1 layer sits in the plate and 1 layer stands above it.

- Plate: 19 layers, 0 .. 3.8 mm. In the top plate layer (3.6 .. 3.8 mm) a pocket in
  the shape of the line.
- Line: 3.6 .. 4.0 mm. It fills the pocket and stands 0.2 mm (1 layer) above the plate.
  Total height 4.0 mm.
- Layer sequence: layers 1 .. 18 white only; layer 19 white around the pocket, then
  black in the pocket (the only colour change); layer 20 black only.
- Model parameters in layers: `line_inlay_layers = 1`, `line_raised_layers = 1`. They
  replace `line_mode`; the earlier variants are `0 / 2` (line on top, ADR 0003) and
  `2 / 0` (flush inlay). The model asserts whole numbers, `line_inlay_layers <
  plate_layers` and at least 1 line layer, and warns when `line_inlay_layers > 1`
  ("more than one inlay layer adds colour changes").
- The order inside layer 19 must be white, then black; otherwise layer 19 ends white and
  layer 20 needs a second change back to black. Bambu Studio's default "Auto" order
  minimises flush volume and starts from the filament of the previous layer, so it
  would very likely pick white then black, but that is an optimisation result, not a
  guarantee. The 3MFs therefore set the plate option **Other layers filament sequence =
  Customize**: layers 2 .. end, filament 1, then filament 2 (ADR 0010, docs/printing.md).

## Consequences
- The step at the line edge is 0.2 mm instead of 0.4 mm.
- The line is still 2 layers of black: whether 1 layer covers the white well enough
  ([#3](https://github.com/kreuzlin/line-follower-tiles/issues/3)) is no longer a
  question for the default.
- Still exactly one colour change per tile, so print time and purge stay about as in
  the test print. Needs confirmation in the GUI preview and a test print
  ([#10](https://github.com/kreuzlin/line-follower-tiles/issues/10)).
- Layer 19 is a top shell layer of the plate; the black in the pocket is printed on the
  solid white layer 18.
- `check_tiles.py` checks plate 0 .. 3.8 mm, pocket 3.6 .. 3.8 mm exactly in the shape
  of the line, solid plate below the pocket, line 3.6 .. 4.0 mm with the same footprint
  in and above the pocket, no overlap. `check_3mf.py` checks heights and the custom
  filament order.
