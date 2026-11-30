#!/usr/bin/env python3
"""
check_tiles.py - verify exported tiles against the specification and the reference.

    python3 scripts/check_tiles.py [--out out] [--mode raised|inlay] [pattern ...]

For every tile in OUT/<name>/ (written by scripts/export.sh):

  * both STLs are watertight; the plate is 218.88 x 218.88 mm, z 0 .. 3.8 mm
    (19 layers of 0.2 mm); the line is at 3.8 .. 4.2 mm (raised, 2 layers) or
    3.4 .. 3.8 mm (inlay); every height is a whole number of layers
  * outline (slice of the base) vs. the specification, rebuilt here
    independently with shapely: max deviation <= 0.05 mm
  * outline and line footprint (x/y only) vs. reference/tiles-raised (raised
    mode) or reference/tiles-inlay (inlay mode): max deviation <= 0.05 mm.
    The reference keeps the original 3.9 mm plate, so heights are checked
    against the specification only
  * design rules (docs/new-pattern.md): the line leaves the tile only at the
    ports N/E/S/W, 6 units wide and at a right angle; line edge >= 3 units from
    the grid edge elsewhere (stays clear of the slots); centreline radius
    >= 4.5 units (from the centreline that OpenSCAD dumps)
  * base and line do not overlap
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
LINE_LAYERS = 2     # line 2 x 0.2 = 0.4 mm
TOL_MM = 0.05
SIZE_MM = 218.88
PLAY_MM = 0.48
QS = 90   # quad segments -> 360 segments per circle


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


# --- Per tile --------------------------------------------------------------
def check_tile(name, d: Path, ref: Path, mode, layer_h, plate_layers, line_layers, spec):
    errs, warns, r = [], [], {"name": name}
    base = load(d / f"{name}_base.stl")
    line = load(d / f"{name}_line.stl")
    r["watertight"] = bool(base.is_watertight and line.is_watertight)
    if not r["watertight"]:
        errs.append("STL not watertight")
    plate, line_h = plate_layers * layer_h, line_layers * layer_h
    (x0, y0, z0), (x1, y1, z1) = base.bounds
    r["size_mm"] = [round(x1 - x0, 3), round(y1 - y0, 3)]
    if abs(x1 - x0 - SIZE_MM) > 0.01 or abs(y1 - y0 - SIZE_MM) > 0.01:
        errs.append(f"plate size {r['size_mm']} != {SIZE_MM}")
    if abs(z0) > 1e-4 or abs(z1 - plate) > 1e-4:
        errs.append(f"plate z {z0:.3f}..{z1:.3f} != 0..{plate:.3f}")
    lz = (plate, plate + line_h) if mode == "raised" else (plate - line_h, plate)
    r["line_z"] = [round(float(line.bounds[0][2]), 3), round(float(line.bounds[1][2]), 3)]
    if abs(r["line_z"][0] - lz[0]) > 1e-3 or abs(r["line_z"][1] - lz[1]) > 1e-3:
        errs.append(f"line z {r['line_z']} != {[round(v, 3) for v in lz]}")
    # every height must be a whole number of layers: one colour per layer
    zs = np.unique(np.round(np.concatenate([base.vertices[:, 2], line.vertices[:, 2]]), 4))
    off = [float(z) for z in zs if abs(z / layer_h - round(z / layer_h)) > 1e-3]
    r["layers"] = dict(plate=round(z1 / layer_h, 3), line=round((line.bounds[1][2] - line.bounds[0][2]) / layer_h, 3))
    if off:
        errs.append(f"heights not on the {layer_h} mm layer grid: {off[:5]}")

    outline = footprint(base, 1.0)
    line_fp = footprint(line, (lz[0] + lz[1]) / 2)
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

    if mode == "inlay":   # pocket in the top layers = outline minus line
        top = footprint(base, plate - line_h / 2)
        r["dev_pocket_mm"] = round(max_deviation(top, outline.difference(line_fp)), 4)
        if r["dev_pocket_mm"] > TOL_MM:
            errs.append(f"pocket deviates {r['dev_pocket_mm']} mm from outline minus line")

    if not line_fp.difference(outline).area < 1e-3:
        errs.append("line footprint leaves the plate outline")
    with np.errstate(all="ignore"):
        vol = trimesh.boolean.intersection([base, line], engine="manifold").volume
    r["overlap_mm3"] = round(float(vol), 4)
    if vol > 1e-3:
        errs.append(f"base and line overlap ({vol:.3f} mm^3)")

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
    ap.add_argument("--mode", choices=["raised", "inlay"], default="raised")
    ap.add_argument("--layer-height", type=float, default=LAYER_H, help=f"layer height in mm (default {LAYER_H})")
    ap.add_argument("--plate-layers", type=int, default=PLATE_LAYERS, help=f"plate thickness in layers (default {PLATE_LAYERS})")
    ap.add_argument("--line-layers", type=int, default=LINE_LAYERS, help=f"line height/depth in layers (default {LINE_LAYERS})")
    ap.add_argument("--ref", help="reference folder (default reference/tiles-<mode>)")
    ap.add_argument("--tab-grow", type=float, default=0.0, help="tab_grow used for the export (mm)")
    args = ap.parse_args(argv)

    out = Path(args.out)
    ref = Path(args.ref) if args.ref else ROOT / "reference" / f"tiles-{args.mode}"
    names = args.patterns or sorted(p.name for p in out.iterdir() if (p / f"{p.name}_base.stl").exists())
    if not names:
        print(f"no tiles in {out}", file=sys.stderr)
        return 1
    spec = spec_outline(args.tab_grow)
    fit = fit_test(spec)
    results = []
    print(f"layers {args.layer_height} mm: plate {args.plate_layers} = "
          f"{args.plate_layers * args.layer_height:.2f} mm, line {args.line_layers} = "
          f"{args.line_layers * args.layer_height:.2f} mm")
    print(f"mode {args.mode}, reference {ref.relative_to(ROOT) if ref.is_relative_to(ROOT) else ref}, "
          f"tolerance {TOL_MM} mm")
    print(f"{'tile':13s} {'status':6s} {'spec':>7s} {'ref out':>8s} {'ref line':>8s} {'min r':>6s}  line z")
    for n in names:
        r = check_tile(n, out / n, ref, args.mode, args.layer_height, args.plate_layers, args.line_layers, spec)
        if args.tab_grow:   # outline is meant to differ from the reference then
            r["errors"] = [e for e in r["errors"] if "outline deviates" not in e or "specification" in e]
            r["status"] = "FAIL" if r["errors"] else r["status"]
        results.append(r)
        print(f"{n:13s} {r['status']:6s} {r['dev_spec_mm']:7.4f} {r['dev_ref_outline_mm']:8.4f} "
              f"{r['dev_ref_line_mm']:8.4f} {r.get('min_radius', float('nan')):6.2f}  {r['line_z']}")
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

    failed = [r["name"] for r in results if r["status"] == "FAIL"]
    report = dict(mode=args.mode, reference=str(ref), tolerance_mm=TOL_MM, tiles=results,
                  fit=dict(spec=fit, exported=fit_real, ok=fit_ok))
    (out / "check_report.json").write_text(json.dumps(report, indent=1))
    print(f"{len(results) - len(failed)}/{len(results)} tiles pass" + ("" if fit_ok else ", FIT FAILED"))
    return 0 if not failed and fit_ok else 1


if __name__ == "__main__":
    sys.exit(main())
