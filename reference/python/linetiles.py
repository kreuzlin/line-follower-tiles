#!/usr/bin/env python3
"""
linetiles.py - generator for puzzle floor tiles for robot line-following courses.

Rebuilds the "Puzzle_Straight" / "Puzzle_Turn" tile geometry (same puzzle
connectors, same line width, same grid) and lets you design new tiles with
any line pattern. Each tile is written as:

  <name>.3mf        one object, two parts: "base" (filament 1) and "line"
                    (filament 2), ready for Bambu Studio / X2D dual nozzle
  <name>_base.stl   fallback: base plate only
  <name>_line.stl   fallback: line inlay only
  <name>.png        top-view preview

Coordinates
-----------
Patterns are drawn in "tile units", exactly like the original model:
  * the tile grid pitch is 40 units, the tile centre is (0, 0)
  * the square body spans -19.95 .. +19.95
  * the line is 6 units wide
  * the line must leave the tile at an edge centre (a "port"):
        N = (0, 20)   E = (20, 0)   S = (0, -20)   W = (-20, 0)
    and should cross the edge at a right angle, so every tile fits every
    other tile in any rotation.
At export the tile is scaled like the original instructions say:
  x/y * 4.8, thickness 3 units * 1.3 = 3.9 mm   ->  1 unit = 4.8 mm,
  tile pitch 192 mm, line width 28.8 mm.

Adding your own pattern
-----------------------
Write a function decorated with @pattern that returns a shapely geometry
(the black area), for example with the Turtle helper:

    @pattern("my_jog", "S-N with a bulge to the right")
    def my_jog():
        t = Turtle("S")            # start at port S, heading north into the tile
        t.forward(4)
        t.right(90, 6)             # arc: 90 degrees clockwise, centreline radius 6
        t.left(90, 6)
        t.left(90, 6)
        t.right(90, 6)
        t.to_port("N")             # straight on to N
        return t.stroke()          # buffer the centreline to the line width

Then run:  python3 linetiles.py my_jog
Run       python3 linetiles.py --list     to see all patterns.

Design rules (checked automatically, warnings on stderr):
  * the line leaves the tile only at N/E/S/W, at a right angle to the edge
  * keep the line edge at least ~3 units from the tile edge elsewhere,
    the puzzle slots reach 3 units into the tile
  * centreline radius >= 4.5 units (MIN_RADIUS), otherwise the inside of
    the line becomes pointed and robots struggle
  * several paths can be combined with unary_union([...])

Requirements: pip install numpy shapely manifold3d trimesh mapbox_earcut matplotlib
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import uuid
import zipfile

import numpy as np
from shapely import affinity, set_precision
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

# ---------------------------------------------------------------------------
# Original tile geometry (tile units)
# ---------------------------------------------------------------------------
PITCH = 40.0          # grid pitch
HALF = 19.95          # half edge of the square body (0.1 gap between tiles)
CORNER_R = 0.5        # corner radius of the square body
LINE_W = 6.0          # line width
THICK_UNITS = 3.0     # original thickness

# Export defaults (from the printing instructions: 480 %, 480 %, 130 %)
SCALE_XY = 4.8
SCALE_Z = 1.3
LINE_DEPTH_MM = 0.6   # depth of the coloured inlay (3 layers at 0.2 mm)

PORTS = {"N": (0.0, 20.0), "E": (20.0, 0.0), "S": (0.0, -20.0), "W": (-20.0, 0.0)}
INWARD = {"N": -90.0, "E": 180.0, "S": 90.0, "W": 0.0}   # heading into the tile

ARC_STEP_DEG = 1.0    # arc sampling
MIN_RADIUS = 4.5      # smallest sensible centreline radius (inner edge 1.5 units = 7 mm)


def _tab_and_slot(tab_grow: float = 0.0):
    """Connector features for the top (N) edge; other edges are rotations.
    Tab (male) sits at x = -10, slot (female) at x = +10."""
    tab = unary_union([
        box(-12.4, HALF - 0.5, -7.6, 21.2 + 0.01),                     # neck
        LineString([(-13.05, 22.0), (-6.95, 22.0)]).buffer(0.8, quad_segs=32),  # head
    ])
    if tab_grow:
        tab = tab.buffer(tab_grow, join_style="mitre")
    slot = unary_union([
        box(7.5, 19.0 - 0.01, 12.5, HALF + 0.5),
        LineString([(7.0, 18.0), (13.0, 18.0)]).buffer(1.0, quad_segs=32),
    ])
    return tab, slot


def tile_outline(tab_grow_mm: float = 0.0) -> Polygon:
    """Outline of one puzzle tile in tile units.
    tab_grow_mm > 0 makes the tabs fatter (tighter fit), < 0 looser.
    Default 0 reproduces the original exactly."""
    tab, slot = _tab_and_slot(tab_grow_mm / SCALE_XY)
    body = box(-HALF + CORNER_R, -HALF + CORNER_R, HALF - CORNER_R, HALF - CORNER_R
               ).buffer(CORNER_R, quad_segs=16)
    tabs = [affinity.rotate(tab, 90 * k, origin=(0, 0)) for k in range(4)]
    slots = [affinity.rotate(slot, 90 * k, origin=(0, 0)) for k in range(4)]
    out = unary_union([body] + tabs).difference(unary_union(slots))
    return set_precision(out, 1e-5)


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------
class Turtle:
    """Draws a centreline. Headings in degrees, 0 = east, 90 = north."""

    def __init__(self, port: str | None = None, x: float = 0.0, y: float = 0.0,
                 heading: float = 0.0):
        if port:
            x, y = PORTS[port]
            heading = INWARD[port]
        self.x, self.y, self.h = x, y, heading
        self.pts = [(x, y)]
        self.sharp = False          # True once a sharp corner was used

    def forward(self, d: float):
        self.x += d * math.cos(math.radians(self.h))
        self.y += d * math.sin(math.radians(self.h))
        self.pts.append((self.x, self.y))
        return self

    def _arc(self, angle: float, radius: float, sign: int):
        if radius < MIN_RADIUS:
            print(f"WARNING: arc radius {radius} < {MIN_RADIUS} units: the inner edge of the "
                  "line gets very tight or pointed", file=sys.stderr)
        # centre of the turning circle
        cx = self.x + radius * math.cos(math.radians(self.h + sign * 90))
        cy = self.y + radius * math.sin(math.radians(self.h + sign * 90))
        a0 = math.atan2(self.y - cy, self.x - cx)
        n = max(2, int(abs(angle) / ARC_STEP_DEG))
        for i in range(1, n + 1):
            a = a0 + sign * math.radians(angle) * i / n
            self.pts.append((cx + radius * math.cos(a), cy + radius * math.sin(a)))
        self.x, self.y = self.pts[-1]
        self.h += sign * angle
        return self

    def left(self, angle: float, radius: float):
        """Arc turning left (counter-clockwise), radius = centreline radius."""
        return self._arc(angle, radius, +1)

    def right(self, angle: float, radius: float):
        """Arc turning right (clockwise)."""
        return self._arc(angle, radius, -1)

    def turn(self, angle: float):
        """Sharp corner in place (+ = left). Gives a pointed corner."""
        self.h += angle
        self.sharp = True
        return self

    def goto(self, x: float, y: float):
        """Straight segment to a point (heading follows)."""
        self.h = math.degrees(math.atan2(y - self.y, x - self.x))
        self.x, self.y = x, y
        self.pts.append((x, y))
        return self

    def to_port(self, port: str):
        """Straight segment to a port. Arrive at a right angle to the edge
        (heading = opposite of INWARD[port]) for a clean joint."""
        return self.goto(*PORTS[port])

    def stroke(self, width: float = LINE_W):
        return stroke(self.pts, width, sharp=self.sharp)


def stroke(points, width: float = LINE_W, sharp: bool = False):
    """Buffer a centreline (list of points) to a line of the given width."""
    ls = LineString(points)
    return ls.buffer(width / 2, cap_style="flat",
                     join_style="mitre" if sharp else "round",
                     mitre_limit=10.0, quad_segs=32)


def curve(fn, t0: float = 0.0, t1: float = 1.0, n: int = 400, width: float = LINE_W):
    """Stroke a parametric centreline fn(t) -> (x, y).
    Warns if the curve gets tighter than MIN_RADIUS somewhere."""
    pts = np.array([fn(t0 + (t1 - t0) * i / n) for i in range(n + 1)], dtype=float)
    d1 = np.gradient(pts, axis=0)
    d2 = np.gradient(d1, axis=0)
    k = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum(
        (d1 ** 2).sum(axis=1) ** 1.5, 1e-12)
    if k.max() > 1 / MIN_RADIUS:
        print(f"WARNING: curve radius goes down to {1 / k.max():.2f} units "
              f"(< {MIN_RADIUS}); reduce the amplitude", file=sys.stderr)
    return stroke(pts, width)


def ring(cx: float, cy: float, r: float, width: float = LINE_W):
    return Point(cx, cy).buffer(r + width / 2, quad_segs=64).difference(
        Point(cx, cy).buffer(r - width / 2, quad_segs=64))


def spoke(port: str, length: float):
    """Straight line from a port towards the centre."""
    return Turtle(port).forward(length).stroke()


# ---------------------------------------------------------------------------
# Pattern library
# ---------------------------------------------------------------------------
PATTERNS: dict[str, tuple] = {}


def pattern(name: str, description: str):
    def deco(fn):
        PATTERNS[name] = (fn, description)
        return fn
    return deco


@pattern("straight", "W-E straight (same as Puzzle_Straight)")
def p_straight():
    return Turtle("W").forward(40).stroke()


@pattern("curve", "S-E 90 deg curve, radius 16 (same as Puzzle_Turn)")
def p_curve():
    return Turtle("S").forward(4).right(90, 16).forward(4).stroke()


@pattern("curve_tight", "S-E 90 deg curve, radius 8")
def p_curve_tight():
    return Turtle("S").forward(12).right(90, 8).forward(12).stroke()


@pattern("corner", "S-E sharp 90 deg corner")
def p_corner():
    return Turtle("S").forward(20).turn(-90).forward(20).stroke()


@pattern("chicane", "W-E bump to the side and back, radius 10")
def p_chicane():
    lead = (40 - 4 * 10 * math.sin(math.radians(60))) / 2
    return (Turtle("W").forward(lead).left(60, 10).right(120, 10)
            .left(60, 10).forward(lead).stroke())


@pattern("s_curve", "W-E gentle S (sine), amplitude 6")
def p_s_curve():
    # sin(pi*t) envelope: zero slope at both ends -> line meets the edges square
    lead, a = 2.0, 6.0
    return curve(lambda t: (-20 + 40 * t,
                            0.0 if t < lead / 40 or t > 1 - lead / 40 else
                            a * math.sin(2 * math.pi * (t * 40 - lead) / (40 - 2 * lead))
                            * math.sin(math.pi * (t * 40 - lead) / (40 - 2 * lead))),
                 n=800)


@pattern("wave", "W-E tight wave from half circles, radius 4.5, +/-9")
def p_wave():
    r = 4.5                                          # arcs use 8 * r = 36 units
    t = Turtle("W").forward(2)
    t.left(90, r).right(180, r).left(90, r)          # crest
    t.right(90, r).left(180, r).right(90, r)         # trough
    return t.forward(2).stroke()


@pattern("jog", "S-N with a bulge to the right, radius 6")
def p_jog():
    t = Turtle("S").forward(4)
    t.right(90, 6).left(90, 6).left(90, 6).right(90, 6)
    return t.to_port("N").stroke()


@pattern("zigzag", "W-E zigzag with sharp corners")
def p_zigzag():
    pts = [(-20, 0), (-15, 0), (-10, 7), (-3.5, -7), (3.5, 7), (10, -7), (15, 0), (20, 0)]
    return stroke(pts, sharp=True)


@pattern("meander", "W-E meander with three lanes and U-turns")
def p_meander():
    # keep |y| + LINE_W/2 below 17, otherwise the line runs into the slots
    t = Turtle("W")
    t.forward(5).right(90, 5).forward(2)          # down into lane x = -10
    t.left(180, 5).forward(14)                    # up lane x = 0
    t.right(180, 5).forward(2)                    # down lane x = +10
    t.left(90, 5).forward(5)                      # out to E
    return t.stroke()


@pattern("loop", "W-E with a full loop the robot drives around")
def p_loop():
    return Turtle("W").forward(20).left(360, 7).forward(20).stroke()


@pattern("gap", "W-E straight with a 5 unit (24 mm) gap")
def p_gap():
    g = 5.0
    return unary_union([stroke([(-20, 0), (-g / 2, 0)]), stroke([(g / 2, 0), (20, 0)])])


@pattern("crossing", "W-E and S-N crossing")
def p_crossing():
    return unary_union([Turtle("W").forward(40).stroke(), Turtle("S").forward(40).stroke()])


@pattern("t_junction", "W-E with a branch to S")
def p_t_junction():
    return unary_union([Turtle("W").forward(40).stroke(), spoke("S", 20)])


@pattern("roundabout", "ring with spokes to all four edges")
def p_roundabout():
    r = 9.0
    return unary_union([ring(0, 0, r)] + [spoke(p, 20 - r) for p in PORTS])


@pattern("stop_marker", "W-E straight with a perpendicular stop bar")
def p_stop_marker():
    bar = box(-1.5, -9, 1.5, 9)
    return unary_union([Turtle("W").forward(40).stroke(), bar])


@pattern("dead_end", "line from W ends in the middle of the tile")
def p_dead_end():
    return Turtle("W").forward(20).stroke()


# ---------------------------------------------------------------------------
# Mesh building and export
# ---------------------------------------------------------------------------
def _polys(geom):
    if geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    return [g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon) and g.area > 1e-6]


def check_pattern(line_geom) -> list[str]:
    """Design rule checks in tile units. Returns a list of warnings."""
    warnings = []
    square = box(-HALF, -HALF, HALF, HALF)
    inside = line_geom.intersection(square)
    lost = inside.difference(tile_outline()).area
    if lost > 0.01:
        warnings.append(f"line runs into a puzzle slot ({lost:.2f} units^2 cut off); "
                        "keep the line edge at least 3 units from the tile edge near the connectors")
    # where does the line touch the tile edge?
    edge = square.exterior.buffer(0.05)
    port_zone = unary_union([Point(PORTS[p]).buffer(LINE_W / 2 + 0.3).intersection(edge) for p in PORTS])
    stray = inside.intersection(edge).difference(port_zone).area
    if stray > 0.01:
        warnings.append("line touches the tile edge outside a port (must exit at an edge centre)")
    for p, (px, py) in PORTS.items():
        hit = inside.intersection(Point(px, py).buffer(LINE_W / 2 + 0.3)).intersection(edge)
        if hit.area > 0.01:
            # width of the line where it crosses the edge
            w = hit.bounds[2] - hit.bounds[0] if p in "NS" else hit.bounds[3] - hit.bounds[1]
            if abs(w - LINE_W) > 0.15:
                warnings.append(f"line at port {p} is {w:.2f} units wide instead of {LINE_W}; "
                                "it probably does not cross the edge at a right angle")
    return warnings


def _extrude(geom, z0: float, z1: float):
    import manifold3d as mf
    import trimesh
    contours = []
    for p in _polys(geom):
        contours.append(np.asarray(p.exterior.coords)[:-1])
        contours.extend(np.asarray(r.coords)[:-1] for r in p.interiors)
    cs = mf.CrossSection(contours, mf.FillRule.EvenOdd)
    m = mf.Manifold.extrude(cs, z1 - z0).translate((0, 0, z0))
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3],
                           np.asarray(mesh.tri_verts), process=True)


def build_tile(line_geom, scale_xy=SCALE_XY, thickness=THICK_UNITS * SCALE_Z,
               line_depth=LINE_DEPTH_MM, tab_grow_mm=0.0, raised=False):
    """Returns (outline_mm, line_mm, base_mesh, line_mesh).
    raised=False: line is an inlay, flush with the top surface (one colour
                  change per inlay layer).
    raised=True:  line sits on top of a plain plate, line_depth is its height
                  (only one colour change per tile)."""
    import trimesh
    outline = tile_outline(tab_grow_mm)
    square = box(-HALF, -HALF, HALF, HALF)
    line = set_precision(line_geom.intersection(square).intersection(outline), 1e-5)
    outline_mm = affinity.scale(outline, scale_xy, scale_xy, origin=(0, 0))
    line_mm = affinity.scale(line, scale_xy, scale_xy, origin=(0, 0))
    if raised:
        base = _extrude(outline_mm, 0.0, thickness)
        inlay = _extrude(line_mm, thickness, thickness + line_depth)
        return outline_mm, line_mm, base, inlay
    z_split = thickness - line_depth
    lower = _extrude(outline_mm, 0.0, z_split)
    upper = _extrude(outline_mm.difference(line_mm), z_split, thickness)
    base = trimesh.boolean.union([lower, upper], engine="manifold")
    inlay = _extrude(line_mm, z_split, thickness)
    return outline_mm, line_mm, base, inlay


def _mesh_xml(mesh, obj_id: int) -> str:
    v = "\n".join(f'     <vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in mesh.vertices)
    t = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.faces)
    return (f'  <object id="{obj_id}" p:UUID="{uuid.uuid4()}" type="model">\n   <mesh>\n'
            f'    <vertices>\n{v}\n    </vertices>\n    <triangles>\n{t}\n    </triangles>\n'
            f'   </mesh>\n  </object>\n')


def write_3mf(path: str, name: str, base, inlay, plate_center=(128.0, 128.0)):
    """Bambu Studio style 3MF: one object with two parts, extruder 1 / 2."""
    ns = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
          'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
          'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
          'requiredextensions="p"')
    sub = (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {ns}>\n'
           ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n'
           + _mesh_xml(base, 1) + _mesh_xml(inlay, 2) +
           ' </resources>\n <build/>\n</model>\n')
    ident = "1 0 0 0 1 0 0 0 1 0 0 0"
    cx, cy = plate_center
    main = (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {ns}>\n'
            ' <metadata name="Application">BambuStudio-02.04.00.70</metadata>\n'
            ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
            f' <metadata name="Title">{name}</metadata>\n'
            ' <resources>\n'
            f'  <object id="3" p:UUID="{uuid.uuid4()}" type="model">\n   <components>\n'
            f'    <component p:path="/3D/Objects/object_1.model" objectid="1" p:UUID="{uuid.uuid4()}" transform="{ident}"/>\n'
            f'    <component p:path="/3D/Objects/object_1.model" objectid="2" p:UUID="{uuid.uuid4()}" transform="{ident}"/>\n'
            '   </components>\n  </object>\n </resources>\n'
            f' <build p:UUID="{uuid.uuid4()}">\n'
            f'  <item objectid="3" p:UUID="{uuid.uuid4()}" transform="1 0 0 0 1 0 0 0 1 {cx} {cy} 0" printable="1"/>\n'
            ' </build>\n</model>\n')
    mat = "1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"
    settings = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n'
        '  <object id="3">\n'
        f'    <metadata key="name" value="{name}"/>\n'
        '    <metadata key="extruder" value="1"/>\n'
        '    <part id="1" subtype="normal_part">\n'
        '      <metadata key="name" value="base"/>\n'
        f'      <metadata key="matrix" value="{mat}"/>\n'
        '      <metadata key="extruder" value="1"/>\n'
        '    </part>\n'
        '    <part id="2" subtype="normal_part">\n'
        '      <metadata key="name" value="line"/>\n'
        f'      <metadata key="matrix" value="{mat}"/>\n'
        '      <metadata key="extruder" value="2"/>\n'
        '    </part>\n'
        '  </object>\n'
        '  <plate>\n'
        '    <metadata key="plater_id" value="1"/>\n'
        '    <metadata key="plater_name" value=""/>\n'
        '    <metadata key="locked" value="false"/>\n'
        '    <model_instance>\n'
        '      <metadata key="object_id" value="3"/>\n'
        '      <metadata key="instance_id" value="0"/>\n'
        '      <metadata key="identify_id" value="101"/>\n'
        '    </model_instance>\n'
        '  </plate>\n'
        '  <assemble>\n'
        f'   <assemble_item object_id="3" instance_id="0" transform="1 0 0 0 1 0 0 0 1 {cx} {cy} 0" offset="0 0 0"/>\n'
        '  </assemble>\n'
        '</config>\n')
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        ' <Default Extension="config" ContentType="text/xml"/>\n'
        '</Types>\n')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
            ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
            '</Relationships>\n')
    model_rels = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                  '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
                  ' <Relationship Target="/3D/Objects/object_1.model" Id="rel-1" '
                  'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
                  '</Relationships>\n')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", main)
        z.writestr("3D/_rels/3dmodel.model.rels", model_rels)
        z.writestr("3D/Objects/object_1.model", sub)
        z.writestr("Metadata/model_settings.config", settings)


def draw_preview(ax, outline_mm, line_mm, title=None):
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath

    def patch(geom, **kw):
        for p in _polys(geom):
            rings = [p.exterior] + list(p.interiors)
            verts, codes = [], []
            for r in rings:
                c = np.asarray(r.coords)
                verts.extend(c)
                codes.extend([MPath.MOVETO] + [MPath.LINETO] * (len(c) - 2) + [MPath.CLOSEPOLY])
            ax.add_patch(PathPatch(MPath(verts, codes), **kw))

    patch(outline_mm, facecolor="#f4f4f4", edgecolor="#888", lw=0.8)
    patch(line_mm, facecolor="#111", edgecolor="none")
    lim = (HALF + 3.2) * SCALE_XY
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    ax.axis("off")
    if title:
        ax.set_title(title, fontsize=9)


def export(name: str, outdir: str, args) -> dict:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fn, desc = PATTERNS[name]
    geom = fn()
    for w in check_pattern(geom):
        print(f"WARNING {name}: {w}", file=sys.stderr)
    outline_mm, line_mm, base, inlay = build_tile(
        geom, args.scale_xy, args.thickness, args.line_depth, args.tab_grow, args.raised)
    os.makedirs(outdir, exist_ok=True)
    base.export(os.path.join(outdir, f"{name}_base.stl"))
    inlay.export(os.path.join(outdir, f"{name}_line.stl"))
    write_3mf(os.path.join(outdir, f"{name}.3mf"), name, base, inlay)
    fig, ax = plt.subplots(figsize=(4, 4))
    draw_preview(ax, outline_mm, line_mm, f"{name}: {desc}")
    fig.savefig(os.path.join(outdir, f"{name}.png"), dpi=100, bbox_inches="tight")
    plt.close(fig)
    info = dict(name=name, base_ok=base.is_watertight, line_ok=inlay.is_watertight,
                size=base.extents.round(2).tolist(),
                base_cm3=round(base.volume / 1000, 1), line_cm3=round(inlay.volume / 1000, 1))
    return info


def overview(names, path, args):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cols = 4
    rows = math.ceil(len(names) / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 3, rows * 3.2))
    for ax in np.ravel(axes):
        ax.axis("off")
    for ax, name in zip(np.ravel(axes), names):
        fn, _ = PATTERNS[name]
        o, l, _, _ = build_tile(fn(), args.scale_xy, args.thickness, args.line_depth, args.tab_grow, args.raised)
        draw_preview(ax, o, l, name)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("patterns", nargs="*", help="pattern names (default: all)")
    ap.add_argument("--list", action="store_true", help="list patterns and exit")
    ap.add_argument("-o", "--outdir", default="tiles")
    ap.add_argument("--scale-xy", type=float, default=SCALE_XY, help="xy scale (default 4.8 = 480%%)")
    ap.add_argument("--thickness", type=float, default=THICK_UNITS * SCALE_Z,
                    help="tile thickness in mm (default 3.9 = 130%% of 3)")
    ap.add_argument("--line-depth", type=float, default=LINE_DEPTH_MM,
                    help="depth of the coloured line inlay in mm (default 0.6); "
                         "with --raised the height of the line on top of the plate")
    ap.add_argument("--raised", action="store_true",
                    help="put the line on top of the plate instead of inlaying it: "
                         "white is printed first, then one change to black")
    ap.add_argument("--tab-grow", type=float, default=0.0,
                    help="grow puzzle tabs by this many mm (+ tighter, - looser; default 0 = original)")
    ap.add_argument("--overview", default="overview.png", help="overview image file name ('' to skip)")
    args = ap.parse_args(argv)

    if args.list:
        for n, (_, d) in PATTERNS.items():
            print(f"  {n:14s} {d}")
        return 0
    names = args.patterns or list(PATTERNS)
    unknown = [n for n in names if n not in PATTERNS]
    if unknown:
        print("unknown pattern(s):", ", ".join(unknown), file=sys.stderr)
        return 1
    for n in names:
        info = export(n, args.outdir, args)
        print(f"{n:14s} size {info['size']} mm  base {info['base_cm3']} cm3  "
              f"line {info['line_cm3']} cm3  watertight {info['base_ok'] and info['line_ok']}")
    if args.overview:
        overview(names, os.path.join(args.outdir, args.overview), args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
