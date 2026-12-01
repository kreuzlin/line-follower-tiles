// patterns.scad - the line pattern library (tile units).
//
// Each entry: [name, description, function() -> list of primitives].
// Primitives (see lib/turtle.scad): path(turtle(...)), path(polyline(...)),
// ring(centre, radius), rect(p0, p1), spoke(port, length), and
// marker(p0, p1): a coloured marker field (third part, filament 3).
//
// To add a pattern, append one entry here and add its name to the `pattern`
// drop-down in line_follower_tile.scad and to scripts/patterns.txt.
// See docs/new-pattern.md.

include <lib/turtle.scad>

CHICANE_LEAD = (40 - 40 * sin(60)) / 2;

// Acute corner: up from S, 135 deg right turn (radius 4.5) back down at 45 deg,
// 45 deg left turn onto y = 0, straight to E. ACUTE_B is the diagonal length
// that brings the line back exactly onto y = 0.
ACUTE_UP = 26;
ACUTE_R = 4.5;
ACUTE_B = ((ACUTE_UP - 20) + ACUTE_R * sin(45) - ACUTE_R * (1 - cos(45))) / sin(45);

// Offset gap: the line from E bends up by OFFSET_DY (two 45 deg arcs, radius 6)
// and stops at x = 2; the line from W stops at x = -2.
OFFSET_DY = 2 * 6 * (1 - cos(45));

// Finish: 3 x 3 unit checker squares, 4 columns from x = -6, 6 rows from y = -9.
// Each square is grown by e = 0.05 units (0.24 mm) so diagonal neighbours overlap
// a little instead of touching in a single corner point (a non-manifold mesh).
function checker(x0 = -6, y0 = -9, cols = 4, rows = 6, s = 3, e = 0.05) =
    [for (i = [0:cols - 1], j = [0:rows - 1]) if ((i + j) % 2 == 0)
        rect([x0 + i * s - e, y0 + j * s - e], [x0 + (i + 1) * s + e, y0 + (j + 1) * s + e])];

// Gentle S from W to E: straight to x = -18, then y = 6 sin(2 pi u) sin(pi u)
// with u = (x + 18) / 36, straight again from x = 18. The sin(pi u) envelope
// gives zero slope at both ends, so the line meets the edges square.
function s_curve_path(n = 800) = [for (i = [0:n])
    let(x = -20 + 40 * i / n, u = (x + 18) / 36)
    _pt([x, (u <= 0 || u >= 1) ? 0 : 6 * sin(360 * u) * sin(180 * u)])];

