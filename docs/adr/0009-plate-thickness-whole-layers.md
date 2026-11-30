# 0009 Plate thickness 3.8 mm, in whole layers

Status: Accepted (2026-11-30)

## Context
The original plate is 3 units x 130 % = 3.9 mm, which is 19.5 layers of 0.2 mm. A test
slice of `zigzag` in Bambu Studio 02.09.02.62 showed the consequence: the layer from
3.8 to 4.0 mm contains white (top half layer of the plate) and black (bottom of the
line). That is an extra colour change, and the line is not cleanly 2 layers high (the
slicer showed 4.20 mm as the top layer instead of 4.30 mm).

## Decision
- Plate and line are whole numbers of layers. The model takes the plate thickness in
  layers: `plate_layers = 19` (3.8 mm at 0.2 mm), like the line (`line_layers = 2`;
  since ADR 0011 `line_inlay_layers` / `line_raised_layers`). Total height 4.2 mm
  (since ADR 0011: 4.0 mm).
- Layers instead of a millimetre value with an `assert`: the thickness is a multiple of
  the layer height by construction, the Customizer offers an integer slider, and the
  echo shows the resulting millimetres. The model still asserts that the layer counts
  are whole numbers.
- `check_tiles.py` checks that every height of base and line lies on the layer grid,
  and checks heights against 3.8 / 4.2 mm. The reference tiles keep 3.9 mm and are
  compared in x/y only. `check_3mf.py` checks the same against the layer height in the
  embedded settings.

## Consequences
- Exactly one colour change per tile, between layer 19 (white) and 20 (black); since
  ADR 0011 inside layer 19 (white, then black in the pocket).
- New tiles are 0.1 mm thinner than tiles printed from the original STLs. At the joint
  that is a 0.1 mm step, below the 0.4 mm of the raised line itself; negligible for the
  robots and for the puzzle fit (x/y unchanged).
- With another layer height `plate_layers` must be adapted (0.28 mm: 14 layers =
  3.92 mm); otherwise the plate thickness changes with the layer height.
