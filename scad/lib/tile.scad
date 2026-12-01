// tile.scad - 2D and 3D tile parts in mm, built from a pattern name.
// All parameters are explicit so the modules can be reused (e.g. overview.scad).

include <../patterns.scad>

// Line inside the tile (tile units): clipped to the square body (straight ends
// at the edges) and to the outline (never inside a slot).
module tile_line_2d(pattern, grow = 0, arc_step = ARC_STEP) {
    intersection() {
        square(2 * HALF, center = true);
        tile_outline_2d(grow);
        union() for (p = pattern_primitives(pattern))
            if (p[0] == "path") stroke_2d(p[1], LINE_W, arc_step);
            else if (p[0] != "marker") primitive_2d(p);
    }
}

// Marker fields (tile units), clipped like the line. Empty for most patterns.
module tile_marker_2d(pattern, grow = 0) {
    intersection() {
        square(2 * HALF, center = true);
        tile_outline_2d(grow);
        union() for (p = pattern_primitives(pattern)) if (p[0] == "marker") primitive_2d(p);
    }
}

// Plate of thickness plate_t. With inlay_h > 0 the top inlay_h of the plate has a
// pocket in the shape of the line (the line fills it); below that the plate is solid.
module tile_base_3d(pattern, plate_t, inlay_h, scale_xy, tab_grow, arc_step) {
    g = tab_grow / scale_xy;
    z = plate_t - inlay_h;
    union() {
        linear_extrude(z) scale([scale_xy, scale_xy]) tile_outline_2d(g);
        if (inlay_h > 0) translate([0, 0, z]) linear_extrude(inlay_h) scale([scale_xy, scale_xy])
            difference() { tile_outline_2d(g); tile_line_2d(pattern, g, arc_step); tile_marker_2d(pattern, g); }
    }
}

// Marker body: same heights as the line (pocket + raised), own part / filament.
module tile_marker_3d(pattern, plate_t, inlay_h, raised_h, scale_xy, tab_grow) {
    translate([0, 0, plate_t - inlay_h]) linear_extrude(inlay_h + raised_h) scale([scale_xy, scale_xy])
        tile_marker_2d(pattern, tab_grow / scale_xy);
}

// Line body from plate_t - inlay_h (bottom of the pocket) to plate_t + raised_h.
// Base and line touch but do not overlap; together they are the plate plus the
// raised part of the line.
module tile_line_3d(pattern, plate_t, inlay_h, raised_h, scale_xy, tab_grow, arc_step) {
    translate([0, 0, plate_t - inlay_h]) linear_extrude(inlay_h + raised_h) scale([scale_xy, scale_xy])
        tile_line_2d(pattern, tab_grow / scale_xy, arc_step);
}
