// line_follower_tile.scad - parametric puzzle floor tile for robot line followers.
//
// Open in OpenSCAD and use the Customizer, or export from the command line:
//   openscad -D 'pattern="curve"' -D 'part="base"' -o curve_base.stl line_follower_tile.scad
// scripts/export.sh exports all patterns.
//
// The plate is white (filament 1), the line black (filament 2). In the default
// "raised" mode the line sits on top of the plate as line_layers layers, so the
// printer changes colour only once per tile.

/* [Tile] */
// Line pattern (see patterns.scad)
pattern = "curve"; // [straight, curve, curve_tight, corner, chicane, s_curve, wave, jog, zigzag, meander, loop, gap, crossing, t_junction, roundabout, stop_marker, dead_end]
// Which part to render: export "base" and "line" as separate STLs
part = "both"; // [base, line, both]
// raised = line printed on top of the plate (one colour change); inlay = line flush, sunk into the plate
line_mode = "raised"; // [raised, inlay]

/* [Print] */
// Layer height of the print profile (mm)
layer_height = 0.2; // [0.08:0.04:0.32]
// Line height (raised) or depth (inlay) in layers: line_layers * layer_height
line_layers = 2; // [1:1:6]
// Plate thickness (mm); 3.9 = original 3 units * 130 %
plate_thickness = 3.9; // [2:0.1:6]
// x/y scale, mm per tile unit; 4.8 = original 480 % (tile pitch 192 mm). Do not change for compatible tiles
scale_xy = 4.8;
// Grow the puzzle tabs (mm): + = fatter/tighter, - = looser, 0 = exactly like the original
tab_grow = 0; // [-0.3:0.01:0.3]

/* [Resolution] */
// Degrees per arc segment of the line centreline
arc_step = 1; // [0.5:0.5:5]

/* [Hidden] */
$fn = 360;   // circles (connector heads, ring, corners) at 1 degree per segment

include <lib/tile.scad>

line_height = line_layers * layer_height;
ARC_STEP = arc_step;   // overrides the library default (last assignment wins in OpenSCAD)

assert(line_mode == "raised" || line_mode == "inlay", "line_mode must be raised or inlay");
assert(line_mode == "raised" || line_height < plate_thickness, "inlay deeper than the plate");

if (part == "base" || part == "both") color("white")
    tile_base_3d(pattern, line_mode, plate_thickness, line_height, scale_xy, tab_grow, arc_step);
if (part == "line" || part == "both") color("black")
    tile_line_3d(pattern, line_mode, plate_thickness, line_height, scale_xy, tab_grow, arc_step);

// Data dumps for the scripts (no geometry):
if (part == "centreline")    // pattern primitives, read by scripts/check_tiles.py
    for (p = pattern_primitives(pattern)) echo(str("PRIMITIVE ", p));
if (part == "list")          // all pattern names, read by scripts/export.sh
    for (p = PATTERNS) echo(str("PATTERN ", p[0], " | ", p[1]));
