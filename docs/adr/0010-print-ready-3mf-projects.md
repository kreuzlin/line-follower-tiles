# 0010 Print-ready 3MF projects with embedded Bambu Studio settings, prime tower off

Status: Accepted (2026-11-30), GUI verification open ([#10](https://github.com/kreuzlin/line-follower-tiles/issues/10))

## Context
The first 3MFs only held geometry and the filament of each part. Users had to choose
the printer, filaments, plate and process, put both filaments on the main nozzle by hand
(Custom Mode), and Bambu Studio added a prime tower that collided with the 218.88 mm tile
("Conflicts of gcode paths ... WipeTower <-> zigzag_base", from layer 11): on the
256 mm plate there is no room for a 35 mm tower next to the tile.

## Decision
Every `tiles/<name>/<name>.3mf` (since ADR 0012: `<name>_bambu_x2d.3mf`) is a Bambu Studio project with
`Metadata/project_settings.config`:

- Source: the installed Bambu Studio 02.09.02.62 system profiles, flattened
  (`Bambu Lab X2D 0.4 nozzle`, `0.20mm Standard @BBL X2D`,
  `Generic PLA @BBL X2D 0.4 nozzle` for both filaments). The Bambu Studio CLI writes the
  project config from them, so all 636 keys and their formats are Bambu's own
  (`scripts/make_print_profile.py`, result committed in `profiles/`).
- Changes: 3 top / 2 bottom layers (shell thickness minimums 0, otherwise the profile's
  1 mm top minimum forces 5 layers), 2 walls, 15 % infill, no supports, no brim,
  Textured PEI plate, colours white / black, filament map mode **Manual** with both
  filaments on extruder 1 (direct drive, full bed = main nozzle), also on plate 1.
- **Prime tower off.** Both filaments use the same nozzle, the purge goes into the waste
  chute. Nothing in the X2D profiles or in Bambu Studio forces a tower for this case:
  the tower is only required for clumping detection and for the "smooth" timelapse,
  both off in the project (`enable_wrapping_detection = 0`, `timelapse_type = 0`).
  Moving the tile and the tower apart was not needed (and would hardly fit).
- **Flush into infill/objects off.** Bambu Studio only flushes into infill when a prime
  tower is enabled, and the colour change happens in the top plate layer (ADR 0011;
  before: above the plate), a solid top shell layer without sparse infill.
- Generic PLA rather than Bambu PLA Basic (the X2D's default filament): it fits any
  brand, which matters for the recommended matte black. Change `FILAMENT` in
  `make_print_profile.py` and `check_3mf.py` to switch.
- Plate setting "Other layers filament sequence" = Customize, layers 2 .. end: filament
  1, then 2 (added with ADR 0011, so the top plate layer ends with the black line).
- `scripts/check_3mf.py` checks the embedded values, parts, filament map, filament
  order, layer grid and placement on every build (also in CI).

## Consequences
- Open the 3MF, slice, print. The STL import with manual settings is only a fallback.
- The settings are tied to Bambu Studio 02.09.02.62 profiles; after a Bambu Studio
  update `make profile` rebuilds them (macOS with Bambu Studio only).
- Verified with the Bambu Studio CLI: the project loads and re-exports with all 636 keys
  unchanged, parts / extruders / plate filament map (and since ADR 0011 the filament
  order) are kept, slicing reached 21 layers (before ADR 0011).
  The CLI cannot finish slicing X2D projects (error -100 at the per-extruder nozzle
  volume step, also with one filament), so the GUI check is open in [#10](https://github.com/kreuzlin/line-follower-tiles/issues/10).
