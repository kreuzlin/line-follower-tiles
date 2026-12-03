# Printing on the Anycubic Kobra S1

For the Anycubic Kobra S1 (with ACE Pro) and **Anycubic Slicer Next**. Use the files
ending in **`_anycubic_kobra_s1.3mf`**. The `_bambu_x2d.3mf` files are for the Bambu Lab
X2D and do not fit this printer.

Each tile is one object with two parts: **base** (white plate, 19 layers = 3.8 mm, with
a pocket in the shape of the line in its top layer) and **line** (black, 3.6 .. 4.0 mm:
1 layer in the pocket, 1 layer above the plate; ADR 0011). The printer prints layers
1 .. 18 white, layer 19 white around the pocket, changes to black once, fills the
pocket, and prints layer 20 black. **Do not colour anything with the paint tool**: the
line is its own part already.

The files are at final size (218.88 x 218.88 mm). **Do not scale them.**

## Normal case: open the 3MF, slice, print

1. Load white PLA and black PLA into the ACE Pro. Matte black is better for light
   sensors ([#7](https://github.com/kreuzlin/line-follower-tiles/issues/7)).
2. In Anycubic Slicer Next: **File > Open Project** and choose
   `tiles/<name>/<name>_anycubic_kobra_s1.3mf`, e.g. `tiles/wave/wave_anycubic_kobra_s1.3mf`.
   If the slicer asks whether to load the project's settings, answer yes.
3. Check in the object list: one object with the parts `base` (filament 1) and `line`
   (filament 2).
4. Slice. In the preview the first black layer is layer **19** (3.80 mm) and the print
   has **one** filament change. Print, and map filament 1 to the white and filament 2
   to the black ACE slot.

Set in the file (ADR 0012), from the official Kobra S1 system profiles of Anycubic
Slicer Next:

| | Setting |
|---|---|
| Printer | Anycubic Kobra S1 0.4 nozzle |
| Plate | Textured PEI Plate |
| Filament 1 | Anycubic PLA, white → part `base` |
| Filament 2 | Anycubic PLA, black → part `line` |
| Process | 0.20mm Standard @Anycubic Kobra S1 0.4 nozzle, changed: |
| Layer height | 0.2 mm (first layer 0.2 mm) |
| Top / bottom shell | **5** / 2 layers (shell thickness minimums 0; 3 top layers gave an uneven top, ADR 0015) |
| Walls | 2 |
| Sparse infill | 15 % |
| Thick internal bridges | **on**: the bridge layer over the sparse infill as 0.4 mm strands (ADR 0014) |
| Supports, brim | off |
| Prime tower | **off**: the Kobra S1 purges into its chute at the colour change |
| Other layers filament sequence (plate setting) | **Customize**: layers 2 .. end, filament 1, then 2 |

Another PLA brand is fine: choose its profile for filament 1 and 2 after opening. Keep
the layer height at **0.2 mm**; the plate and the line are built on that layer grid
(ADR 0009). With another layer height the colours no longer change at the right layer.

These files were checked against the profiles and the 3MF loader of Anycubic Slicer
Next (source code), not yet in the slicer itself:
[#11](https://github.com/kreuzlin/line-follower-tiles/issues/11). If the slicer shows
something different from the table, please note it there.

## Special tiles

- **`curve_inverse`** (white line on a black plate): filament 1 is **black** (plate),
  filament 2 **white** (line). Map the slots that way round when sending the print.
- **`crossing_marker`** (green turn marker): three filaments, 1 white, 2 black, 3 **green**
  (part `marker`). Three filament changes: in layer 19 white, black, green; in layer 20
  green, then black.

## Fallback: STLs with manual settings

Use this only if the 3MF does not open as expected.

1. Select `<name>_base.stl` and `<name>_line.stl` **together** and import them. Answer
   **Yes** when the slicer asks whether to load them as a single object with multiple
   parts. Importing only `<name>_base.stl` and painting the line gives a black area
   several layers deep and many colour changes.
2. Printer **Anycubic Kobra S1 0.4 nozzle**. Filament 1 = white PLA, filament 2 = black
   PLA. Set the part `line` to filament 2.
3. Process **0.20mm Standard @Anycubic Kobra S1 0.4 nozzle** (layer height 0.2 mm), then:
   top shell layers 5, top shell thickness 0, bottom shell layers 2, bottom shell
   thickness 0, wall loops 2, sparse infill 15 %, thick internal bridges on (Quality),
   supports off, brim none.
4. **Prime tower: off.**
5. Plate settings: **Other layers filament sequence** → Customize, layer 2 to End, order
   filament 1 (white), filament 2 (black).
