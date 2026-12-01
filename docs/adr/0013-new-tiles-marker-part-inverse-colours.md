# 0013 Nine new tiles, a marker part for a third colour, inverse colours

Status: Accepted (2026-12-01); X2D file for `crossing_marker` open ([#14](https://github.com/kreuzlin/line-follower-tiles/issues/14))

## Context
Nine further tiles were chosen from a preview: `fork`, `acute_corner`, `diagonal`, `dashed`,
`offset_gap`, `narrow`, `finish`, `crossing_marker` (a green turn marker as in RoboCup
Junior Rescue Line) and `curve_inverse` (white line on a black plate). Seven of them are
ordinary line patterns. Two need something new: a third colour, and swapped colours.

## Decision
- **Line patterns** (`scad/patterns.scad`), all within the design rules (ADR 0007):
  - `acute_corner` turns back by 135 deg with a radius of 4.5 units instead of a sharp
    point: a pointed corner would break the minimum radius rule and its tip would come
    within 1 unit of the tile edge.
  - `finish`: the checker squares are grown by 0.05 units (0.24 mm) so that diagonal
    neighbours overlap slightly; squares touching in a single corner point give a
    non-manifold mesh that slicers handle badly.
  - `narrow` uses a `rect` for the 3 unit wide middle section.
- **Marker fields**: new primitive `marker(p0, p1)`. Markers are not part of the line;
  they are their own part `marker` (`<name>_marker.stl`, filament 3), with the same heights
  as the line (1 layer in the pocket, 1 layer raised). The pocket in the plate is outline
  minus line minus markers. `scripts/export.sh` exports the marker part only for patterns
  that have markers.
- **Filament order with three colours** (plate setting, two ranges): layers 2..19
  filament 1, 2, 3 (white, black, green); from layer 20 filament 3, 2, 1, so the raised
  layer starts with the colour still loaded. Three filament changes per tile instead of
  four with a single fixed order.
- **Profiles for three filaments**: `profiles/kobra_s1_anycubic_pla_3f.project_settings.json`
  is built by `make_kobra_s1_profile.py` like the 2-filament file. For the X2D the
  3-filament file must be written by Bambu Studio itself (its per-filament lists are
  also per nozzle variant), so it is done on macOS with `make_print_profile.py` (#14).
  Until then `make_3mf.py` skips the X2D file for `crossing_marker`, and `check_3mf.py`
  reports it as SKIP, not as a failure.
- **Inverse colours**: `curve_inverse` keeps the parts and the filament order (filament 1
  before 2) and swaps the colours: filament 1 black (plate), filament 2 white (line). One
  filament change, as for every other tile. Listed in `INVERSE_PATTERNS`
  (`scad/patterns.scad`) and `INVERSE` (`scripts/make_3mf.py`).
- The 3MF builder handles any number of parts; the checkers check the marker part
  (heights, pocket, overlap, clearance) and the per-tile colours and filament order.

## Consequences
- 26 patterns. `crossing_marker` needs green PLA as a third filament.
- For `curve_inverse` the AMS / ACE slot mapping is the other way round: filament 1 to
  black, filament 2 to white. The guides say so.
- The STLs of the new tiles were exported with OpenSCAD 2021.01 (Ubuntu package, the
  environment could not run the 2026.11 AppImage); CI exports all tiles again with
  OpenSCAD 2026.11 and runs the same checks on both.
