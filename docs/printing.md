# Printing on the Bambu Lab X2D

For the Bambu Lab X2D and Bambu Studio. Use the files ending in **`_bambu_x2d.3mf`**.
For the Anycubic Kobra S1 see [printing-kobra-s1.md](printing-kobra-s1.md).

Each tile is one object with two parts: **base** (white plate, 19 layers = 3.8 mm, with
a pocket in the shape of the line in its top layer) and **line** (black, 2 layers =
3.6 .. 4.0 mm: 1 layer in the pocket, 1 layer above the plate; ADR 0011). The printer
prints layers 1 .. 18 white, layer 19 white around the pocket, changes to black once,
fills the pocket, and prints layer 20 black.

The files are already at final size (218.88 x 218.88 mm). **Do not scale them.**

## Normal case: open the 3MF, slice, print

1. Load white PLA and black PLA into the AMS. Use **matte black** if you can: glossy
   black can reflect like white for some sensors ([#7](https://github.com/kreuzlin/line-follower-tiles/issues/7)).
2. Open `tiles/<name>/<name>_bambu_x2d.3mf` in Bambu Studio.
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
| Other layers filament sequence (plate setting) | **Customize**: layers 2 .. end, filament 1, then 2 |

Why no prime tower: both filaments run through the same nozzle, so the purge can go to
the chute. A tower is also not possible next to a 218.88 mm tile on the 256 mm plate
(it collided with the tile). Bambu Studio only needs a tower for clumping detection or
the "smooth" timelapse, both off. Flushing into infill would need the tower and has no
infill to use anyway: the colour change happens in layer 19, a solid top shell layer.

Why a fixed filament order: layer 19 contains both colours. It must start white and end
black, so that layer 20 continues in black without another change. Bambu Studio's
default ("Auto") orders the filaments of a layer to minimise flushing, starting from
the filament of the previous layer; that would very likely give white, black, but it is
the result of an optimisation, not a rule. The 3MFs therefore set the plate option
**Other layers filament sequence = Customize**, range layer 2 to End, order filament 1,
filament 2 (in the 3MF: plate metadata `other_layers_print_sequence = "2 2147483646 1 2"`,
`other_layers_print_sequence_nums = 1`, the same values Bambu Studio's plate settings
dialog writes). Layers with only one filament are not affected. You can see it with
the plate icon "Customize current plate".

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
6. Plate settings (plate icon "Customize current plate"): **Other layers filament sequence** → Customize,
   layer 2 to End, order filament 1 (white), filament 2 (black).

## Layer height and line height

Plate and line are whole layers (ADR 0009): plate 19 x 0.2 mm, line 2 x 0.2 mm, of
which 1 layer is in the plate. Keep the layer height at 0.2 mm. For another layer height, export the tiles again with
matching `layer_height` and `plate_layers` (e.g. 0.28 mm and 14 layers = 3.92 mm) and
rebuild the 3MFs; otherwise layer boundaries and colour boundaries no longer match.

The line stands 0.2 mm above the plate (ADR 0011; before: 0.4 mm, ADR 0003). Whether
this bothers fast robots is open: [#2](https://github.com/kreuzlin/line-follower-tiles/issues/2).
Other variants via `line_inlay_layers` / `line_raised_layers`: `0 / 2` puts the whole
line on top (0.4 mm step), `2 / 0` makes it flush. Every inlaid layer beyond the first
adds two colour changes (the next layer starts white again). The embedded settings and
`check_3mf.py` are made for the default `1 / 1`.

## Print time

Not measured yet ([#4](https://github.com/kreuzlin/line-follower-tiles/issues/4)).

| X2D, PLA, both filaments on the main nozzle, embedded settings | line on top (0 / 2) | half inlaid (1 / 1, default) |
|---|---|---|
| zigzag | 1 h 58 min, one colour change, clean print (owner's test print) | open |
| curve | open | open |

The Bambu Studio command line (02.09.02.62, macOS) cannot produce these numbers:

- It only accepts fully resolved profiles; with `inherits` it looks for
  `machine_full/` / `process_full/` files that are not shipped and crashes.
- Before the tile 3MFs carried project settings, every two-filament run for the X2D
  crashed (segfault in `Slic3r::CLI::run`), with the 3MF and with the two STLs.
- With the embedded settings (ADR 0010) the CLI loads the 3MF and keeps all settings,
  the plate filament map and the custom filament order when exporting it again. Slicing
  stops: first with "Failed slicing the model" (return code -100) at the step that
  assigns nozzle volume types to the two extruders, with the half-inlaid tiles with
  "No valid nozzle found. Please check nozzle count." (return code 156). This also
  happened with only one filament and with completed `extruder_nozzle_*` lists, so it
  is a CLI limitation for X2D projects.

Measure in the GUI instead, or retry with a newer Bambu Studio CLI.

## Special tiles

- **`curve_inverse`** (white line on a black plate): filament 1 is **black** (plate),
  filament 2 **white** (line). Map the slots that way round when sending the print.
- **`crossing_marker`** (green turn marker): three filaments, 1 white, 2 black, 3 **green**
  (part `marker`). Three filament changes: in layer 19 white, black, green; in layer 20
  green, then black.
  The X2D file for this tile is not there yet
  ([#14](https://github.com/kreuzlin/line-follower-tiles/issues/14)).
