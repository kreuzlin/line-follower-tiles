// turtle.scad - centreline "turtle" and line stroking, in tile units.
//
// A path is a list of points [x, y, sharp]. sharp = true marks a vertex that
// gets a pointed (mitre) join; all other vertices get round joins.
//
// turtle(port, cmds) starts at a port, heading into the tile, and runs the
// commands:
//   ["F", d]            straight ahead by d units
//   ["L", angle, r]     arc to the left (counter-clockwise), r = centreline radius
//   ["R", angle, r]     arc to the right (clockwise)
//   ["T", angle]        sharp corner in place (+ = left)
//   ["P", "N"]          straight to a port (N, E, S, W)
//   ["G", [x, y]]       straight to a point
//
// Example:  turtle("S", [["F", 4], ["R", 90, 16], ["F", 4]])   // Puzzle_Turn

include <tile_geometry.scad>

ARC_STEP = 1;   // degrees per arc segment

function _dir(h) = [cos(h), sin(h)];
function _pt(p, sharp = false) = [p[0], p[1], sharp];

function turtle(port, cmds, arc_step = ARC_STEP) =
    let(p = port_pos(port))
    _turtle_run(cmds, 0, p, port_heading(port), [_pt(p)], arc_step);

function _turtle_run(cmds, i, pos, h, pts, step) =
    i >= len(cmds) ? pts :
    let(s = _turtle_step(cmds[i], pos, h, pts, step))
    _turtle_run(cmds, i + 1, s[0], s[1], s[2], step);

// One command -> [new position, new heading, new point list]
function _turtle_step(c, pos, h, pts, step) =
    let(op = c[0])
    op == "F" ? let(q = pos + c[1] * _dir(h)) [q, h, concat(pts, [_pt(q)])] :
    op == "L" || op == "R" ? _turtle_arc(c[1], c[2], op == "L" ? 1 : -1, pos, h, pts, step) :
    op == "T" ? [pos, h + c[1],
                 [for (k = [0:len(pts) - 1]) k == len(pts) - 1 ? _pt(pts[k], true) : pts[k]]] :
    op == "P" ? _turtle_goto(port_pos(c[1]), pos, pts) :
    op == "G" ? _turtle_goto(c[1], pos, pts) :
    assert(false, str("unknown turtle command ", c));

function _turtle_goto(q, pos, pts) =
    [q, atan2(q[1] - pos[1], q[0] - pos[0]), concat(pts, [_pt(q)])];

function _turtle_arc(angle, r, sgn, pos, h, pts, step) =
    let(
        _w = r < MIN_RADIUS ?
            echo(str("WARNING: arc radius ", r, " < ", MIN_RADIUS,
                     " units: the inner edge of the line gets very tight")) 0 : 0,
        cen = pos + r * _dir(h + sgn * 90),
        a0 = atan2(pos[1] - cen[1], pos[0] - cen[0]),
        n = max(2, floor(abs(angle) / step)),
        arc = [for (k = [1:n]) _pt(cen + r * _dir(a0 + sgn * angle * k / n))],
        last = arc[len(arc) - 1]
    ) [[last[0], last[1]], h + sgn * angle, concat(pts, arc)];

// Plain polyline -> path. sharp = true gives pointed corners at every vertex.
function polyline(points, sharp = false) = [for (p = points) _pt(p, sharp)];

// --- Pattern primitives ----------------------------------------------------
// A pattern is a list of primitives, drawn as the union of their shapes.
function path(pts)          = ["path", pts];
function ring(c, r)         = ["ring", c, r];             // r = centreline radius
function rect(p0, p1)       = ["rect", p0, p1];           // axis-parallel box
function spoke(port, len)   = path(turtle(port, [["F", len]]));
function marker(p0, p1)     = ["marker", p0, p1];         // marker field, own part (filament 3)

module primitive_2d(p, w = LINE_W) {
    if (p[0] == "path") stroke_2d(p[1], w);
    else if (p[0] == "ring")
        translate(p[1]) difference() { circle(r = p[2] + w / 2); circle(r = p[2] - w / 2); }
    else if (p[0] == "rect" || p[0] == "marker")
        translate(p[1]) square(p[2] - p[1]);
    else assert(false, str("unknown primitive ", p[0]));
}

// --- Stroking --------------------------------------------------------------
// Buffer a centreline to a line of width w with flat ends. For every vertex we
// compute the offset point(s) on the left and right side:
//   * inside of a turn: mitre point (intersection of the offset edges)
//   * outside of a round vertex: arc around the vertex (a single mitre point
//     when the turn is <= arc_step, which is the case on sampled arcs)
//   * outside of a sharp vertex: mitre point (bevel beyond mitre limit 10)
// The path is cut into chunks of CHUNK vertices; each chunk is one simple
// polygon and neighbouring chunks share their end edge exactly, so the union
// is clean (no slivers, no near-duplicate vertices) even for self-crossing
// paths such as the loop.

CHUNK = 30;

function _xy(p) = [p[0], p[1]];
function _dedup(pts) = [for (i = [0:len(pts) - 1])
    if (i == 0 || norm(_xy(pts[i]) - _xy(pts[i - 1])) > 1e-9) pts[i]];
function _unit(v) = v / norm(v);
function _left(u) = [-u[1], u[0]];

// [left points, right points] at vertex i
function _vertex_offsets(q, i, hw, step) =
    let(n = len(q), p = _xy(q[i]))
    i == 0 ? let(l = _left(_unit(_xy(q[1]) - p)) * hw) [[p + l], [p - l]] :
    i == n - 1 ? let(l = _left(_unit(p - _xy(q[n - 2]))) * hw) [[p + l], [p - l]] :
    let(
        u1 = _unit(p - _xy(q[i - 1])),
        u2 = _unit(_xy(q[i + 1]) - p),
        turn = atan2(u1[0] * u2[1] - u1[1] * u2[0], u1 * u2),       // + = left
        l1 = _left(u1), l2 = _left(u2)
    )
    abs(turn) < 1e-9 ? [[p + l1 * hw], [p - l1 * hw]] :
    let(
        ratio = 1 / cos(turn / 2),
        m = _unit(l1 + l2) * hw * ratio,         // mitre vector, left side
        s = turn > 0 ? -1 : 1,                   // outside: right (-1) or left (+1)
        k = ceil(abs(turn) / step - 1e-9),
        outer = q[i][2] ?
                    (ratio <= 10 ? [p + s * m] : [p + s * l1 * hw, p + s * l2 * hw]) :
                k <= 1 ? [p + s * m] :
                let(a1 = atan2(s * l1[1], s * l1[0]))
                [for (j = [0:k]) p + hw * _dir(a1 + turn * j / k)],
        inner = [p - s * m]
    )
    s > 0 ? [outer, inner] : [inner, outer];

module stroke_2d(pts, w = LINE_W, arc_step = ARC_STEP) {
    q = _dedup(pts);
    n = len(q);
    off = [for (i = [0:n - 1]) _vertex_offsets(q, i, w / 2, arc_step)];
    cuts = concat([for (i = [0:CHUNK:n - 2]) i], [n - 1]);
    union() for (c = [0:len(cuts) - 2]) {
        a = cuts[c]; b = cuts[c + 1];
        polygon(concat(
            [for (i = [a:b]) each off[i][0]],
            [for (i = [b:-1:a]) each [for (j = [len(off[i][1]) - 1:-1:0]) off[i][1][j]]]));
    }
}
