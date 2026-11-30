# Line follower puzzle tiles

Tiles for the robot line-following course, rebuilt from `Puzzle_Straight.stl` and
`Puzzle_Turn.stl` (same connectors, same grid, same line width) plus new patterns.

All files are **already scaled** (480 % / 480 % / 130 %): 218.9 x 218.9 x 3.9 mm,
grid pitch 192 mm, line width 28.8 mm. Do not scale them again in the slicer.

The original files hide the line as a 0.013 mm deep step for the slicer's auto painter.
Here the line is a separate part instead: a 0.6 mm deep inlay in the top surface.

## Printing on the Bambu Lab X2D

1. Open `tiles/<name>.3mf` in Bambu Studio and pick the X2D printer profile.
2. Filament 1 = white PLA (base), filament 2 = black PLA, matte if possible
   (less glare for light sensors). The 3MF assigns part "base" to filament 1 and
   part "line" to filament 2. If both parts show up as filament 1, select the part
   "line" in the object list and set it to filament 2.
3. Put black on the other nozzle than white, so no colour change purge is needed.
4. Suggested: 0.2 mm layers, 15 % infill, no supports, no brim.
5. Optional: for a matte, glare-free surface flip the tile ("Lay on face") and print it
   face down on the textured PEI plate. The line then sits in the first layers.

Fallback (if the 3MF does not load as expected): select `<name>_base.stl` and
`<name>_line.stl` together, import, answer "yes" when asked to load them as one object
with multiple parts, then set the part "line" to filament 2.

## Patterns

Run `python3 linetiles.py --list`. See `tiles/overview.png`.

## Making new tiles

```
pip install numpy shapely manifold3d trimesh mapbox_earcut matplotlib
python3 linetiles.py                 # all patterns -> tiles/
python3 linetiles.py wave loop       # selected patterns
python3 linetiles.py --line-depth 1.0 --tab-grow 0.2   # deeper line, tighter fit
```

New patterns are small functions in `linetiles.py`; the docstring at the top explains
the coordinates (tile units, 1 unit = 4.8 mm), the Turtle helper and the design rules.
The script warns when a line runs into a puzzle slot, leaves the tile outside an edge
centre, or bends tighter than radius 4.5 units.

### Raised line (one colour change per tile)

```
python3 linetiles.py --raised --line-depth 0.4 -o tiles_raised
```

The plate is printed completely in white (3.9 mm), then the printer changes to black once
and prints the line on top (0.4 mm = 2 layers at 0.2 mm). Much faster on a single nozzle,
but the line stands 0.4 mm proud of the surface (electrical tape is about 0.15 mm).
Keep `--line-depth` a multiple of the layer height (e.g. 0.56 for 0.28 mm layers).
The folder `tiles_raised` contains this variant.

`--tab-grow` changes the puzzle fit: the original has 0.48 mm play per side after
scaling. Leave it at 0 if tiles printed from the original files must fit too.
