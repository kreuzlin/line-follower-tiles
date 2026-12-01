#!/usr/bin/env python3
"""
make_3mf.py - build print-ready project 3MFs per tile and printer from the exported STLs.

    python3 scripts/make_3mf.py [--out out] [--printer KEY] [pattern ...]

One file per printer in PRINTERS, the printer in the file name:
    OUT/<name>/<name>_bambu_x2d.3mf          Bambu Lab X2D, Bambu Studio
    OUT/<name>/<name>_anycubic_kobra_s1.3mf  Anycubic Kobra S1, Anycubic Slicer Next

Each file holds:
  * one object "<name>" with two parts: "base" on filament 1 (white) and
    "line" on filament 2 (black), centred on plate 1
    (geometry written by write_3mf() from reference/python/linetiles.py)
  * Metadata/project_settings.config: printer, process and filaments of the
    printer (profiles/*.project_settings.json, built from the slicer's system
    profiles by scripts/make_print_profile.py (X2D) and
    scripts/make_kobra_s1_profile.py (Kobra S1))
  * plate settings: "Other layers filament sequence" customised to filament 1,
    then 2 from layer 2 to the end, so the top plate layer prints white first
    and the black line last (ADR 0011); for the X2D also filament map mode
    "Manual" with both filaments on extruder 1 (main nozzle)
Anycubic Slicer Next is an OrcaSlicer fork; it reads Bambu-format project 3MFs
including their settings (and writes its own projects in that format), so both
files share the same structure (ADR 0012).
Opening the file in the slicer is enough to slice and print.
"""
import argparse
import importlib.util
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

import trimesh

ROOT = Path(__file__).resolve().parent.parent
# key -> file name suffix, embedded settings, plate centre, generator tag, filament map
PRINTERS = {
    "bambu_x2d": dict(
        label="Bambu Lab X2D",
        profile=ROOT / "profiles" / "x2d_generic_pla.project_settings.json",
        centre=(128.0, 128.0),          # 256 x 256 mm bed
        app_version=None,               # None: the Bambu Studio version the settings were made with
        filament_map=True),             # two nozzles: pin both filaments to the main nozzle
    "anycubic_kobra_s1": dict(
        label="Anycubic Kobra S1",
        profile=ROOT / "profiles" / "kobra_s1_anycubic_pla.project_settings.json",
        centre=(125.0, 125.0),          # 250 x 250 mm bed
        # Anycubic Slicer Next tags its own projects "BambuStudio-<OrcaSlicer version>";
        # an older version than the slicer's avoids a "newer 3mf" notice
        app_version="2.0.0",
        filament_map=False),            # one nozzle
}
# Plate setting "Other layers filament sequence" = Customize: one range, layers 2 .. end
# (2147483646 = INT_MAX - 1, the value Bambu Studio's plate dialog writes for "End"),
# filament 1 (white) before filament 2 (black). Layout: begin end filament... per range.
OTHER_LAYERS_SEQUENCE = [2, 2147483646, 1, 2]
OTHER_LAYERS_SEQUENCE_NUMS = 1


def load_reference():
    spec = importlib.util.spec_from_file_location(
        "linetiles", ROOT / "reference" / "python" / "linetiles.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def model_settings(name, cfg, base_faces, line_faces, printer):
    """Metadata/model_settings.config: object, parts with extruders, plate settings."""
    cx, cy = printer["centre"]
    mat = "1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"
    filament_map = ""
    if printer["filament_map"]:
        filament_map = (f'    <metadata key="filament_map_mode" value="{cfg["filament_map_mode"]}"/>\n'
                        f'    <metadata key="filament_maps" value="{" ".join(cfg["filament_map"])}"/>\n')
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="3">
    <metadata key="name" value="{name}"/>
    <metadata key="extruder" value="1"/>
    <metadata face_count="{base_faces + line_faces}"/>
    <part id="1" subtype="normal_part">
      <metadata key="name" value="base"/>
      <metadata key="matrix" value="{mat}"/>
      <metadata key="extruder" value="1"/>
      <mesh_stat face_count="{base_faces}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
    <part id="2" subtype="normal_part">
      <metadata key="name" value="line"/>
      <metadata key="matrix" value="{mat}"/>
      <metadata key="extruder" value="2"/>
      <mesh_stat face_count="{line_faces}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
  </object>
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value=""/>
    <metadata key="locked" value="false"/>
    <metadata key="other_layers_print_sequence" value="{" ".join(map(str, OTHER_LAYERS_SEQUENCE))}"/>
    <metadata key="other_layers_print_sequence_nums" value="{OTHER_LAYERS_SEQUENCE_NUMS}"/>
{filament_map}    <metadata key="gcode_file" value=""/>
    <model_instance>
      <metadata key="object_id" value="3"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="101"/>
    </model_instance>
  </plate>
  <assemble>
   <assemble_item object_id="3" instance_id="0" transform="1 0 0 0 1 0 0 0 1 {cx} {cy} 0" offset="0 0 0"/>
  </assemble>
</config>
'''


def slice_info(version):
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<config>
  <header>
    <header_item key="X-BBL-Client-Type" value="slicer"/>
    <header_item key="X-BBL-Client-Version" value="{version}"/>
  </header>
</config>
'''


def write_project_3mf(write_3mf, path, name, base, line, cfg, printer):
    version = printer["app_version"] or cfg["version"]
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.3mf"
        write_3mf(str(raw), name, base, line, plate_center=printer["centre"])
        with zipfile.ZipFile(raw) as zin, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "3D/3dmodel.model":
                    # declare the Bambu Studio version the settings were made with
                    data = re.sub(rb"BambuStudio-[0-9.]+", f"BambuStudio-{version}".encode(), data)
                elif item.filename == "Metadata/model_settings.config":
                    data = model_settings(name, cfg, len(base.faces), len(line.faces), printer).encode()
                zout.writestr(item.filename, data)
            zout.writestr("Metadata/project_settings.config", json.dumps(cfg, indent=4, sort_keys=True))
            zout.writestr("Metadata/slice_info.config", slice_info(version))
            zout.writestr("Metadata/filament_sequence.json",
                          json.dumps({"plate_1": {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}}))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("patterns", nargs="*")
    ap.add_argument("--out", default=str(ROOT / "out"))
    ap.add_argument("--printer", choices=sorted(PRINTERS), action="append",
                    help="printer(s) to build for (default: all)")
    args = ap.parse_args(argv)
    out = Path(args.out)
    printers = {k: PRINTERS[k] for k in (args.printer or PRINTERS)}
    cfgs = {k: json.loads(p["profile"].read_text()) for k, p in printers.items()}
    write_3mf = load_reference().write_3mf
    names = args.patterns or sorted(p.name for p in out.iterdir() if (p / f"{p.name}_base.stl").exists())
    for name in names:
        d = out / name
        base = trimesh.load(d / f"{name}_base.stl", force="mesh")
        line = trimesh.load(d / f"{name}_line.stl", force="mesh")
        for key, printer in printers.items():
            write_project_3mf(write_3mf, d / f"{name}_{key}.3mf", name, base, line, cfgs[key], printer)
        print(f"  {name}: {', '.join(f'{name}_{k}.3mf' for k in printers)}  "
              f"base {len(base.faces)} / line {len(line.faces)} triangles")
    return 0


if __name__ == "__main__":
    sys.exit(main())
