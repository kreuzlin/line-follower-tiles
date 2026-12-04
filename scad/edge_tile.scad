// edge_tile.scad - white border piece for the outside of a course.
//
// Half a tile deep (half the grid pitch), one colour, no line. The long side with
// the connectors joins a tile edge; the opposite long side slopes down to a thin
// edge. The two short sides carry one connector each (tab on one, slot on the
// other), so border pieces also join each other along the course.
//
//   openscad -D 'part="single"' -o edge.stl edge_tile.scad
//   openscad -D 'part="pair"'   -o edge_pair.stl edge_tile.scad   (two on one plate)

/* [Edge piece] */
// Which part to render: one piece, or two laid out for one print plate
part = "single"; // [single, pair]
// Length of the slope, measured from the outer edge (mm). 28.8 mm = 6 tile units keeps
// the connectors of the short sides in the full plate thickness
ramp_length = 28.8; // [10:0.1:60]
// Thickness of the outer edge in layers (2 * 0.2 = 0.4 mm)
edge_layers = 2; // [1:1:10]

/* [Print] */
// Layer height of the print profile (mm)
layer_height = 0.2; // [0.08:0.04:0.32]
// Plate thickness in layers, as for the tiles (19 * 0.2 = 3.8 mm)
plate_layers = 19; // [10:1:30]
// x/y scale, mm per tile unit; 4.8 like the tiles. Do not change for compatible pieces
scale_xy = 4.8;
// Grow the puzzle tabs (mm): + = fatter/tighter, - = looser, 0 = like the tiles
tab_grow = 0; // [-0.3:0.01:0.3]
// Gap between the two pieces of part "pair" (mm)
pair_gap = 5; // [2:0.5:20]

/* [Hidden] */
$fn = 360;

include <lib/tile_geometry.scad>

plate_thickness = plate_layers * layer_height;
edge_thickness = edge_layers * layer_height;

assert(edge_layers >= 1 && edge_layers < plate_layers, "edge_layers must be between 1 and plate_layers - 1");
assert(ramp_length > 0 && ramp_length < HALF * scale_xy, "ramp_length must be shorter than the piece is deep");

// Outline in tile units: the half of a tile below y = 0. From the tile it keeps the
// whole south edge (tab at x = +10, slot at x = -10), the tab of the west edge and the
// slot of the east edge (both at y = -10). The outer edge lies on y = 0.
module edge_outline_2d(grow = 0) {
    difference() {
        union() {
            translate([-HALF + CORNER_R, -HALF + CORNER_R])
                offset(r = CORNER_R) square([2 * (HALF - CORNER_R), HALF - 2 * CORNER_R]);
            rotate(90) tab_2d(grow);     // west side
            rotate(180) tab_2d(grow);    // south side (towards the tile)
        }
        rotate(180) slot_2d();           // south side
        rotate(270) slot_2d();           // east side
    }
}

// Side profile (y, z) in mm: full thickness, then a straight slope down to the
// outer edge at y = 0.
module edge_profile_2d(depth) {
    polygon([[-depth, 0], [0, 0], [0, edge_thickness],
             [-ramp_length, plate_thickness], [-depth, plate_thickness]]);
}

module edge_tile_3d() {
    intersection() {
        linear_extrude(plate_thickness) scale([scale_xy, scale_xy])
            edge_outline_2d(tab_grow / scale_xy);
        // profile in the y/z plane, extruded along x
        translate([-PITCH * scale_xy, 0, 0]) rotate([90, 0, 90])
            linear_extrude(2 * PITCH * scale_xy) edge_profile_2d(PITCH * scale_xy);
    }
}

// Depth of one piece including the tab towards the tile (tile units).
EDGE_DEPTH = 22.8;

if (part == "single") edge_tile_3d();
else if (part == "pair") {
    edge_tile_3d();
    translate([0, EDGE_DEPTH * scale_xy + pair_gap, 0]) edge_tile_3d();
}
else assert(false, str("unknown part ", part));