PATTERNS = [
    ["straight", "W-E straight (same as Puzzle_Straight)",
        function() [path(turtle("W", [["F", 40]]))]],

    ["curve", "S-E 90 deg curve, radius 16 (same as Puzzle_Turn)",
        function() [path(turtle("S", [["F", 4], ["R", 90, 16], ["F", 4]]))]],

    ["curve_tight", "S-E 90 deg curve, radius 8",
        function() [path(turtle("S", [["F", 12], ["R", 90, 8], ["F", 12]]))]],

    ["corner", "S-E sharp 90 deg corner",
        function() [path(turtle("S", [["F", 20], ["T", -90], ["F", 20]]))]],

    ["chicane", "W-E bump to the side and back, radius 10",
        function() [path(turtle("W", [["F", CHICANE_LEAD], ["L", 60, 10], ["R", 120, 10],
                                      ["L", 60, 10], ["F", CHICANE_LEAD]]))]],

    ["s_curve", "W-E gentle S (sine), amplitude 6",
        function() [path(s_curve_path())]],

    ["wave", "W-E tight wave from half circles, radius 4.5, +/-9",
        function() [path(turtle("W", [["F", 2],
            ["L", 90, 4.5], ["R", 180, 4.5], ["L", 90, 4.5],      // crest
            ["R", 90, 4.5], ["L", 180, 4.5], ["R", 90, 4.5],      // trough
            ["F", 2]]))]],

    ["jog", "S-N with a bulge to the right, radius 6",
        function() [path(turtle("S", [["F", 4], ["R", 90, 6], ["L", 90, 6],
                                      ["L", 90, 6], ["R", 90, 6], ["P", "N"]]))]],

    ["zigzag", "W-E zigzag with sharp corners",
        function() [path(polyline([[-20, 0], [-15, 0], [-10, 7], [-3.5, -7],
                                   [3.5, 7], [10, -7], [15, 0], [20, 0]], sharp = true))]],

    ["meander", "W-E meander with three lanes and U-turns",
        function() [path(turtle("W", [["F", 5], ["R", 90, 5], ["F", 2],
                                      ["L", 180, 5], ["F", 14],
                                      ["R", 180, 5], ["F", 2],
                                      ["L", 90, 5], ["F", 5]]))]],

    ["loop", "W-E with a full loop the robot drives around",
        function() [path(turtle("W", [["F", 20], ["L", 360, 7], ["F", 20]]))]],

    ["gap", "W-E straight with a 5 unit (24 mm) gap",
        function() [path(polyline([[-20, 0], [-2.5, 0]])),
                    path(polyline([[2.5, 0], [20, 0]]))]],

    ["crossing", "W-E and S-N crossing",
        function() [path(turtle("W", [["F", 40]])), path(turtle("S", [["F", 40]]))]],

    ["t_junction", "W-E with a branch to S",
        function() [path(turtle("W", [["F", 40]])), spoke("S", 20)]],

    ["roundabout", "ring with spokes to all four edges",
        function() concat([ring([0, 0], 9)], [for (p = PORTS) spoke(p[0], 11)])],

    ["stop_marker", "W-E straight with a perpendicular stop bar",
        function() [path(turtle("W", [["F", 40]])), rect([-1.5, -9], [1.5, 9])]],

    ["dead_end", "line from W ends in the middle of the tile",
        function() [path(turtle("W", [["F", 20]]))]],

    ["fork", "S splits to N (straight) and E (curve, radius 16)",
        function() [path(turtle("S", [["F", 40]])),
                    path(turtle("S", [["F", 4], ["R", 90, 16], ["F", 4]]))]],

    ["acute_corner", "S-E acute 45 deg corner, rounded with radius 4.5",
        function() [path(turtle("S", [["F", ACUTE_UP], ["R", 135, ACUTE_R], ["F", ACUTE_B],
                                      ["L", 45, ACUTE_R], ["P", "E"]]))]],

    ["diagonal", "S-E with two sharp 45 deg corners",
        function() [path(polyline([[0, -20], [0, -8], [8, 0], [20, 0]], sharp = true))]],

    ["dashed", "W-E dashed line, three gaps of 3 units (14.4 mm)",
        function() [for (d = [[-20, -10], [-7, -1.5], [1.5, 7], [10, 20]])
                        path(polyline([[d[0], 0], [d[1], 0]]))]],

    ["offset_gap", "W-E gap of 4 units, the line continues 3.5 units to the side",
        function() [path(polyline([[-20, 0], [-2, 0]])),
                    path(turtle("E", [["F", 4], ["R", 45, 6], ["L", 45, 6], ["G", [2, OFFSET_DY]]]))]],

    ["narrow", "W-E, the middle section only 3 units (14.4 mm) wide",
        function() [path(polyline([[-20, 0], [-9, 0]])), rect([-11, -1.5], [11, 1.5]),
                    path(polyline([[9, 0], [20, 0]]))]],

    ["finish", "line from W ends in a checkerboard (finish)",
        function() concat([path(polyline([[-20, 0], [-6, 0]]))], checker())],

    ["crossing_marker", "W-E and S-N crossing, green marker: turn right when coming from S",
        function() [path(turtle("W", [["F", 40]])), path(turtle("S", [["F", 40]])),
                    marker([4, -11], [8, -7])]],

    ["curve_inverse", "S-E curve like 'curve', inverse colours: black plate, white line",
        function() [path(turtle("S", [["F", 4], ["R", 90, 16], ["F", 4]]))]],
];

// Tiles printed with swapped colours: filament 1 (plate) black, filament 2 (line) white
INVERSE_PATTERNS = ["curve_inverse"];
function is_inverse(name) = len([for (n = INVERSE_PATTERNS) if (n == name) n]) > 0;

function pattern_entry(name) = let(m = [for (p = PATTERNS) if (p[0] == name) p])
    assert(len(m) == 1, str("unknown pattern ", name)) m[0];
function pattern_primitives(name) = pattern_entry(name)[2]();

function has_marker(name) = len([for (p = pattern_primitives(name)) if (p[0] == "marker") p]) > 0;

// Raw line shape of a pattern (not yet clipped to the tile), without markers.
module pattern_2d(name) {
    union() for (p = pattern_primitives(name)) if (p[0] != "marker") primitive_2d(p);
}
