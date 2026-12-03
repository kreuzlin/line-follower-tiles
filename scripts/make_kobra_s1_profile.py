#!/usr/bin/env python3
"""
make_kobra_s1_profile.py - build the project settings for the Anycubic Kobra S1 tile 3MFs.

    git clone --depth 1 --filter=blob:none --sparse -b develop \
        https://github.com/ANYCUBIC-3D/AnycubicSlicerNext /tmp/asn
    git -C /tmp/asn sparse-checkout set resources/profiles/Anycubic
    python3 scripts/make_kobra_s1_profile.py /tmp/asn/resources/profiles/Anycubic

Writes profiles/kobra_s1_anycubic_pla.project_settings.json (2 filaments: white
plate, black line) and profiles/kobra_s1_anycubic_pla_3f.project_settings.json
(3 filaments: + green marker fields), which scripts/make_3mf.py embeds as
Metadata/project_settings.config in the <name>_anycubic_kobra_s1.3mf files. The file is committed, so building the
3MFs (and CI) needs neither the slicer nor its profiles.

How it is built (no slicer binary needed):
 1. The official Anycubic Slicer Next system profiles are resolved (the
    "inherits" chains flattened):
        printer   PRINTER  (machine)
        process   PROCESS
        filament  FILAMENT  (used for filament 1 and 2)
 2. They are merged into one project config the way Anycubic Slicer Next
    (an OrcaSlicer fork) stores a project: printer and process keys as they
    are, every filament key as a list with one entry per filament,
    *_settings_id naming the system presets, inherits_group /
    different_settings_to_system / filament_ids for the preset loader
    (PresetBundle::load_config_file_config). Keys a profile does not set keep
    the slicer's defaults, exactly as for the system presets themselves.
 3. PROCESS_OVERRIDES and PROJECT_OVERRIDES below are applied, and the changed
    process keys are listed in different_settings_to_system, so the slicer
    selects the Kobra S1 system presets and shows the process as modified.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = {2: ROOT / "profiles" / "kobra_s1_anycubic_pla.project_settings.json",
       3: ROOT / "profiles" / "kobra_s1_anycubic_pla_3f.project_settings.json"}
COLOURS = {2: ["#FFFFFF", "#000000"],                 # plate white, line black
           3: ["#FFFFFF", "#000000", "#00AE42"]}      # + marker green

PRINTER = "Anycubic Kobra S1 0.4 nozzle"
PROCESS = "0.20mm Standard @Anycubic Kobra S1 0.4 nozzle"
FILAMENT = "Anycubic PLA @Anycubic Kobra S1 0.4 nozzle"

# Same print changes as for the X2D (docs/printing.md, ADR 0010), Orca key names
PROCESS_OVERRIDES = {
    "layer_height": "0.2",            # the tile is built on a 0.2 mm layer grid (ADR 0009)
    "initial_layer_print_height": "0.2",
    "top_shell_layers": "5",          # vendor default; 3 gave an uneven top on the Kobra S1 (ADR 0015)
    "top_shell_thickness": "0",       # the layer count alone decides, no thickness minimum
    "bottom_shell_layers": "2",
    "bottom_shell_thickness": "0",
    "wall_loops": "2",
    "sparse_infill_density": "15%",
    "thick_internal_bridges": "1",    # bridge over sparse infill as 0.4 mm strands, as Bambu Studio always does;
                                      # the vendor default (off) relies on 5 top layers, we print 3
    "enable_support": "0",
    "brim_type": "no_brim",
    "enable_prime_tower": "0",        # one nozzle, the Kobra S1 purges into its chute
    "flush_into_infill": "0",
    "flush_into_objects": "0",
    "timelapse_type": "0",            # traditional; "smooth" would force a prime tower
}
# Project-level settings (not part of a system preset), for n filaments
def project_overrides(n):
    return {
        "curr_bed_type": "Textured PEI Plate",
        "filament_colour": COLOURS[n],
        "default_filament_colour": [""] * n,
        # flush volumes like the slicer's own defaults: 0 on the diagonal, 280 elsewhere
        "flush_volumes_matrix": ["0" if i == j else "280" for i in range(n) for j in range(n)],
        "flush_volumes_vector": ["140"] * (2 * n),
        "flush_multiplier": ["1"],
    }
META_KEYS = {"type", "name", "from", "instantiation", "setting_id", "inherits", "description",
             "renamed_from", "is_custom_defined", "version", "filament_id", "compatible_printers",
             "compatible_printers_condition", "compatible_prints", "compatible_prints_condition"}


def index_profiles(folder: Path):
    idx = {}
    for root, _, files in os.walk(folder):
        for f in files:
            if not f.endswith(".json"):
                continue
            try:
                d = json.load(open(os.path.join(root, f)))
            except (OSError, ValueError):
                continue
            if isinstance(d, dict) and "name" in d:
                idx.setdefault(d["name"], os.path.join(root, f))
    return idx


def flatten(idx, name):
    d = json.load(open(idx[name]))
    base = flatten(idx, d["inherits"]) if d.get("inherits") else {}
    base.update(d)
    base.pop("inherits", None)
    return base


def git_rev(folder: Path):
    try:
        return subprocess.run(["git", "-C", str(folder), "rev-parse", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    folder = Path(argv[0])
    idx = index_profiles(folder)
    missing = [n for n in (PRINTER, PROCESS, FILAMENT) if n not in idx]
    if missing:
        print(f"profiles not found in {folder}: {missing}", file=sys.stderr)
        return 1
    machine, process, filament = (flatten(idx, n) for n in (PRINTER, PROCESS, FILAMENT))
    for n in (2, 3):
        write_profile(n, machine, process, filament, folder)
    return 0


def write_profile(nfil, machine, process, filament, folder):
    cfg = {}
    for d in (process, machine):
        cfg.update({k: v for k, v in d.items() if k not in META_KEYS})
    # filament keys: one list entry per filament
    for k, v in filament.items():
        if k in META_KEYS:
            continue
        if isinstance(v, list):
            cfg[k] = (v * nfil) if len(v) == 1 else v
        else:
            cfg[k] = [v] * nfil

    changed = sorted(k for k, v in PROCESS_OVERRIDES.items() if process.get(k) != v)
    cfg.update(PROCESS_OVERRIDES)
    cfg.update(project_overrides(nfil))
    cfg.update({
        "name": "project_settings",
        "from": "project",
        "printer_settings_id": PRINTER,
        "print_settings_id": PROCESS,
        "filament_settings_id": [FILAMENT] * nfil,
        "filament_ids": [filament.get("filament_id", "")] * nfil,
        "print_compatible_printers": [PRINTER],
        # [process, filament 1, filament 2, printer]
        "inherits_group": [""] * (nfil + 2),
        "different_settings_to_system": [";".join(changed)] + [""] * (nfil + 1),
        "compatible_machine_expression_group": [""] * (nfil + 2),
        "compatible_process_expression_group": [""] * nfil,
    })

    out = OUT[nfil]
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(cfg, indent=4, sort_keys=True) + "\n")
    if nfil == 2:
        meta = dict(source="https://github.com/ANYCUBIC-3D/AnycubicSlicerNext (resources/profiles/Anycubic)",
                    source_commit=git_rev(folder), printer=PRINTER, process=PROCESS, filament=FILAMENT,
                    process_overrides=PROCESS_OVERRIDES,
                    project_overrides={2: project_overrides(2), 3: project_overrides(3)},
                    changed_vs_system=changed)
        (out.parent / "kobra_s1_anycubic_pla.source.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"{out.relative_to(ROOT)}: {len(cfg)} keys, {nfil} filaments")
    print(f"  changed vs. system process: {', '.join(changed)}")


if __name__ == "__main__":
    sys.exit(main())
