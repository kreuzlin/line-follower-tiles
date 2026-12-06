#!/usr/bin/env python3
"""
check_tiles.py - verify exported tiles against the specification and the reference.

    python3 scripts/check_tiles.py [--out out] [--inlay-layers 1] [--raised-layers 1] [pattern ...]

For every tile in OUT/<name>/ (written by scripts/export.sh):

  * both STLs are watertight; the plate is 218.88 x 218.88 mm, z 0 .. 3.8 mm
    (19 layers of 0.2 mm); the line is at 3.6 .. 4.0 mm (default: 1 layer
    inlaid in the plate, 1 layer raised, ADR 0011); every height is a whole
    number of layers
  * pocket: the inlaid plate layers (3.6 .. 3.8 mm) are exactly outline minus
    line, the plate layer below the pocket is the full outline (no deeper pocket),
    and the line has the same footprint in the pocket and above the plate
  * outline (slice of the base) vs. the specification, rebuilt here
    independently with shapely: max deviation <= 0.05 mm
  * outline and line footprint (x/y only) vs. reference/tiles-raised, or
    reference/tiles-inlay for a flush line (no raised layers): max deviation
    <= 0.05 mm.
    The reference keeps the original 3.9 mm plate, so heights are checked
    against the specification only
  * design rules (docs/new-pattern.md): the line leaves the tile only at the
    ports N/E/S/W, 6 units wide and at a right angle; line edge >= 3 units from
    the grid edge elsewhere (stays clear of the slots); centreline radius
    >= 4.5 units (from the centreline that OpenSCAD dumps)
  * base and line do not overlap
  * marker fields (<name>_marker.stl, e.g. crossing_marker): watertight, same
    heights as the line, inside the body and >= 3 units from the grid edge, no
    overlap with base or line; the pocket is outline minus line minus marker
Once per run: two tiles in the 192 mm grid, all four rotations, east and
north neighbour: no overlap, play 0.48 mm.

Exit code 0 when all checks pass. A JSON report goes to OUT/check_report.json.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
import trimesh
from shapely import affinity
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parent.parent

# --- Specification (docs/geometry.md), tile units -------------------------
PITCH, HALF, CORNER_R, LINE_W = 40.0, 19.95, 0.5, 6.0
MIN_RADIUS = 4.5
EDGE_CLEARANCE = 3.0
PORT_WINDOW = 6.0    # half width of the port window; connectors start at 6.15 / 6.0 from the centre
PORTS = {"N": (0.0, 20.0), "E": (20.0, 0.0), "S": (0.0, -20.0), "W": (-20.0, 0.0)}
SCALE_XY = 4.8
LAYER_H = 0.2       # default layer height (mm)
PLATE_LAYERS = 19   # plate 19 x 0.2 = 3.8 mm (ADR 0009)
INLAY_LAYERS = 1    # line layers in the plate: 3.6 .. 3.8 mm (ADR 0011)
RAISED_LAYERS = 1   # line layers above the plate: 3.8 .. 4.0 mm
TOL_MM = 0.05
SIZE_MM = 218.88
PLAY_MM = 0.48
QS = 90   # quad segments -> 360 segments per circle
# Border piece (scad/edge_tile.scad, ADR 0016)
EDGE_RAMP_MM = 28.8   # length of the slope, from the outer edge
EDGE_LAYERS = 2       # thickness of the outer edge in layers
BED_MM = 250.0        # smallest supported bed (Kobra S1): two pieces must fit


def stadium(p0, p1, r):
    return LineString([p0, p1]).buffer(r, quad_segs=QS)


def spec_outline(tab_grow_mm: float = 0.0):
    """Tile outline in mm from the written specification."""
    tab = unary_union([box(-12.4, 19.45, -7.6, 21.21), stadium((-13.05, 22), (-6.95, 22), 0.8)])
    if tab_grow_mm:
        tab = tab.buffer(tab_grow_mm / SCALE_XY, join_style="mitre")
    slot = unary_union([box(7.5, 18.99, 12.5, 20.45), stadium((7, 18), (13, 18), 1.0)])
    body = box(-HALF + CORNER_R, -HALF + CORNER_R, HALF - CORNER_R, HALF - CORNER_R
               ).buffer(CORNER_R, quad_segs=QS)
    rot = lambda g: [affinity.rotate(g, 90 * k, origin=(0, 0)) for k in range(4)]
    out = unary_union([body] + rot(tab)).difference(unary_union(rot(slot)))
    return affinity.scale(out, SCALE_XY, SCALE_XY, origin=(0, 0))


# --- Helpers ---------------------------------------------------------------
def footprint(mesh: trimesh.Trimesh, z: float):
    """Cross-section of a mesh at height z as a shapely geometry (mm)."""
    sec = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if sec is None:
        return shapely.Polygon()
    path2d, _ = sec.to_2D(to_2D=np.eye(4))
    return shapely.make_valid(unary_union(path2d.polygons_full))


def max_deviation(a, b, step: float = 0.1) -> float:
    """Symmetric max distance between the boundaries of a and b (mm),
    sampled every `step` mm along both boundaries."""
    if a.is_empty and b.is_empty:
        return 0.0
    if a.is_empty or b.is_empty:
        return math.inf
    ba, bb = a.boundary, b.boundary
    pa = shapely.points(shapely.get_coordinates(shapely.segmentize(ba, step)))
    pb = shapely.points(shapely.get_coordinates(shapely.segmentize(bb, step)))
    return float(max(shapely.distance(pa, bb).max(), shapely.distance(pb, ba).max()))


def load(path: Path) -> trimesh.Trimesh:
    m = trimesh.load(path, force="mesh")
    m.merge_vertices()
    return m


def read_centreline(path: Path):
    prims = []
    for line in path.read_text().splitlines():
        prefix = 'ECHO: "PRIMITIVE '
        if line.startswith(prefix):
            prims.append(json.loads(line[len(prefix):-1]))
    return prims


def min_centreline_radius(prims, window: float = 0.5) -> float:
    """Smallest radius along all paths: circumradius of the points about
    `window` units before and after each vertex. Windows that contain a
    sharp vertex (intended pointed corner) are skipped."""
    rmin = math.inf
    for p in prims:
        if p[0] == "ring":
            rmin = min(rmin, p[2])
        if p[0] != "path":
            continue
        pts = np.array([[q[0], q[1]] for q in p[1]], float)
        sharp = np.array([bool(q[2]) for q in p[1]])
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        for i in range(1, len(pts) - 1):
            j = np.searchsorted(s, s[i] - window, side="right") - 1
            k = np.searchsorted(s, s[i] + window, side="left")
            if j < 0 or k >= len(pts) or sharp[j:k + 1].any():
                continue
            a, b, c = pts[j], pts[i], pts[k]
            ab, bc, ca = np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c)
            area2 = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
            if area2 > 1e-12:
                rmin = min(rmin, ab * bc * ca / (2 * area2))
    return rmin


def design_rules(line_mm):
    """Port and clearance rules on the exported line footprint. Returns (errors, info)."""
    errs, info = [], {}
    line = affinity.scale(line_mm, 1 / SCALE_XY, 1 / SCALE_XY, origin=(0, 0))
    # cross-sections parallel to each edge at depth d inside the body
    for name, (px, py) in PORTS.items():
        widths = []
        for d in (0.05, 1.0):
            e = HALF - d
            if name in "NS":
                y = math.copysign(e, py)
                cut = LineString([(-HALF, y), (HALF, y)])
            else:
                x = math.copysign(e, px)
                cut = LineString([(x, -HALF), (x, HALF)])
            hit = line.intersection(cut)
            widths.append((hit.length, hit))
        (w0, h0), (w1, h1) = widths
        if w0 < 1e-6 and w1 < 1e-6:
            continue
        info[name] = round(w0, 3)
        for w, h in widths:
            lo, hi = (h.bounds[0], h.bounds[2]) if name in "NS" else (h.bounds[1], h.bounds[3])
            if abs(w - LINE_W) > 0.02 or abs(lo + LINE_W / 2) > 0.02 or abs(hi - LINE_W / 2) > 0.02:
                errs.append(f"port {name}: line crosses the edge {w:.3f} units wide from {lo:.3f} "
                            f"to {hi:.3f} (expected 6 wide, centred, at a right angle)")
                break
    # line edge at least 3 units from the grid edge beside the connectors, i.e.
    # everywhere except the port windows (edge centre +/- PORT_WINDOW)
    band = box(-20, -20, 20, 20).difference(box(-20 + EDGE_CLEARANCE, -20 + EDGE_CLEARANCE,
                                                20 - EDGE_CLEARANCE, 20 - EDGE_CLEARANCE))
    w, e = PORT_WINDOW, 20 - EDGE_CLEARANCE - 0.01
    corridors = unary_union([box(-w, e, w, 21), box(-w, -21, w, -e),
                             box(e, -w, 21, w), box(-21, -w, -e, w)])
    stray = line.intersection(band.difference(corridors)).area
    if stray > 1e-3:
        errs.append(f"line comes closer than {EDGE_CLEARANCE} units to the tile edge beside "
                    f"the connectors ({stray:.3f} units^2)")
    return errs, info


def fit_test(outline_mm):
    """Two tiles in the grid, all four rotations of the neighbour."""
    res = {"overlap_mm2": 0.0, "play_mm": math.inf}
    pitch = PITCH * SCALE_XY
    for k in range(4):
        nb = affinity.rotate(outline_mm, 90 * k, origin=(0, 0))
        for dx, dy in ((pitch, 0), (0, pitch)):
            other = affinity.translate(nb, dx, dy)
            res["overlap_mm2"] = max(res["overlap_mm2"], outline_mm.intersection(other).area)
            res["play_mm"] = min(res["play_mm"], outline_mm.distance(other))
    return res


# --- Border piece ----------------------------------------------------------
def check_edge(d: Path, layer_h, plate_layers, spec):
    """Border piece: the half of a tile below y = 0, sloping down to the outer edge
    at y = 0. Checked against the tile specification, for fit and for the slope."""
    errs = []
    m = load(d / "edge.stl")
    plate, edge_t = plate_layers * layer_h, EDGE_LAYERS * layer_h
    z0, z1 = float(m.bounds[0][2]), float(m.bounds[1][2])
    if not m.is_watertight:
        errs.append("edge.stl is not watertight")
    if abs(z0) > 1e-3 or abs(z1 - plate) > 1e-3:
        errs.append(f"z {z0:.3f}..{z1:.3f}, expected 0..{plate:.2f}")
    fp = footprint(m, edge_t / 2)           # below the outer edge thickness: the whole outline
    half = spec.intersection(box(-1e3, -1e3, 1e3, 0))
    outside = fp.difference(half).area      # nothing may reach beyond half a tile
    missing = half.difference(fp).area      # only the two rounded outer corners
    corners = 2 * (1 - math.pi / 4) * (CORNER_R * SCALE_XY) ** 2
    if outside > 1e-2:
        errs.append(f"outline reaches {outside:.3f} mm^2 beyond half a tile")
    if abs(missing - corners) > 0.05:
        errs.append(f"outline misses {missing:.3f} mm^2 of half a tile, expected {corners:.3f} (outer corners)")
    pitch = PITCH * SCALE_XY
    others = [affinity.translate(spec, 0, -pitch), affinity.translate(fp, pitch, 0), affinity.translate(fp, -pitch, 0)]
    overlap = max(fp.intersection(o).area for o in others)
    play = min(fp.distance(o) for o in others)
    if overlap > 1e-3 or abs(play - PLAY_MM) > 0.01:
        errs.append(f"fit to tile / next border piece: overlap {overlap:.4f} mm^2, play {play:.3f} mm")
    # slope: full thickness up to EDGE_RAMP_MM before the outer edge, then straight down to edge_t
    y_top = footprint(m, plate - 1e-3).bounds[3]
    z_mid = (plate + edge_t) / 2
    y_mid = footprint(m, z_mid).bounds[3]
    if abs(y_top + EDGE_RAMP_MM) > 0.05 or abs(y_mid + EDGE_RAMP_MM / 2) > 0.05 or abs(fp.bounds[3]) > 0.05:
        errs.append(f"slope: full thickness ends at y = {y_top:.2f}, half height at {y_mid:.2f}, outer edge at "
                    f"{fp.bounds[3]:.2f}; expected {-EDGE_RAMP_MM:.2f}, {-EDGE_RAMP_MM / 2:.2f}, 0.00")
    size = plate_layout(d / "edge_x2.stl", 2, errs)
    return dict(name="edge", status="FAIL" if errs else "PASS", errors=errs,
                size_mm=[round(float(v), 2) for v in (m.bounds[1] - m.bounds[0])],
                pair_mm=[round(float(v), 2) for v in size], play_mm=round(float(play), 4),
                ramp_mm=round(float(-y_top), 3), edge_mm=round(edge_t, 3)), fp


def check_blank(d: Path, layer_h, plate_layers, spec):
    """Blank tile: the tile outline, a flat plate without a pocket."""
    errs = []
    m = load(d / "blank.stl")
    plate = plate_layers * layer_h
    z = m.vertices[:, 2]
    if not m.is_watertight:
        errs.append("blank.stl is not watertight")
    if np.any((np.abs(z) > 1e-3) & (np.abs(z - plate) > 1e-3)):
        errs.append(f"not a flat plate: vertices between 0 and {plate:.2f} mm")
    dev = max_deviation(footprint(m, plate / 2), spec)
    if dev > TOL_MM:
        errs.append(f"outline deviates {dev:.4f} mm from the specification")
    return dict(name="blank", status="FAIL" if errs else "PASS", errors=errs,
                size_mm=[round(float(v), 2) for v in (m.bounds[1] - m.bounds[0])], dev_spec_mm=round(float(dev), 4))


def plate_layout(path: Path, n: int, errs):
    """A plate layout STL holds n separate pieces and fits the smallest supported bed."""
    mesh = load(path)
    bodies = mesh.split(only_watertight=False)
    size = mesh.bounds[1] - mesh.bounds[0]
    if len(bodies) != n or max(size[:2]) > BED_MM:
        errs.append(f"{path.name}: {len(bodies)} bodies, {size[0]:.1f} x {size[1]:.1f} mm, expected {n} on a {BED_MM:g} mm bed")
    return size


def check_corner(d: Path, layer_h, plate_layers, spec, edge_fp):
    """Corner piece: the quarter of a tile with x <= 0 and y <= 0, sloping down to both
    outer edges. In its own coordinates the border pieces it joins are the border piece
    one grid step to the west, and the border piece turned by -90 degrees one step to the
    south; the corner tile of the course lies diagonally at (-pitch, -pitch)."""
    errs = []
    m = load(d / "edge_corner.stl")
    plate, edge_t = plate_layers * layer_h, EDGE_LAYERS * layer_h
    z0, z1 = float(m.bounds[0][2]), float(m.bounds[1][2])
    if not m.is_watertight:
        errs.append("edge_corner.stl is not watertight")
    if abs(z0) > 1e-3 or abs(z1 - plate) > 1e-3:
        errs.append(f"z {z0:.3f}..{z1:.3f}, expected 0..{plate:.2f}")
    fp = footprint(m, edge_t / 2)
    quarter = spec.intersection(box(-1e3, -1e3, 0, 0))
    outside = fp.difference(quarter).area
    # only three rounded corners: the outer corner and the two at the ends of the outer
    # edges, rounded like the outer corners of the border pieces they continue
    missing = quarter.difference(fp).area
    corner = 3 * (1 - math.pi / 4) * (CORNER_R * SCALE_XY) ** 2
    if outside > 1e-2:
        errs.append(f"outline reaches {outside:.3f} mm^2 beyond a quarter tile")
    if abs(missing - corner) > 0.05:
        errs.append(f"outline misses {missing:.3f} mm^2 of a quarter tile, expected {corner:.3f} (three rounded corners)")
    pitch = PITCH * SCALE_XY
    others = [affinity.translate(edge_fp, -pitch, 0),
              affinity.translate(affinity.rotate(edge_fp, -90, origin=(0, 0)), 0, -pitch),
              affinity.translate(spec, -pitch, -pitch)]
    overlap = max(fp.intersection(o).area for o in others)
    play = min(fp.distance(o) for o in others[:2])
    if overlap > 1e-3 or abs(play - PLAY_MM) > 0.01:
        errs.append(f"fit to the two border pieces: overlap {overlap:.4f} mm^2, play {play:.3f} mm")
    # the connectors must really interlock: pulled 3 mm away from a border piece (east from
    # the one in the west, north from the one in the south), the corner must collide with it
    locked = [affinity.translate(fp, 3, 0).intersection(others[0]).area,
              affinity.translate(fp, 0, 3).intersection(others[1]).area]
    if min(locked) < 5:
        errs.append(f"corner does not interlock with both border pieces (collision areas {locked} mm^2)")
    top = footprint(m, plate - 1e-3).bounds
    mid = footprint(m, (plate + edge_t) / 2).bounds
    want = (-EDGE_RAMP_MM, -EDGE_RAMP_MM / 2)
    got = (top[2], top[3], mid[2], mid[3])
    if (max(abs(top[2] - want[0]), abs(top[3] - want[0]), abs(mid[2] - want[1]), abs(mid[3] - want[1])) > 0.05
            or abs(fp.bounds[2]) > 0.05 or abs(fp.bounds[3]) > 0.05):
        errs.append(f"slopes: full thickness ends at x, y = {got[0]:.2f}, {got[1]:.2f}, half height at "
                    f"{got[2]:.2f}, {got[3]:.2f}; expected {want[0]:.2f} and {want[1]:.2f}")
    size = plate_layout(d / "edge_corner_x4.stl", 4, errs)
    return dict(name="edge_corner", status="FAIL" if errs else "PASS", errors=errs,
                size_mm=[round(float(v), 2) for v in (m.bounds[1] - m.bounds[0])],
                pair_mm=[round(float(v), 2) for v in size], play_mm=round(float(play), 4),
                ramp_mm=round(float(-top[3]), 3), edge_mm=round(edge_t, 3))


# --- Per tile --------------------------------------------------------------
def check_tile(name, d: Path, ref: Path, layer_h, plate_layers, inlay_layers, raised_layers, spec):
    errs, warns, r = [], [], {"name": name}
    base = load(d / f"{name}_base.stl")
    line = load(d / f"{name}_line.stl")
    marker = load(d / f"{name}_marker.stl") if (d / f"{name}_marker.stl").exists() else None
    r["has_marker"] = marker is not None
    r["watertight"] = bool(base.is_watertight and line.is_watertight and (marker is None or marker.is_watertight))
    if not r["watertight"]:
        errs.append("STL not watertight (overlap check skipped)")
    plate, inlay_h, raised_h = plate_layers * layer_h, inlay_layers * layer_h, raised_layers * layer_h
    (x0, y0, z0), (x1, y1, z1) = base.bounds
    r["size_mm"] = [round(x1 - x0, 3), round(y1 - y0, 3)]
    if abs(x1 - x0 - SIZE_MM) > 0.01 or abs(y1 - y0 - SIZE_MM) > 0.01:
        errs.append(f"plate size {r['size_mm']} != {SIZE_MM}")
    r["base_z"] = [round(float(z0), 3), round(float(z1), 3)]
    if abs(z0) > 1e-4 or abs(z1 - plate) > 1e-4:
        errs.append(f"plate z {z0:.3f}..{z1:.3f} != 0..{plate:.3f}")
    lz = (plate - inlay_h, plate + raised_h)
    r["line_z"] = [round(float(line.bounds[0][2]), 3), round(float(line.bounds[1][2]), 3)]
    if abs(r["line_z"][0] - lz[0]) > 1e-3 or abs(r["line_z"][1] - lz[1]) > 1e-3:
        errs.append(f"line z {r['line_z']} != {[round(v, 3) for v in lz]}")
    # every height must be a whole number of layers
    parts_v = [base.vertices[:, 2], line.vertices[:, 2]] + ([marker.vertices[:, 2]] if marker is not None else [])
    zs = np.unique(np.round(np.concatenate(parts_v), 4))
    off = [float(z) for z in zs if abs(z / layer_h - round(z / layer_h)) > 1e-3]
    r["layers"] = dict(plate=round(z1 / layer_h, 3), inlay=inlay_layers, raised=raised_layers,
                       line=round((line.bounds[1][2] - line.bounds[0][2]) / layer_h, 3))
    if off:
        errs.append(f"heights not on the {layer_h} mm layer grid: {off[:5]}")

    outline = footprint(base, 1.0)
    # sample in the middle of a layer, never on a layer boundary (3.8 is a face)
    line_fp = footprint(line, lz[0] + layer_h / 2)
    marker_fp = footprint(marker, lz[0] + layer_h / 2) if marker is not None else shapely.Polygon()
    if marker is not None:
        r["marker_z"] = [round(float(marker.bounds[0][2]), 3), round(float(marker.bounds[1][2]), 3)]
        if r["marker_z"] != r["line_z"]:
            errs.append(f"marker z {r['marker_z']} != line z {r['line_z']}")
        mk = affinity.scale(marker_fp, 1 / SCALE_XY, 1 / SCALE_XY, origin=(0, 0))
        inner = box(-20 + EDGE_CLEARANCE, -20 + EDGE_CLEARANCE, 20 - EDGE_CLEARANCE, 20 - EDGE_CLEARANCE)
        if mk.difference(inner).area > 1e-3:
            errs.append(f"marker closer than {EDGE_CLEARANCE} units to the tile edge")
        r["marker_area_mm2"] = round(marker_fp.area, 1)
    r["dev_spec_mm"] = round(max_deviation(outline, spec), 4)
    if r["dev_spec_mm"] > TOL_MM:
        errs.append(f"outline deviates {r['dev_spec_mm']} mm from the specification")

    if (ref / f"{name}_base.stl").exists() and (ref / f"{name}_line.stl").exists():
        # x/y footprint only: the reference keeps the original 3.9 mm plate
        rbase, rline = load(ref / f"{name}_base.stl"), load(ref / f"{name}_line.stl")
        rz = (float(rline.bounds[0][2]), float(rline.bounds[1][2]))
        r["dev_ref_outline_mm"] = round(max_deviation(outline, footprint(rbase, 1.0)), 4)
        r["dev_ref_line_mm"] = round(max_deviation(line_fp, footprint(rline, sum(rz) / 2)), 4)
        for key, what in (("dev_ref_outline_mm", "outline"), ("dev_ref_line_mm", "line")):
            if r[key] > TOL_MM:
                errs.append(f"{what} deviates {r[key]} mm from the reference")
        r["ref_line_z"] = [round(rz[0], 3), round(rz[1], 3)]
    else:
        r["dev_ref_outline_mm"] = r["dev_ref_line_mm"] = float("nan")
        warns.append("no reference tile, reference comparison skipped")

    if inlay_layers:   # pocket in the top inlay_layers plate layers = outline minus line
        r["pocket_z"] = [round(plate - inlay_h, 3), round(plate, 3)]
        pocket_dev = max(max_deviation(footprint(base, plate - inlay_h + (k + 0.5) * layer_h),
                                       outline.difference(line_fp).difference(marker_fp))
                         for k in range(inlay_layers))
        r["dev_pocket_mm"] = round(pocket_dev, 4)
        if pocket_dev > TOL_MM:
            errs.append(f"pocket deviates {pocket_dev:.4f} mm from outline minus line (and marker)")
        below = footprint(base, plate - inlay_h - layer_h / 2)
        r["dev_below_pocket_mm"] = round(max_deviation(below, outline), 4)
        if r["dev_below_pocket_mm"] > TOL_MM:
            errs.append(f"plate layer below the pocket is not solid ({r['dev_below_pocket_mm']} mm)")
    else:
        r["pocket_z"] = None
    if inlay_layers and raised_layers:   # same line shape in the pocket and above the plate
        r["dev_line_layers_mm"] = round(max_deviation(line_fp, footprint(line, plate + layer_h / 2)), 4)
        if r["dev_line_layers_mm"] > TOL_MM:
            errs.append(f"line above the plate deviates {r['dev_line_layers_mm']} mm from the line in the pocket")

    if not line_fp.difference(outline).area < 1e-3:
        errs.append("line footprint leaves the plate outline")
    pairs = [("base", base, "line", line)] if r["watertight"] else []
    if marker is not None:
        pairs += [("base", base, "marker", marker), ("line", line, "marker", marker)]
    r["overlap_mm3"] = 0.0
    for an, a, bn, b in pairs:
        with np.errstate(all="ignore"):
            vol = float(trimesh.boolean.intersection([a, b], engine="manifold").volume)
        r["overlap_mm3"] = max(r["overlap_mm3"], round(vol, 4))
        if vol > 1e-3:
            errs.append(f"{an} and {bn} overlap ({vol:.3f} mm^3)")

    e, r["ports"] = design_rules(line_fp)
    errs += e
    cl = d / f"{name}_centreline.echo"
    if cl.exists():
        r["min_radius"] = round(min_centreline_radius(read_centreline(cl)), 3)
        if r["min_radius"] < MIN_RADIUS - 0.01:
            errs.append(f"centreline radius {r['min_radius']} < {MIN_RADIUS} units")
    else:
        warns.append("no centreline dump, radius not checked")
    r["errors"], r["warnings"] = errs, warns
    r["status"] = "FAIL" if errs else ("WARN" if warns else "PASS")
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("patterns", nargs="*")
    ap.add_argument("--out", default=str(ROOT / "out"), help="export folder (default out/)")
    ap.add_argument("--layer-height", type=float, default=LAYER_H, help=f"layer height in mm (default {LAYER_H})")
    ap.add_argument("--plate-layers", type=int, default=PLATE_LAYERS, help=f"plate thickness in layers (default {PLATE_LAYERS})")
    ap.add_argument("--inlay-layers", type=int, default=INLAY_LAYERS,
                    help=f"line layers inside the plate (default {INLAY_LAYERS})")
    ap.add_argument("--raised-layers", type=int, default=RAISED_LAYERS,
                    help=f"line layers above the plate (default {RAISED_LAYERS})")
    ap.add_argument("--ref", help="reference folder for x/y (default reference/tiles-raised, "
                                  "reference/tiles-inlay when --raised-layers 0)")
    ap.add_argument("--tab-grow", type=float, default=0.0, help="tab_grow used for the export (mm)")
    args = ap.parse_args(argv)

    out = Path(args.out)
    ref = Path(args.ref) if args.ref else ROOT / "reference" / (
        "tiles-inlay" if args.raised_layers == 0 else "tiles-raised")
    names = args.patterns or sorted(p.name for p in out.iterdir() if (p / f"{p.name}_base.stl").exists())
    if not names:
        print(f"no tiles in {out}", file=sys.stderr)
        return 1
    spec = spec_outline(args.tab_grow)
    fit = fit_test(spec)
    results = []
    lh, pl = args.layer_height, args.plate_layers
    print(f"layers {lh} mm: plate {pl} = 0 .. {pl * lh:.2f} mm, line {args.inlay_layers} inlaid + "
          f"{args.raised_layers} raised = {(pl - args.inlay_layers) * lh:.2f} .. "
          f"{(pl + args.raised_layers) * lh:.2f} mm")
    print(f"reference {ref.relative_to(ROOT) if ref.is_relative_to(ROOT) else ref}, "
          f"tolerance {TOL_MM} mm")
    print(f"{'tile':13s} {'status':6s} {'spec':>7s} {'ref out':>8s} {'ref line':>8s} {'min r':>6s}  {'pocket':>6s}  base z / line z")
    for n in names:
        r = check_tile(n, out / n, ref, lh, pl, args.inlay_layers, args.raised_layers, spec)
        if args.tab_grow:   # outline is meant to differ from the reference then
            r["errors"] = [e for e in r["errors"] if "outline deviates" not in e or "specification" in e]
            r["status"] = "FAIL" if r["errors"] else r["status"]
        results.append(r)
        print(f"{n:13s} {r['status']:6s} {r['dev_spec_mm']:7.4f} {r['dev_ref_outline_mm']:8.4f} "
              f"{r['dev_ref_line_mm']:8.4f} {r.get('min_radius', float('nan')):6.2f}  "
              f"{r.get('dev_pocket_mm', float('nan')):6.4f}  {r['base_z']} / {r['line_z']}")
        for e in r["errors"]:
            print(f"    ERROR {e}")
        for w in r["warnings"]:
            print(f"    WARNING {w}")

    # fit test on the real exported outline of the first tile as well
    real = footprint(load(out / names[0] / f"{names[0]}_base.stl"), 1.0)
    fit_real = fit_test(real)
    fit_ok = all(f["overlap_mm2"] < 1e-3 and abs(f["play_mm"] - PLAY_MM) < 0.01 for f in (fit, fit_real))
    print(f"fit (spec):     overlap {fit['overlap_mm2']:.5f} mm^2, play {fit['play_mm']:.4f} mm")
    print(f"fit (exported): overlap {fit_real['overlap_mm2']:.5f} mm^2, play {fit_real['play_mm']:.4f} mm"
          f"  -> {'PASS' if fit_ok else 'FAIL'}")
    if args.tab_grow:
        fit_ok = all(f["overlap_mm2"] < 1e-3 for f in (fit, fit_real))

    edge = None
    if (out / "edge" / "edge.stl").exists():
        edge, edge_fp = check_edge(out / "edge", lh, pl, spec)
        pieces = [(edge, "edge (border piece)", "two")]
        if (out / "edge_corner" / "edge_corner.stl").exists():
            pieces.append((check_corner(out / "edge_corner", lh, pl, spec, edge_fp), "edge_corner (corner piece)", "four"))
        for r, label, count in pieces:
            print(f"{label} {r['status']}: {r['size_mm'][0]} x {r['size_mm'][1]} x {r['size_mm'][2]} mm, "
                  f"slope {r['ramp_mm']} mm down to {r['edge_mm']} mm, play {r['play_mm']} mm, "
                  f"{count} per plate {r['pair_mm'][0]} x {r['pair_mm'][1]} mm")
            for e in r["errors"]:
                print(f"    ERROR {e}")
            results.append(r)
        if (out / "blank" / "blank.stl").exists():
            r = check_blank(out / "blank", lh, pl, spec)
            print(f"blank (tile without a line) {r['status']}: {r['size_mm'][0]} x {r['size_mm'][1]} x {r['size_mm'][2]} mm, "
                  f"outline {r['dev_spec_mm']} mm from the specification")
            for e in r["errors"]:
                print(f"    ERROR {e}")
            results.append(r)

    failed = [r["name"] for r in results if r["status"] == "FAIL"]
    report = dict(layer_height=lh, plate_layers=pl, inlay_layers=args.inlay_layers,
                  raised_layers=args.raised_layers, reference=str(ref), tolerance_mm=TOL_MM, tiles=results,
                  fit=dict(spec=fit, exported=fit_real, ok=fit_ok))
    (out / "check_report.json").write_text(json.dumps(report, indent=1))
    print(f"{len(results) - len(failed)}/{len(results)} tiles pass" + (" (incl. border piece, corner piece, blank tile)" if edge else "")
          + ("" if fit_ok else ", FIT FAILED"))
    return 0 if not failed and fit_ok else 1


if __name__ == "__main__":
    sys.exit(main())
