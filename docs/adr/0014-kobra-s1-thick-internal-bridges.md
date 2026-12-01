# 0014 Kobra S1: thick internal bridges over the sparse infill

Status: Accepted (2026-12-01); not yet confirmed by a print ([#11](https://github.com/kreuzlin/line-follower-tiles/issues/11))

## Context
A `wave` tile printed on a Kobra S1 from `wave_anycubic_kobra_s1.3mf` came out with an
uneven top: raised dots in the 6 mm raster of the grid infill on the white plate, and a
torn top layer on the black line. The same tile settings print cleanly on the Bambu Lab
X2D.

With 3 top shell layers (ADR 0010) the top of the tile is built like this:

| Layer | White plate area | Under the line |
|---|---|---|
| 20 | (nothing) | black, top surface |
| 19 | white, top surface | black, in the pocket |
| 18 | white, solid | white, bridge over the sparse infill |
| 17 | white, bridge over the sparse infill | sparse infill |

So everywhere only two layers lie above the bridge layer, and the quality of that bridge
decides how flat the top gets. The two slicers build it differently:

- Bambu Studio always prints a bridge over sparse infill as a thick bridge, a round strand
  as tall as the nozzle is wide (`Fill.cpp`: "always enable thick bridge for internal
  bridge"), whatever `thick_bridges` says.
- Anycubic Slicer Next (OrcaSlicer) follows the setting `thick_internal_bridges`. The
  Kobra S1 system profile switches it off, so the bridge is a normal flat 0.2 mm
  extrusion laid over the 6 mm cells of the grid: about 30 % less material, thinner
  strands that sag. The vendor profile makes up for that with 5 top shell layers; the
  tiles use 3.

## Decision
The Kobra S1 profiles set `thick_internal_bridges = 1` (`PROCESS_OVERRIDES` in
`scripts/make_kobra_s1_profile.py`, target value in `scripts/check_3mf.py`). The Kobra S1
then builds the bridge layer the way the X2D already does. Top shell layers stay at 3.
The X2D profile and the X2D files are unchanged.

## Consequences
- All `<name>_anycubic_kobra_s1.3mf` files are regenerated; the only changed setting is
  `thick_internal_bridges` (and its entry in `different_settings_to_system`).
- A little more filament in one layer per tile, print time practically unchanged.
- This rests on the source code of both slicers and on a layer by layer analysis of a
  test slice, not yet on a print. If the top is still uneven, the next step is 4 or 5 top
  shell layers for the Kobra S1 (about 8 minutes per extra layer).
