# 0012 Print-ready 3MFs for the Anycubic Kobra S1, printer name in the file name

Status: Accepted (2026-12-01), GUI verification open ([#11](https://github.com/kreuzlin/line-follower-tiles/issues/11))

## Context
A second person prints the tiles on an Anycubic Kobra S1 (ACE Pro, one nozzle,
250 x 250 mm bed) with Anycubic Slicer Next. With the X2D 3MF and the manual STL route
this went wrong: only `<name>_base.stl` was imported and the line was coloured with the
paint tool, as in the original instructions. The slicer paints such surfaces several
layers deep ("top paint penetration layers"), so black started at layer 15, the print
had 7 filament changes and a prime tower, the line ended up 0.2 mm recessed, and it
took 2 h 23 min. A print-ready file for this printer avoids all manual steps.

Anycubic Slicer Next is an OrcaSlicer fork (develop branch: OrcaSlicer 2.3.1). Its
3MF loader (`src/libslic3r/Format/bbs_3mf.cpp`) treats a file whose `Application`
metadata starts with `BambuStudio-` as a Bambu project and loads its settings, parts,
part extruders and plate settings, including the custom filament sequence
(`other_layers_print_sequence`). The slicer writes its own projects with that tag
(`BambuStudio-<OrcaSlicer version>`). Its preset loader
(`PresetBundle::load_config_file_config`) selects the system presets named in
`*_settings_id` and marks the keys in `different_settings_to_system` as modified.
The prime tower is optional for multi-colour prints (`enable_prime_tower`); the
Kobra S1 purges into its chute at a filament change.

## Decision
- Each tile gets a second 3MF, `<name>_anycubic_kobra_s1.3mf`, with the same geometry,
  parts and plate filament sequence as the X2D file, centred on the 250 mm bed, and
  project settings built from the official Anycubic Slicer Next system profiles
  (`Anycubic Kobra S1 0.4 nozzle`, `0.20mm Standard @Anycubic Kobra S1 0.4 nozzle`,
  `Anycubic PLA @Anycubic Kobra S1 0.4 nozzle`) with the same changes as for the X2D:
  0.2 mm layers, 3 top / 2 bottom layers (thickness minimums 0), 2 walls, 15 % infill,
  no supports, no brim, prime tower off.
- The settings are built by `scripts/make_kobra_s1_profile.py` from a checkout of
  `ANYCUBIC-3D/AnycubicSlicerNext` (no slicer binary needed) and committed in
  `profiles/kobra_s1_anycubic_pla.project_settings.json`, the source commit in
  `profiles/kobra_s1_anycubic_pla.source.json`.
- Generator tag `BambuStudio-2.0.0`: recognised as a Bambu project, and older than the
  slicer, so it shows no "newer 3mf" notice.
- **Every 3MF carries the printer in its file name**: `<name>_bambu_x2d.3mf` (renamed
  from `<name>.3mf`, content unchanged) and `<name>_anycubic_kobra_s1.3mf`.
  `scripts/make_3mf.py` builds both from one table of printers (`PRINTERS`);
  `scripts/check_3mf.py` checks both, including that each file's settings equal the
  committed profile.

## Consequences
- Kobra S1: open the 3MF, slice, print; no painting, no manual settings.
- File names change for the X2D: links to `tiles/<name>/<name>.3mf` no longer work.
- Not yet opened in Anycubic Slicer Next itself ([#11](https://github.com/kreuzlin/line-follower-tiles/issues/11)):
  the files follow the loader in the source code, but the installed release may differ
  from the develop branch.
- Three keys of Anycubic's own profiles (`bed_type`, `thumbnails_internal`,
  `tree_support_branch_diameter_double_wall`) are unknown to the develop branch and are
  ignored on loading, as they are for the system profiles.
- Another printer is one more entry in `PRINTERS`, a profile builder and an entry in
  `EXPECTED` of `check_3mf.py`.
