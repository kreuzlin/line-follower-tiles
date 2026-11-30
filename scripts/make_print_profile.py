#!/usr/bin/env python3
"""
make_print_profile.py - build the Bambu Studio project settings embedded in every tile 3MF.

    python3 scripts/make_print_profile.py            (macOS, Bambu Studio installed)

Writes profiles/x2d_generic_pla.project_settings.json, which scripts/make_3mf.py
embeds as Metadata/project_settings.config. The file is committed, so building
3MFs (and CI) does not need Bambu Studio.

How it is built:
 1. The system profiles of the installed Bambu Studio are resolved (the
    "inherits" chains flattened):
        printer   PRINTER  (machine)
        process   PROCESS
        filament  FILAMENT  (used for filament 1 and 2)
 2. The Bambu Studio CLI loads them with two placeholder parts and exports a
    project 3MF (no slicing). Its Metadata/project_settings.config is Bambu's
    own serialisation of the complete project config: all keys and their
    formats come from Bambu Studio, nothing is guessed.
 3. OVERRIDES below are applied (print settings, colours, filament mapping,
    prime tower off, bed type), project-level per-filament lists are brought
    to two entries, and the changed process keys are listed in
    different_settings_to_system so the GUI shows the process as modified.
"""
from __future__ import annotations

import glob
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "profiles" / "x2d_generic_pla.project_settings.json"
BAMBU_APP = Path(os.environ.get("BAMBU_STUDIO", "/Applications/BambuStudio.app"))
BAMBU_CLI = BAMBU_APP / "Contents/MacOS/BambuStudio"
PROFILES = BAMBU_APP / "Contents/Resources/profiles/BBL"

PRINTER = "Bambu Lab X2D 0.4 nozzle"
PROCESS = "0.20mm Standard @BBL X2D"
FILAMENT = "Generic PLA @BBL X2D 0.4 nozzle"

# Process changes against PROCESS (docs/printing.md, ADR 0010)
PROCESS_OVERRIDES = {
    "top_shell_layers": "3",
    "top_shell_thickness": "0",      # else the 1 mm minimum of the profile forces 5 top layers
    "bottom_shell_layers": "2",
    "bottom_shell_thickness": "0",
    "wall_loops": "2",
    "sparse_infill_density": "15%",
    "enable_support": "0",
    "brim_type": "no_brim",
    "enable_prime_tower": "0",       # both filaments on one nozzle: purge goes to the chute
    "flush_into_infill": "0",        # needs a prime tower; no infill above the plate anyway
    "flush_into_objects": "0",
    "enable_wrapping_detection": "0",  # clumping detection would require a prime tower
    "timelapse_type": "0",           # traditional; "smooth" would require a prime tower
}
# Project-level settings (not part of a system preset)
PROJECT_OVERRIDES = {
    "curr_bed_type": "Textured PEI Plate",
    "filament_colour": ["#FFFFFF", "#000000"],     # filament 1 white (base), 2 black (line)
    "default_filament_colour": ["", ""],
    "filament_map_mode": "Manual",                 # no automatic regrouping
    "filament_map": ["1", "1"],                    # both on extruder 1 = main nozzle
    "filament_nozzle_map": ["1", "1"],
}
TWO_FILAMENTS = 2


def index_profiles():
    idx = {}
    for f in glob.glob(str(PROFILES / "**" / "*.json"), recursive=True):
        try:
            d = json.load(open(f))
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and "name" in d:
            idx.setdefault(d["name"], f)
    return idx


def flatten(idx, name):
    d = json.load(open(idx[name]))
    base = flatten(idx, d["inherits"]) if d.get("inherits") else {}
    base.update(d)
    base.pop("inherits", None)
    return base


def cube_stl(path, x0, z0, size=10.0):
    import trimesh
    m = trimesh.creation.box(extents=[size, size, size])
    m.apply_translation([x0, 128, z0 + size / 2])
    m.export(path)


def main():
    if not BAMBU_CLI.exists():
        print(f"Bambu Studio not found at {BAMBU_APP} (set BAMBU_STUDIO)", file=sys.stderr)
        return 1
    idx = index_profiles()
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        files = {}
        for kind, name in (("machine", PRINTER), ("process", PROCESS), ("filament", FILAMENT)):
            d = flatten(idx, name)
            d["from"] = "system"
            files[kind] = t / f"{kind}.json"
            files[kind].write_text(json.dumps(d, indent=1))
        cube_stl(t / "a.stl", 100, 0)
        cube_stl(t / "b.stl", 150, 0)
        cmd = [str(BAMBU_CLI), "--outputdir", str(t / "o"), "--export-3mf", "p.3mf",
               "--load-settings", f"{files['machine']};{files['process']}",
               "--load-filaments", f"{files['filament']};{files['filament']}",
               "--load-filament-ids", "1,2", str(t / "a.stl"), str(t / "b.stl")]
        (t / "o").mkdir()
        res = subprocess.run(cmd, capture_output=True, text=True, cwd=t)
        if res.returncode != 0 or not (t / "o" / "p.3mf").exists():
            print(res.stdout[-2000:], res.stderr[-2000:], file=sys.stderr)
            print(f"Bambu Studio CLI failed ({res.returncode})", file=sys.stderr)
            return 1
        with zipfile.ZipFile(t / "o" / "p.3mf") as z:
            cfg = json.loads(z.read("Metadata/project_settings.config"))
    version = cfg.get("version")

    # sanity: the CLI really used the requested presets
    for key, want in (("printer_settings_id", PRINTER), ("print_settings_id", PROCESS),
                      ("filament_settings_id", [FILAMENT] * TWO_FILAMENTS)):
        if cfg.get(key) != want:
            print(f"unexpected {key}: {cfg.get(key)!r}", file=sys.stderr)
            return 1

    # project-level per-filament lists that the CLI leaves at one entry
    padded = []
    for k, v in cfg.items():
        if (k.startswith("filament_") or k == "default_filament_colour") and isinstance(v, list) and len(v) == 1:
            cfg[k] = v * TWO_FILAMENTS
            padded.append(k)
    changed = sorted(k for k, v in PROCESS_OVERRIDES.items() if cfg.get(k) != v)
    cfg.update(PROCESS_OVERRIDES)
    cfg.update(PROJECT_OVERRIDES)
    # [process, filament 1, filament 2, printer]: keys that differ from the system preset
    diff = cfg.get("different_settings_to_system", [""] * 4)
    diff[0] = ";".join(changed)
    cfg["different_settings_to_system"] = diff

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(cfg, indent=4, sort_keys=True) + "\n")
    meta = dict(bambu_studio=version, printer=PRINTER, process=PROCESS, filament=FILAMENT,
                process_overrides=PROCESS_OVERRIDES, project_overrides=PROJECT_OVERRIDES,
                padded_to_two_filaments=sorted(padded), changed_vs_system=changed)
    (OUT.parent / "x2d_generic_pla.source.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"{OUT.relative_to(ROOT)}: {len(cfg)} keys, Bambu Studio {version}")
    print(f"  changed vs. system process: {', '.join(changed)}")
    print(f"  padded to 2 filaments: {', '.join(sorted(padded))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
