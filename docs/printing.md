# Printing on the Bambu Lab X2D

Each tile is one object with two parts: **base** (white plate, 3.9 mm) and **line**
(black, 2 layers = 0.4 mm on top of the plate). The printer prints the white plate,
changes to black once, and prints the line.

The files are already at final size (218.88 x 218.88 mm). **Do not scale them.**

## Load the tile

**Option A: 3MF (recommended).** Open `tiles/<name>/<name>.3mf`. It holds one object
with the parts `base` (filament 1) and `line` (filament 2). Check in the object list
that `line` is on filament 2; if both show filament 1, select the part `line` and set
it to filament 2. (Import still to be confirmed in the GUI: [#1](https://github.com/kreuzlin/line-follower-tiles/issues/1).)

**Option B: STLs.** Select `<name>_base.stl` and `<name>_line.stl` together and import
them. Answer **Yes** when Bambu Studio asks whether to load them as a single object with
multiple parts. Then set the part `line` to filament 2.

## Filaments and nozzle

1. Printer profile **Bambu Lab X2D 0.4 nozzle**, filament 1 = white PLA,
   filament 2 = black PLA. Use **matte black** if you can: glossy black can reflect
   like white for some sensors ([#7](https://github.com/kreuzlin/line-follower-tiles/issues/7)).
2. Put **both filaments on the main nozzle** (ADR 0004): hover over the **Slice** button,
   choose **Custom Mode** for the filament grouping, and assign filament 1 and 2 to the
   main nozzle (extruder 1, direct drive; in the CLI profiles the second, Bowden nozzle cannot reach the full bed). Both are fed from the AMS. The colour change is
   then a normal AMS change with purge (flush) waste, once per tile.

## Settings

| Setting | Standard | Fast (recommended) |
|---|---|---|
| Process | 0.20mm Standard @BBL X2D | 0.20mm Standard @BBL X2D, changed: |
| Layer height | 0.2 mm | 0.2 mm (keep: the line is 2 layers of 0.2 mm) |
| Top shell layers | profile | 3 |
| Bottom shell layers | profile | 2 |
| Wall loops | profile | 2 |
| Sparse infill | 15 % | 15 % |
| Supports, brim | off | off |

If you change the layer height, export the tiles again with a matching
`layer_height` (the line height is `line_layers * layer_height`).

The default line is raised 0.4 mm (ADR 0003). Whether this bothers fast robots is open:
[#2](https://github.com/kreuzlin/line-follower-tiles/issues/2). A single-layer line
(`line_layers = 1`) is tracked in [#3](https://github.com/kreuzlin/line-follower-tiles/issues/3).
For a flush line use `line_mode = "inlay"`; that needs one colour change per line
layer instead of one per tile.

## Print time

Not measured yet ([#4](https://github.com/kreuzlin/line-follower-tiles/issues/4)).

| curve, X2D, PLA, both filaments on the main nozzle | raised | inlay |
|---|---|---|
| 0.20 mm Standard | open | open |
| Fast (3 top, 2 bottom, 15 % infill, 2 walls) | open | open |

The automatic comparison with the Bambu Studio command line failed (2026-11-30,
Bambu Studio **02.09.02.62**, macOS):

- The CLI only accepts fully resolved profiles; profiles with `inherits` crash it
  immediately. With flattened profiles a single-filament STL slices fine.
- Every run with **two filaments** for the X2D crashes with a segfault
  (`EXC_BAD_ACCESS` in `Slic3r::CLI::run`): the tile 3MF, the two STLs as separate
  objects, with and without `filament_map_mode = Manual`, `filament_map = [1, 1]`,
  with and without prime tower and supports. `--assemble` with two STLs reports
  "Nothing to be sliced".

Measure in the GUI instead, or retry with a newer Bambu Studio CLI.
