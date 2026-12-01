# Adding a pattern

Patterns live in [`scad/patterns.scad`](../scad/patterns.scad). A pattern is one entry
in the list `PATTERNS`:

```openscad
["name", "description", function() [ primitive, primitive, ... ]],
```

The line is the union of the primitives. Coordinates are tile units (1 unit = 4.8 mm,
tile centre (0, 0), ports N (0, 20), E (20, 0), S (0, −20), W (−20, 0)).

## Primitives

| Primitive | Draws |
|---|---|
| `path(turtle(port, cmds))` | centreline from the turtle, stroked to width 6 |
| `path(polyline(points, sharp = false))` | centreline through points; `sharp = true` gives pointed corners |
| `spoke(port, length)` | straight line from a port towards the centre |
| `ring(centre, r)` | ring with centreline radius r, width 6 |
| `rect(p0, p1)` | filled axis-parallel rectangle (e.g. a stop bar) |
| `marker(p0, p1)` | coloured marker field: own part `marker`, filament 3 (green), same heights as the line (ADR 0013) |

## Turtle commands

The turtle starts at a port and heads **into** the tile.

| Command | Meaning |
|---|---|
| `["F", d]` | straight ahead by d units |
| `["L", angle, r]` | arc to the left (counter-clockwise), r = centreline radius |
| `["R", angle, r]` | arc to the right (clockwise) |
| `["T", angle]` | sharp corner in place (+ = left), pointed (mitred) |
| `["P", "N"]` | straight to a port |
| `["G", [x, y]]` | straight to a point |

## Example: an S-to-N jog with a bulge to the left

1. Add the entry to `PATTERNS` in `scad/patterns.scad`:

   ```openscad
   ["jog_left", "S-N with a bulge to the left, radius 6",
       function() [path(turtle("S", [["F", 4], ["L", 90, 6], ["R", 90, 6],
                                     ["R", 90, 6], ["L", 90, 6], ["P", "N"]]))]],
   ```

2. Add `jog_left` to the drop-down list of `pattern` at the top of
   `scad/line_follower_tile.scad` (only needed for the Customizer).

3. Export and check:

   ```sh
   scripts/export.sh jog_left
   .venv/bin/python scripts/check_tiles.py jog_left
   ```

   A new pattern has no reference tile, so the check reports `WARN` ("no reference tile,
   reference comparison skipped") and checks everything else: watertight, sizes and
   heights (plate 0 .. 3.8 mm, pocket 3.6 .. 3.8 mm in the shape of the line, line
   3.6 .. 4.0 mm), outline against the specification, design rules, overlap. `ERROR` lines
   must be fixed. (If the new tile should be part of the published set, add the same
   pattern to `reference/python/linetiles.py` in a separate, reviewed change and
   regenerate its reference tiles.)

4. Look at `out/jog_left/jog_left.png`.

   For a published tile, `make publish` also builds and checks the 3MF. To try the line
   fully on top or flush, pass the layer counts, e.g.
   `OPENSCAD_ARGS="-D line_inlay_layers=0 -D line_raised_layers=2" scripts/export.sh jog_left`
   and `check_tiles.py --inlay-layers 0 --raised-layers 2 jog_left`.

OpenSCAD prints `WARNING: arc radius ... < 4.5` for arcs that are too tight.

## Design rules

These rules are checked by `scripts/check_tiles.py` (ADR 0007):

1. **Ports.** The line leaves the tile only at N, E, S or W, crossing the edge at a right
   angle and exactly 6 units wide, centred on the port. Checked on two cuts parallel to
   each edge (0.05 and 1 unit inside the body).
2. **Clearance to the connectors.** Outside the port windows (edge centre ± 6 units) the
   line edge stays at least **3 units** from the grid edge (|x|, |y| ≤ 17). The slots
   reach 3 units into the tile, so this keeps the line out of them.
3. **Minimum radius.** Centreline radius at least **4.5 units** (21.6 mm); the inner edge
   of the line then still has a radius of 1.5 units (7.2 mm). Sharp corners (`T`,
   `polyline(..., sharp = true)`) are exempt on purpose.
4. Base and line do not overlap; the line stays inside the outline.

Smooth functions (like the `s_curve` sine) can be added as a point list with
`path([for (...) _pt([x, y])])`; keep the curvature radius ≥ 4.5. A sine with two full
periods across the tile was rejected for this reason (ADR 0007).
