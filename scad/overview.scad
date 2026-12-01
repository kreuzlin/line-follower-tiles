// overview.scad - all patterns side by side (top view), for docs and checks.
//   openscad --projection=ortho --camera=0,0,0,0,0,0,0 --viewall -o overview.png overview.scad

include <lib/tile.scad>

columns = 4;
gap = 60;          // mm between tiles
scale_xy = 4.8;
$fn = 360;

step = PITCH * scale_xy + gap;
for (i = [0:len(PATTERNS) - 1]) {
    name = PATTERNS[i][0];
    translate([(i % columns) * step, -floor(i / columns) * step]) {
        color(is_inverse(name) ? "black" : "white") tile_base_3d(name, 3.8, 0.2, scale_xy, 0, 1);
        color(is_inverse(name) ? "white" : "black") tile_line_3d(name, 3.8, 0.2, 0.2, scale_xy, 0, 1);
        if (has_marker(name)) color("green") tile_marker_3d(name, 3.8, 0.2, 0.2, scale_xy, 0);
        color("dimgray") translate([0, -PITCH * scale_xy / 2 - 32, 0])
            linear_extrude(1) text(name, size = 18, halign = "center", font = "Liberation Sans");
    }
}
