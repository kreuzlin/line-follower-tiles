#!/usr/bin/env python3
"""
check_3mf.py - verify the print settings and geometry embedded in the tile 3MFs.

    python3 scripts/check_3mf.py [--dir tiles] [pattern ...]

For every DIR/<name>/<name>_<printer>.3mf (printers: see PRINTERS in make_3mf.py):
  * the project files are present
  * Metadata/project_settings.config has the target values (COMMON + the
    printer's entry in EXPECTED below): process 0.20 mm with the fast
    changes, two PLA filaments white/black, prime tower off, Textured PEI
    plate; X2D: manual filament map with both on the main nozzle
    (extruder 1 = direct drive, full bed)
  * every per-filament list has exactly two entries
  * the settings equal the committed profiles/*.project_settings.json
  * model_settings.config: one object, parts "base" (filament 1) and
    "line" (filament 2), the custom filament order for layers 2 .. end:
    filament 1, then 2 (the top plate layer prints white, then the black
    line; ADR 0011); X2D: plate filament_map_mode Manual and maps "1 1"
  * geometry: plate and line are whole layers of layer_height (plate 19 x
    0.2 = 0 .. 3.8 mm, line 1 layer inlaid + 1 raised = 3.6 .. 4.0 mm),
    placed fully inside the printable area (X2D: of the main nozzle)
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
sys.path.insert(0, str(ROOT / "scripts"))
from make_3mf import PRINTERS, is_tile_dir, tile_config, tile_kind  # noqa: E402
NS = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}

X2D_FILAMENT = "Generic PLA @BBL X2D 0.4 nozzle"
S1_FILAMENT = "Anycubic PLA @Anycubic Kobra S1 0.4 nozzle"
EXPECTED = {
    "bambu_x2d": {
        "printer_settings_id": "Bambu Lab X2D 0.4 nozzle",
        "printer_model": "Bambu Lab X2D",
        "print_settings_id": "0.20mm Standard @BBL X2D",
        "filament_map_mode": "Manual",
        "master_extruder_id": "1",
        "enable_wrapping_detection": "0",
        "top_shell_layers": "3",
    },
    "anycubic_kobra_s1": {
        "printer_settings_id": "Anycubic Kobra S1 0.4 nozzle",
        "printer_model": "Anycubic Kobra S1",
        "print_settings_id": "0.20mm Standard @Anycubic Kobra S1 0.4 nozzle",
        "printable_area": ["0x0", "250x0", "250x250", "0x250"],
        "single_extruder_multi_material": "1",
        "thick_internal_bridges": "1",
        "top_shell_layers": "5",          # ADR 0015
    },
}
FILAMENT = {"bambu_x2d": X2D_FILAMENT, "anycubic_kobra_s1": S1_FILAMENT}
COMMON = {
    "curr_bed_type": "Textured PEI Plate",
    "enable_prime_tower": "0",
    "flush_into_infill": "0",
    "flush_into_objects": "0",
    "timelapse_type": "0",
    "layer_height": "0.2",
    "initial_layer_print_height": "0.2",
    "top_shell_thickness": "0",
    "bottom_shell_layers": "2",
    "bottom_shell_thickness": "0",
    "wall_loops": "2",
    "sparse_infill_density": "15%",
    "enable_support": "0",
    "brim_type": "no_brim",
}
PLATE_LAYERS, INLAY_LAYERS, RAISED_LAYERS = 19, 1, 1
EDGE_LAYERS = 2   # outer edge of the border piece (scad/edge_tile.scad)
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


def check(path: Path, key: str, tile: dict, expected_cfg: dict):
    errs = []
    printer = PRINTERS[key]
    n = tile["nfil"]
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        errs += [f"missing {f}" for f in REQUIRED_FILES if f not in names]
        if errs:
            return errs, {}
        cfg = json.loads(z.read("Metadata/project_settings.config"))
        per_tile = {"filament_type": ["PLA"] * n, "filament_colour": list(tile["colours"]),
                    "filament_settings_id": [FILAMENT[key]] * n}
        if printer["filament_map"]:
            per_tile["filament_map"] = ["1"] * n
        for k, want in {**COMMON, **EXPECTED[key], **per_tile}.items():
            if cfg.get(k) != want:
                errs.append(f"{k} = {cfg.get(k)!r}, expected {want!r}")
        if cfg != expected_cfg:
            src = printer["profile"] if n == 2 else printer["profile_3f"]
            errs.append(f"settings differ from {src.relative_to(ROOT)} (+ tile colours)")
        if printer["filament_map"]:
            # the main nozzle: extruder 1 must be the direct drive one with the full bed
            if cfg.get("extruder_type", [None])[0] != "Direct Drive":
                errs.append(f"extruder 1 is {cfg.get('extruder_type')}, expected Direct Drive first")
        short = [k for k, v in cfg.items() if k.startswith("filament_") and isinstance(v, list)
                 and k not in NOT_PER_FILAMENT and len(v) != n]
        if short:
            errs.append(f"per-filament lists without {n} entries: {short[:8]}")

        ms = ET.fromstring(z.read("Metadata/model_settings.config"))
        objs = ms.findall("object")
        parts = {p.find("metadata[@key='name']").get("value"): p.find("metadata[@key='extruder']").get("value")
                 for o in objs for p in o.findall("part")}
        want_parts = {pn: str(ext) for pn, ext in tile["parts"]}
        if len(objs) != 1 or parts != want_parts:
            errs.append(f"objects/parts {len(objs)} {parts}, expected 1 object, {want_parts}")
        plate = {m.get("key"): m.get("value") for m in ms.find("plate").findall("metadata")}
        if printer["filament_map"] and (plate.get("filament_map_mode") != "Manual"
                                        or plate.get("filament_maps") != " ".join(["1"] * n)):
            errs.append(f"plate filament map {plate.get('filament_map_mode')!r} {plate.get('filament_maps')!r}")
        plate_sequence = ({"other_layers_print_sequence": None, "other_layers_print_sequence_nums": None}
                          if tile["seq"] is None else   # one colour: default filament order
                          {"other_layers_print_sequence": " ".join(map(str, tile["seq"])),
                           "other_layers_print_sequence_nums": str(tile["seq_nums"])})
        for k, want in plate_sequence.items():
            if plate.get(k) != want:
                errs.append(f"plate {k} = {plate.get(k)!r}, expected {want!r}")
        app = re.search(rb'name="Application">([^<]+)<', z.read("3D/3dmodel.model"))
        want_app = f"BambuStudio-{printer['app_version'] or cfg.get('version')}"
        if not app or app.group(1).decode() != want_app:
            errs.append(f"Application {app and app.group(1)!r}, expected {want_app!r}")

        lh = float(cfg["layer_height"])
        off = build_offset(z)
        m = meshes(z)
        base, line = m.get("1"), m.get("2")
        info = {}
        want_ids = [str(i) for i in range(1, len(tile["parts"]) + 1)]
        if sorted(m) != want_ids:
            errs.append(f"meshes {sorted(m)} found, expected {len(tile['parts'])} (1 base, 2 line, 3 marker)")
            return errs, info
        if tile["kind"] == "plain":
            # equal one-colour pieces of plate thickness; border and corner pieces slope
            # down to the outer edge, the blank tile is flat
            pieces = [m[str(i)] for i in range(1, len(tile["parts"]) + 1)]
            for i, v in enumerate(pieces, start=1):
                if abs(v[:, 2].min()) > 1e-3 or abs(v[:, 2].max() - PLATE_LAYERS * lh) > 1e-3:
                    errs.append(f"piece {i} z {v[:, 2].min():.3f}..{v[:, 2].max():.3f}, expected 0..{PLATE_LAYERS * lh:.2f}")
                if tile["sloped"] and not np.any(np.abs(v[:, 2] - EDGE_LAYERS * lh) < 1e-3):
                    errs.append(f"piece {i} has no outer edge at {EDGE_LAYERS * lh:.2f} mm")
                if not tile["sloped"] and np.any((np.abs(v[:, 2]) > 1e-3) & (np.abs(v[:, 2] - PLATE_LAYERS * lh) > 1e-3)):
                    errs.append(f"piece {i} is not a flat plate (vertices between 0 and {PLATE_LAYERS * lh:.2f} mm)")
            size = [v.max(axis=0) - v.min(axis=0) for v in pieces]
            if max(np.abs(s - size[0]).max() for s in size) > 1e-3:
                errs.append(f"the pieces differ in size: {[s.round(3).tolist() for s in size]}")
            info = dict(base_z=[round(float(base[:, 2].min()), 3), round(float(base[:, 2].max()), 3)],
                        line_z="one colour", layers=f"{base[:, 2].max() / lh:g} x{len(pieces)}")
        elif n == 3:
            mz = m["3"][:, 2]
            if abs(mz.min() - line[:, 2].min()) > 1e-3 or abs(mz.max() - line[:, 2].max()) > 1e-3:
                errs.append(f"marker z {mz.min():.3f}..{mz.max():.3f} differs from the line")
        if tile["kind"] != "plain":
            errs += check_heights(base, line, lh, info)
        # placement: inside the printable area (X2D: of the main nozzle)
        pts = np.vstack(list(m.values()))[:, :2] + off[:2]
        x0, y0 = pts.min(axis=0)
        x1, y1 = pts.max(axis=0)
        info["bbox_mm"] = [round(float(v), 2) for v in (x0, y0, x1, y1)]
        area = (cfg["extruder_printable_area"][0] if "extruder_printable_area" in cfg
                else ",".join(cfg["printable_area"]))
        ax0, ay0, ax1, ay1 = parse_area(area)
        if x0 < ax0 or y0 < ay0 or x1 > ax1 or y1 > ay1:
            errs.append(f"tile {info['bbox_mm']} outside the printable area {area}")
    return errs, info


def check_heights(base, line, lh, info):
    """Plate and line of a tile: whole layers, pocket for the inlaid line layer."""
    errs = []
    bz, lz = base[:, 2], line[:, 2]
    plate_z, line_z = (0.0, PLATE_LAYERS * lh), ((PLATE_LAYERS - INLAY_LAYERS) * lh, (PLATE_LAYERS + RAISED_LAYERS) * lh)
    info.update(base_z=[round(float(bz.min()), 3), round(float(bz.max()), 3)],
                line_z=[round(float(lz.min()), 3), round(float(lz.max()), 3)],
                layers=f"{bz.max() / lh:g} / {(lz.max() - lz.min()) / lh:g}")
    if abs(bz.min() - plate_z[0]) > 1e-3 or abs(bz.max() - plate_z[1]) > 1e-3:
        errs.append(f"plate z {bz.min():.3f}..{bz.max():.3f}, expected {plate_z[0]:.2f}..{plate_z[1]:.2f}")
    if abs(lz.min() - line_z[0]) > 1e-3 or abs(lz.max() - line_z[1]) > 1e-3:
        errs.append(f"line z {lz.min():.3f}..{lz.max():.3f}, expected {line_z[0]:.2f}..{line_z[1]:.2f}")
    # pocket: the base has vertices at the bottom of the pocket (3.6 mm)
    if INLAY_LAYERS and not np.any(np.abs(bz - line_z[0]) < 1e-3):
        errs.append(f"no pocket in the base at {line_z[0]:.2f} mm")
    allz = np.unique(np.round(np.concatenate([bz, lz]), 4))
    if any(abs(v / lh - round(v / lh)) > 1e-3 for v in allz):
        errs.append("heights not on the layer grid")
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("patterns", nargs="*")
    ap.add_argument("--dir", default=str(ROOT / "tiles"), help="folder with <name>/<name>.3mf (default tiles/)")
    args = ap.parse_args(argv)
    d = Path(args.dir)
    names = args.patterns or sorted(p.name for p in d.iterdir() if is_tile_dir(p))
    if not names:
        print(f"no tiles in {d}", file=sys.stderr)
        return 1
    failed = total = skipped = 0
    print(f"{'tile':15s} {'printer':18s} {'status':6s} base z        line z        layers   bbox on plate (mm)")
    for n in names:
        tile = tile_kind(d / n, n)
        for key in PRINTERS:
            path = d / n / f"{n}_{key}.3mf"
            expected = tile_config(PRINTERS[key], tile)
            if expected is None:   # no profile for this many filaments yet: no file expected
                skipped += 1
                status = "SKIP"
                errs, info = ([f"{path.name} exists but there is no {tile['nfil']}-filament profile"]
                              if path.exists() else []), {}
                print(f"{n:15s} {key:18s} {'FAIL' if errs else status:6s} no {tile['nfil']}-filament profile for this printer")
                failed += bool(errs)
                total += bool(errs)
                for e in errs:
                    print(f"    ERROR {e}")
                continue
            total += 1
            errs, info = check(path, key, tile, expected) if path.exists() else ([f"missing {path.name}"], {})
            failed += bool(errs)
            print(f"{n:15s} {key:18s} {'FAIL' if errs else 'PASS':6s} {str(info.get('base_z')):13s} "
                  f"{str(info.get('line_z')):13s} {info.get('layers', ''):8s} {info.get('bbox_mm')}")
            for e in errs:
                print(f"    ERROR {e}")
    print(f"{total - failed}/{total} 3MFs pass (per file: settings vs. target values and committed profile, "
          f"parts, plate filament order, geometry, placement)"
          + (f"; {skipped} skipped (no profile for that many filaments)" if skipped else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
