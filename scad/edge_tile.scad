// edge_tile.scad - white one-colour pieces: border and corner pieces for the outside of
// a course, and a blank tile without a line.
//
// Border piece: half a tile deep (half the grid pitch), one colour, no line. The long
// side with the connectors joins a tile edge; the opposite long side slopes down to a
// thin edge. The two short sides carry one connector each (tab on one, slot on the
// other), so border pieces also join each other along the course.
//
// Corner piece: a quarter of a tile, for the square where two borders meet at a corner
// of the course. A tab on one inner side and a slot on the other join the two border
// pieces; the two outer sides slope down like the borders and meet in a mitre.
//
//   openscad -D 'part="single"'    -o edge.stl      edge_tile.scad
//   openscad -D 'part="pair"'      -o edge_x2.stl   edge_tile.scad   (two on one plate)
//   openscad -D 'part="corner"'    -o edge_corner.stl    edge_tile.scad
//   openscad -D 'part="corner_x4"' -o edge_corner_x4.stl edge_tile.scad   (four on one plate)
//
// Blank tile: a whole tile, plate only, no line and no pocket.
//
//   openscad -D 'part="blank"'     -o blank.stl          edge_tile.scad

/* [Edge piece] */
// Which part to render: one border piece, two of them laid out for one print plate,
// one corner piece, four of them for one plate, or a blank tile
part = "single"; // [single, pair, corner, corner_x4, blank]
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
// Gap between the pieces of the parts "pair" and "corner_x4" (mm)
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

// The side profile as a solid: slope towards the outer edge at y = 0, extruded along x.
module slope_y_3d() {
    translate([-PITCH * scale_xy, 0, 0]) rotate([90, 0, 90])
        linear_extrude(2 * PITCH * scale_xy) edge_profile_2d(PITCH * scale_xy);
}

module edge_tile_3d() {
    intersection() {
        linear_extrude(plate_thickness) scale([scale_xy, scale_xy])
            edge_outline_2d(tab_grow / scale_xy);
        slope_y_3d();
    }
}

// Corner piece, outline in tile units: the quarter of a tile with x <= 0 and y <= 0.
// From the tile it keeps the tab of the west edge (at y = -10) and the slot of the south
// edge (at x = -10). The outer edges lie on x = 0 and y = 0. In the grid this is the
// quarter of the (missing) tile diagonally outside a corner tile of the course: its tab
// goes into the slot at the end of the border piece on one side, its slot takes the tab
// at the end of the border piece on the other side. The same piece fits all four corners.
module corner_outline_2d(grow = 0) {
    difference() {
        union() {
            translate([-HALF + CORNER_R, -HALF + CORNER_R])
                offset(r = CORNER_R) square([HALF - 2 * CORNER_R, HALF - 2 * CORNER_R]);
            rotate(90) tab_2d(grow);     // west side
        }
        rotate(180) slot_2d();           // south side
    }
}

// Slopes towards both outer edges (y = 0 and x = 0); they meet in a mitre.
module corner_tile_3d() {
    intersection() {
        linear_extrude(plate_thickness) scale([scale_xy, scale_xy])
            corner_outline_2d(tab_grow / scale_xy);
        slope_y_3d();
        rotate(-90) slope_y_3d();
    }
}

// Depth of one border piece including the tab towards the tile (tile units); the corner
// piece is this wide including its tab, and HALF deep.
EDGE_DEPTH = 22.8;

if (part == "single") edge_tile_3d();
else if (part == "pair") {
    edge_tile_3d();
    translate([0, EDGE_DEPTH * scale_xy + pair_gap, 0]) edge_tile_3d();
}
else if (part == "corner") corner_tile_3d();
else if (part == "corner_x4") {
    for (i = [0, 1], j = [0, 1])
        translate([i * (EDGE_DEPTH * scale_xy + pair_gap), j * (HALF * scale_xy + pair_gap), 0])
            corner_tile_3d();
}
else if (part == "blank")
    linear_extrude(plate_thickness) scale([scale_xy, scale_xy]) tile_outline_2d(tab_grow / scale_xy);
else assert(false, str("unknown part ", part));
