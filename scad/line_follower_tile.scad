// line_follower_tile.scad - parametric puzzle floor tile for robot line followers.
//
// Open in OpenSCAD and use the Customizer, or export from the command line:
//   openscad -D 'pattern="curve"' -D 'part="base"' -o curve_base.stl line_follower_tile.scad
// scripts/export.sh exports all patterns.
//
// The plate is white (filament 1), the line black (filament 2), marker fields
// green (filament 3, only crossing_marker); inverse patterns swap white and black. By default the
// line is 2 layers thick and half inlaid (ADR 0011): 1 layer sits in a pocket in
// the top plate layer, 1 layer stands above the plate. The printer changes colour
// only once per tile: in the top plate layer, white first, then black.

/* [Tile] */
// Line pattern (see patterns.scad)
pattern = "curve"; // [straight, curve, curve_tight, corner, chicane, s_curve, wave, jog, zigzag, meander, loop, gap, crossing, t_junction, roundabout, stop_marker, dead_end, fork, acute_corner, diagonal, dashed, offset_gap, narrow, finish, crossing_marker, curve_inverse]
// Which part to render: export "base", "line" (and "marker" if the pattern has one) as separate STLs
part = "both"; // [base, line, marker, both]

/* [Print] */
// Layer height of the print profile (mm)
layer_height = 0.2; // [0.08:0.04:0.32]
// Line layers inside the plate (pocket in the top plate layers). More than 1 adds colour changes
line_inlay_layers = 1; // [0:1:6]
// Line layers above the plate. 0/2 = line on top (raised), 2/0 = line flush (inlay)
line_raised_layers = 1; // [0:1:6]
// Plate thickness in layers: plate_thickness = plate_layers * layer_height (19 * 0.2 = 3.8 mm).
// Whole layers, so plate, pocket and line start and end on layer boundaries
plate_layers = 19; // [10:1:30]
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

// Plate and line are whole layers (ADR 0009): every layer has one colour, except
// the top plate layer when the line is inlaid one layer (ADR 0011): white around
// the pocket, then black in it. That is the only colour change per tile.
plate_thickness = plate_layers * layer_height;
inlay_depth = line_inlay_layers * layer_height;
raised_height = line_raised_layers * layer_height;
ARC_STEP = arc_step;   // overrides the library default (last assignment wins in OpenSCAD)

function is_whole(n) = n == floor(n);
assert(is_whole(plate_layers) && is_whole(line_inlay_layers) && is_whole(line_raised_layers),
       "plate_layers, line_inlay_layers and line_raised_layers must be whole numbers");
assert(layer_height > 0, "layer_height must be > 0");
assert(line_inlay_layers >= 0 && line_raised_layers >= 0, "line layer counts must be >= 0");
assert(line_inlay_layers < plate_layers, "line_inlay_layers must be smaller than plate_layers");
assert(line_inlay_layers + line_raised_layers >= 1, "the line needs at least 1 layer");
if (line_inlay_layers > 1)
    echo(str("WARNING: line_inlay_layers = ", line_inlay_layers,
             ": more than one inlay layer adds colour changes"));
echo(str("TILE plate ", plate_thickness, " mm (", plate_layers, " layers), line ",
         plate_thickness - inlay_depth, " .. ", plate_thickness + raised_height, " mm (",
         line_inlay_layers, " inlaid + ", line_raised_layers, " raised layers), total ",
         plate_thickness + raised_height, " mm"));

plate_colour = is_inverse(pattern) ? "black" : "white";
line_colour = is_inverse(pattern) ? "white" : "black";
if (part == "base" || part == "both") color(plate_colour)
    tile_base_3d(pattern, plate_thickness, inlay_depth, scale_xy, tab_grow, arc_step);
if (part == "line" || part == "both") color(line_colour)
    tile_line_3d(pattern, plate_thickness, inlay_depth, raised_height, scale_xy, tab_grow, arc_step);
if ((part == "marker" || part == "both") && has_marker(pattern)) color("green")
    tile_marker_3d(pattern, plate_thickness, inlay_depth, raised_height, scale_xy, tab_grow);

// Data dumps for the scripts (no geometry):
if (part == "centreline")    // pattern primitives, read by scripts/check_tiles.py
    for (p = pattern_primitives(pattern)) echo(str("PRIMITIVE ", p));
if (part == "list")          // all pattern names, read by scripts/export.sh
    for (p = PATTERNS) echo(str("PATTERN ", p[0], " | ", p[1]));
if (part == "has_marker")    // read by scripts/export.sh
    echo(str("HAS_MARKER ", has_marker(pattern)));
