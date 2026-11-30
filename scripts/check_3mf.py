#!/usr/bin/env python3
"""
check_3mf.py - verify the print settings and geometry embedded in the tile 3MFs.

    python3 scripts/check_3mf.py [--dir tiles] [pattern ...]

For every DIR/<name>/<name>.3mf:
  * the Bambu project files are present
  * Metadata/project_settings.config has the target values (EXPECTED below):
    printer X2D 0.4, process 0.20mm Standard with the fast changes, two PLA
    filaments white/black, manual filament map with both on the main nozzle
    (extruder 1 = direct drive, full bed), prime tower off, Textured PEI plate
  * every per-filament list has exactly two entries
  * model_settings.config: one object, parts "base" (filament 1) and
    "line" (filament 2), plate with filament_map_mode Manual and maps "1 1"
  * geometry: plate and line are whole layers of layer_height (plate 19 x
    0.2 = 3.8 mm, line 2 x 0.2 mm, top 4.2 mm), placed fully inside the
    printable area of the main nozzle
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
NS = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

FILAMENT = "Generic PLA @BBL X2D 0.4 nozzle"
EXPECTED = {
    "printer_settings_id": "Bambu Lab X2D 0.4 nozzle",
    "printer_model": "Bambu Lab X2D",
    "print_settings_id": "0.20mm Standard @BBL X2D",
    "filament_settings_id": [FILAMENT, FILAMENT],
    "filament_type": ["PLA", "PLA"],
    "filament_colour": ["#FFFFFF", "#000000"],
    "filament_map_mode": "Manual",
    "filament_map": ["1", "1"],
    "master_extruder_id": "1",
    "curr_bed_type": "Textured PEI Plate",
    "enable_prime_tower": "0",
    "flush_into_infill": "0",
    "flush_into_objects": "0",
    "enable_wrapping_detection": "0",
    "timelapse_type": "0",
    "layer_height": "0.2",
    "initial_layer_print_height": "0.2",
    "top_shell_layers": "3",
    "top_shell_thickness": "0",
    "bottom_shell_layers": "2",
    "bottom_shell_thickness": "0",
    "wall_loops": "2",
    "sparse_infill_density": "15%",
    "enable_support": "0",
    "brim_type": "no_brim",
}
PLATE_LAYERS, LINE_LAYERS = 19, 2
REQUIRED_FILES = ["3D/3dmodel.model", "3D/Objects/object_1.model", "Metadata/model_settings.config",
                  "Metadata/project_settings.config", "Metadata/slice_info.config", "[Content_Types].xml"]
# per-filament lists that legitimately have another length
NOT_PER_FILAMENT = {"filament_extruder_variant_list"}


def parse_area(s):
    pts = [tuple(map(float, p.split("x"))) for p in s.split(",")]
    xs, ys = zip(*pts)
    return min(xs), min(ys), max(xs), max(ys)


def meshes(z):
    """object id -> vertices (N, 3) from the object model file."""
    root = ET.fromstring(z.read("3D/Objects/object_1.model"))
    out = {}
    for obj in root.iter(f"{{{NS['m']}}}object"):
        v = [(float(e.get("x")), float(e.get("y")), float(e.get("z")))
             for e in obj.iter(f"{{{NS['m']}}}vertex")]
        out[obj.get("id")] = np.array(v)
    return out


def build_offset(z):
    root = ET.fromstring(z.read("3D/3dmodel.model"))
    item = root.find("m:build/m:item", NS)
    t = list(map(float, item.get("transform").split()))
    return np.array(t[9:12])


def check(path: Path):
    errs = []
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        errs += [f"missing {f}" for f in REQUIRED_FILES if f not in names]
        if errs:
            return errs, {}
        cfg = json.loads(z.read("Metadata/project_settings.config"))
        for k, want in EXPECTED.items():
            if cfg.get(k) != want:
                errs.append(f"{k} = {cfg.get(k)!r}, expected {want!r}")
        # the main nozzle: extruder 1 must be the direct drive one with the full bed
        if cfg.get("extruder_type", [None])[0] != "Direct Drive":
            errs.append(f"extruder 1 is {cfg.get('extruder_type')}, expected Direct Drive first")
        short = [k for k, v in cfg.items() if k.startswith("filament_") and isinstance(v, list)
                 and k not in NOT_PER_FILAMENT and len(v) != 2]
        if short:
            errs.append(f"per-filament lists without 2 entries: {short[:8]}")

        ms = ET.fromstring(z.read("Metadata/model_settings.config"))
        objs = ms.findall("object")
        parts = {p.find("metadata[@key='name']").get("value"): p.find("metadata[@key='extruder']").get("value")
                 for o in objs for p in o.findall("part")}
        if len(objs) != 1 or parts != {"base": "1", "line": "2"}:
            errs.append(f"objects/parts {len(objs)} {parts}, expected 1 object, base=1, line=2")
        plate = {m.get("key"): m.get("value") for m in ms.find("plate").findall("metadata")}
        if plate.get("filament_map_mode") != "Manual" or plate.get("filament_maps") != "1 1":
            errs.append(f"plate filament map {plate.get('filament_map_mode')!r} {plate.get('filament_maps')!r}")
        app = re.search(rb'name="Application">([^<]+)<', z.read("3D/3dmodel.model"))
        if not app or app.group(1).decode() != f"BambuStudio-{cfg.get('version')}":
            errs.append(f"Application {app and app.group(1)!r} does not match settings version {cfg.get('version')}")

        lh = float(cfg["layer_height"])
        off = build_offset(z)
        m = meshes(z)
        base, line = m.get("1"), m.get("2")
        info = {}
        if base is None or line is None:
            errs.append("meshes 1 (base) and 2 (line) not found")
            return errs, info
        bz, lz = base[:, 2], line[:, 2]
        info = dict(plate_mm=round(float(bz.max()), 3), top_mm=round(float(lz.max()), 3),
                    plate_layers=round(float(bz.max()) / lh, 3), line_layers=round(float(np.ptp(lz)) / lh, 3))
        if abs(bz.min()) > 1e-3 or abs(bz.max() - PLATE_LAYERS * lh) > 1e-3:
            errs.append(f"plate z {bz.min():.3f}..{bz.max():.3f}, expected 0..{PLATE_LAYERS * lh:.2f}")
        if abs(lz.min() - PLATE_LAYERS * lh) > 1e-3 or abs(lz.max() - (PLATE_LAYERS + LINE_LAYERS) * lh) > 1e-3:
            errs.append(f"line z {lz.min():.3f}..{lz.max():.3f}, expected "
                        f"{PLATE_LAYERS * lh:.2f}..{(PLATE_LAYERS + LINE_LAYERS) * lh:.2f}")
        allz = np.unique(np.round(np.concatenate([bz, lz]), 4))
        if any(abs(v / lh - round(v / lh)) > 1e-3 for v in allz):
            errs.append("heights not on the layer grid")
        # placement: inside the main nozzle's area and the bed
        pts = np.vstack([base, line])[:, :2] + off[:2]
        x0, y0 = pts.min(axis=0)
        x1, y1 = pts.max(axis=0)
        info["bbox_mm"] = [round(float(v), 2) for v in (x0, y0, x1, y1)]
        ax0, ay0, ax1, ay1 = parse_area(cfg["extruder_printable_area"][0])
        if x0 < ax0 or y0 < ay0 or x1 > ax1 or y1 > ay1:
            errs.append(f"tile {info['bbox_mm']} outside the main nozzle area {cfg['extruder_printable_area'][0]}")
    return errs, info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("patterns", nargs="*")
    ap.add_argument("--dir", default=str(ROOT / "tiles"), help="folder with <name>/<name>.3mf (default tiles/)")
    args = ap.parse_args(argv)
    d = Path(args.dir)
    names = args.patterns or sorted(p.name for p in d.iterdir() if (p / f"{p.name}.3mf").exists())
    if not names:
        print(f"no 3MFs in {d}", file=sys.stderr)
        return 1
    failed = 0
    print(f"{'tile':13s} {'status':6s} plate   top    layers   bbox on plate (mm)")
    for n in names:
        errs, info = check(d / n / f"{n}.3mf")
        failed += bool(errs)
        print(f"{n:13s} {'FAIL' if errs else 'PASS':6s} {info.get('plate_mm', 0):5.2f} {info.get('top_mm', 0):5.2f}"
              f"  {info.get('plate_layers', 0):g}+{info.get('line_layers', 0):g}  {info.get('bbox_mm')}")
        for e in errs:
            print(f"    ERROR {e}")
    print(f"{len(names) - failed}/{len(names)} 3MFs pass ({len(EXPECTED)} settings checked per file)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
