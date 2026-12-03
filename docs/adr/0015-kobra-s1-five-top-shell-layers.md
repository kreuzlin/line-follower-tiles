# 0015 Kobra S1: five top shell layers

Status: Accepted (2026-12-03), on feedback from printing on a Kobra S1 ([#11](https://github.com/kreuzlin/line-follower-tiles/issues/11))

## Context
The tiles were tuned for print time with 3 top shell layers (ADR 0010). On the Bambu Lab
X2D that prints cleanly. On the Anycubic Kobra S1 the top came out uneven: dots in the
raster of the grid infill on the white plate and a torn top layer on the black line
(ADR 0014).

Feedback from the Kobra S1 after test prints: with **top shell layers = 5** the tiles
come out clean. 5 top shell layers (1 mm) is also the value of Anycubic's own
`0.20mm Standard` profile for this printer.

## Decision
The Kobra S1 profiles set `top_shell_layers = 5` (`PROCESS_OVERRIDES` in
`scripts/make_kobra_s1_profile.py`). `top_shell_thickness` stays 0, so the layer count
alone decides. `thick_internal_bridges = 1` from ADR 0014 stays. Bottom shell layers
stay at 2.

The target value for `top_shell_layers` in `scripts/check_3mf.py` is now set per printer:
3 for the X2D, 5 for the Kobra S1. The X2D profile and the X2D files are unchanged.

## Consequences
Top of the tile on the Kobra S1, counted from the surface downwards:

| Layer | White plate area | Under the line |
|---|---|---|
| 20 | (nothing) | black, top surface |
| 19 | white, top surface | black, in the pocket |
| 18 | white, solid | white, solid |
| 17 | white, solid | white, solid |
| 16 | white, solid | white, bridge over the sparse infill |
| 15 | white, bridge over the sparse infill | sparse infill |

- Four layers instead of two above the bridge layer, in the plate area and under the line.
- About 15 g more filament and roughly 15 minutes more print time per tile on the
  Kobra S1 (estimate from the added volume, not measured).
- All `<name>_anycubic_kobra_s1.3mf` files are regenerated.
