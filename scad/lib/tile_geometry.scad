// tile_geometry.scad - puzzle tile outline in tile units.
//
// Coordinates are "tile units" like the original Puzzle_Straight / Puzzle_Turn
// models: grid pitch 40, tile centre (0, 0), 1 unit = 4.8 mm after export.
// See docs/geometry.md for the full specification and a dimensioned sketch.

PITCH    = 40;      // grid pitch
HALF     = 19.95;   // half edge of the square body (0.1 unit gap between tiles)
CORNER_R = 0.5;     // corner radius of the square body
LINE_W   = 6;       // line width
MIN_RADIUS = 4.5;   // smallest allowed centreline radius (design rule)

// Ports: where a line may leave the tile, and the heading into the tile
// (degrees, 0 = east, 90 = north).
PORTS = [["N", [0, 20], -90], ["E", [20, 0], 180],
         ["S", [0, -20], 90], ["W", [-20, 0], 0]];

function port_entry(name) = let(m = [for (p = PORTS) if (p[0] == name) p])
    assert(len(m) == 1, str("unknown port ", name)) m[0];
function port_pos(name)     = port_entry(name)[1];
function port_heading(name) = port_entry(name)[2];

// --- Connectors on the north edge (the other edges are rotations) ---------

// Tab (male) at x = -10. grow > 0 makes it fatter (tighter fit), in tile units.
module tab_2d(grow = 0) {
    offset(delta = grow) union() {
        translate([-12.4, 19.45]) square([4.8, 21.21 - 19.45]);            // neck
        hull() for (x = [-13.05, -6.95]) translate([x, 22]) circle(r = 0.8); // head
    }
}

// Slot (female) at x = +10.
module slot_2d() {
    union() {
        translate([7.5, 18.99]) square([5, 20.45 - 18.99]);                 // neck
        hull() for (x = [7, 13]) translate([x, 18]) circle(r = 1);           // head
    }
}

// Square body with rounded corners.
module body_2d() {
    offset(r = CORNER_R) square(2 * (HALF - CORNER_R), center = true);
}

// Outline = (body + 4 tabs) - 4 slots. The tile is 4-fold rotation symmetric.
module tile_outline_2d(grow = 0) {
    difference() {
        union() {
            body_2d();
            for (k = [0:3]) rotate(90 * k) tab_2d(grow);
        }
        for (k = [0:3]) rotate(90 * k) slot_2d();
    }
}
