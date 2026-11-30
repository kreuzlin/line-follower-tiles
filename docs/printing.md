# Printing on the Bambu Lab X2D

Each tile is one object with two parts: **base** (white plate, 19 layers = 3.8 mm) and
**line** (black, 2 layers = 0.4 mm on top of the plate, top at 4.2 mm). The printer
prints the white plate, changes to black once, and prints the line.

The files are already at final size (218.88 x 218.88 mm). **Do not scale them.**

## Normal case: open the 3MF, slice, print

1. Load white PLA and black PLA into the AMS. Use **matte black** if you can: glossy
   black can reflect like white for some sensors ([#7](https://github.com/kreuzlin/line-follower-tiles/issues/7)).
2. Open `tiles/<name>/<name>.3mf` in Bambu Studio.
3. Slice and print. When sending, map filament 1 to the white and filament 2 to the
   black AMS slot.

Everything else is set in the file (ADR 0010):

| | Setting |
|---|---|
| Printer | Bambu Lab X2D 0.4 nozzle |
| Plate | Textured PEI Plate |
| Filament 1 | Generic PLA, white → part `base` |
| Filament 2 | Generic PLA, black → part `line` |
| Filament grouping | manual: both filaments on the **main nozzle**, no automatic regrouping |
| Process | 0.20mm Standard @BBL X2D, changed: |
| Layer height | 0.2 mm (first layer 0.2 mm) |
| Top / bottom shell | 3 / 2 layers (shell thickness minimums 0) |
| Walls | 2 |
| Sparse infill | 15 % |
| Supports, brim | off |
| Prime tower | **off**: the purge at the colour change goes into the waste chute |
| Flush into infill / objects | off |

Why no prime tower: both filaments run through the same nozzle, so the purge can go to
the chute. A tower is also not possible next to a 218.88 mm tile on the 256 mm plate
(it collided with the tile). Bambu Studio only needs a tower for clumping detection or
the "smooth" timelapse, both off. Flushing into infill would need the tower and has no
infill to use anyway: the colour change happens above the finished plate.

The embedded settings are checked automatically (`scripts/check_3mf.py`). The check in
the Bambu Studio GUI is tracked in [#10](https://github.com/kreuzlin/line-follower-tiles/issues/10);
if Bambu Studio shows something different from the table, please note it there.

## Fallback: STLs with manual settings

Use this only if the 3MF does not open as expected.

1. Select `<name>_base.stl` and `<name>_line.stl` together and import them. Answer
   **Yes** when Bambu Studio asks whether to load them as a single object with multiple
   parts.
2. Printer **Bambu Lab X2D 0.4 nozzle**, plate **Textured PEI**. Filament 1 = white PLA,
   filament 2 = black PLA. Set the part `line` to filament 2.
3. Put both filaments on the main nozzle (ADR 0004): hover over the **Slice** button,
   choose **Custom Mode** for the filament grouping and assign filament 1 and 2 to the
   main nozzle (direct drive; the second nozzle cannot reach the full bed).
4. Process **0.20mm Standard @BBL X2D**, then: top shell layers 3, top shell thickness 0,
   bottom shell layers 2, bottom shell thickness 0, wall loops 2, sparse infill 15 %,
   supports off, brim none.
5. Others → **Prime tower: off**. If Bambu Studio keeps a tower, it collides with the
   tile ("Conflicts of gcode paths ... WipeTower"); there is no room for it on the plate.

## Layer height and line height

Plate and line are whole layers (ADR 0009): plate 19 x 0.2 mm, line 2 x 0.2 mm. Keep
the layer height at 0.2 mm. For another layer height, export the tiles again with
matching `layer_height` and `plate_layers` (e.g. 0.28 mm and 14 layers = 3.92 mm) and
rebuild the 3MFs; otherwise one layer would contain both colours.

The line is raised 0.4 mm (ADR 0003). Whether this bothers fast robots is open:
[#2](https://github.com/kreuzlin/line-follower-tiles/issues/2). A single-layer line
(`line_layers = 1`) is tracked in [#3](https://github.com/kreuzlin/line-follower-tiles/issues/3).
For a flush line use `line_mode = "inlay"`; that needs one colour change per line
layer instead of one per tile (the embedded settings are made for the raised line).

## Print time

Not measured yet ([#4](https://github.com/kreuzlin/line-follower-tiles/issues/4)).

| curve, X2D, PLA, both filaments on the main nozzle | raised | inlay |
|---|---|---|
| 0.20 mm Standard | open | open |
| Fast (embedded settings: 3 top, 2 bottom, 15 % infill, 2 walls) | open | open |

The Bambu Studio command line (02.09.02.62, macOS) cannot produce these numbers:

- It only accepts fully resolved profiles; with `inherits` it looks for
  `machine_full/` / `process_full/` files that are not shipped and crashes.
- Before the tile 3MFs carried project settings, every two-filament run for the X2D
  crashed (segfault in `Slic3r::CLI::run`), with the 3MF and with the two STLs.
- With the embedded settings (ADR 0010) the CLI loads the 3MF, keeps all settings when
  exporting it again, and slices up to the 21 layers, but then stops with
  "Failed slicing the model" (return code -100) at the step that assigns nozzle volume
  types to the two extruders. This also happens with only one filament, and with
  completed `extruder_nozzle_*` lists, so it is a CLI limitation for X2D projects.

Measure in the GUI instead, or retry with a newer Bambu Studio CLI.
