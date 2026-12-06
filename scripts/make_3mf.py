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
    (geometry written by write_3mf() from reference/python/linetiles.py);
    the one-colour border and corner pieces (PLAIN): "edge" with two pieces
    "edge_1", "edge_2", "edge_corner" with four pieces "edge_corner_1" .. "edge_corner_4",
    "blank" (a tile without a line) with the single part "blank"; all on filament 1,
    no custom filament order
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
import uuid
import zipfile
from pathlib import Path

import trimesh

ROOT = Path(__file__).resolve().parent.parent
# key -> file name suffix, embedded settings, plate centre, generator tag, filament map
PRINTERS = {
    "bambu_x2d": dict(
        label="Bambu Lab X2D",
        profile=ROOT / "profiles" / "x2d_generic_pla.project_settings.json",
        # 3 filaments (tiles with marker fields); written by make_print_profile.py on macOS
        profile_3f=ROOT / "profiles" / "x2d_generic_pla_3f.project_settings.json",
        centre=(128.0, 128.0),          # 256 x 256 mm bed
        app_version=None,               # None: the Bambu Studio version the settings were made with
        filament_map=True),             # two nozzles: pin both filaments to the main nozzle
    "anycubic_kobra_s1": dict(
        label="Anycubic Kobra S1",
        profile=ROOT / "profiles" / "kobra_s1_anycubic_pla.project_settings.json",
        profile_3f=ROOT / "profiles" / "kobra_s1_anycubic_pla_3f.project_settings.json",
        centre=(125.0, 125.0),          # 250 x 250 mm bed
        # Anycubic Slicer Next tags its own projects "BambuStudio-<OrcaSlicer version>";
        # an older version than the slicer's avoids a "newer 3mf" notice
        app_version="2.0.0",
        filament_map=False),            # one nozzle
}
# Plate setting "Other layers filament sequence" = Customize. Layout: per range
# begin, end, filament..., all ranges the same length (ParameterUtils.cpp);
# 2147483646 = INT_MAX - 1 is what the plate dialog writes for "End".
END = 2147483646
POCKET_LAYER = 19   # plate_layers in line_follower_tile.scad: the top plate layer holds the pocket
# 2 filaments: layers 2 .. end, filament 1 (plate) before 2 (line): one change per tile.
OTHER_LAYERS_SEQUENCE = [2, END, 1, 2]
OTHER_LAYERS_SEQUENCE_NUMS = 1
# 3 filaments (marker fields): layers 2 .. 19 plate, line, marker; from layer 20
# marker first (still loaded), then line: three changes per tile.
OTHER_LAYERS_SEQUENCE_3F = [2, POCKET_LAYER, 1, 2, 3, POCKET_LAYER + 1, END, 3, 2, 1]
OTHER_LAYERS_SEQUENCE_3F_NUMS = 2

# Tiles with swapped colours: filament 1 (plate) black, filament 2 (line) white.
# Same as INVERSE_PATTERNS in scad/patterns.scad.
INVERSE = {"curve_inverse"}
COLOURS = {"normal": ["#FFFFFF", "#000000"], "inverse": ["#000000", "#FFFFFF"],
           "marker": ["#FFFFFF", "#000000", "#00AE42"]}
# One-colour pieces without a line (border piece ADR 0016, corner piece ADR 0017, blank
# tile ADR 0018), name -> pieces per plate: OUT/<name>/<name>_x<n>.stl holds n pieces laid
# out for one plate; they become the parts <name>_1 .. <name>_<n>, all on filament 1.
# With one piece per plate the file is OUT/<name>/<name>.stl and the part is <name>.
# The printer's 2-filament profile is used; filament 2 stays unused.
PLAIN = {"edge": 2, "edge_corner": 4, "blank": 1}   # "corner" is a tile pattern
SLOPED = {"edge", "edge_corner"}                    # pieces with a sloping outer edge


def plain_stl(d: Path, name: str):
    return d / (f"{name}.stl" if PLAIN[name] == 1 else f"{name}_x{PLAIN[name]}.stl")


def plain_parts(name: str):
    n = PLAIN[name]
    return [(name, 1)] if n == 1 else [(f"{name}_{i}", 1) for i in range(1, n + 1)]


def is_tile_dir(p: Path):
    """A folder with the STLs of a tile or of a one-colour piece."""
    return (p / f"{p.name}_base.stl").exists() or (p.name in PLAIN and plain_stl(p, p.name).exists())


def tile_kind(d: Path, name: str):
    """Parts, filament colours and plate filament order of a tile."""
    if name in PLAIN:   # no colour change: the plate keeps the default filament order
        return dict(kind="plain", parts=plain_parts(name), nfil=2, sloped=name in SLOPED,
                    colours=COLOURS["normal"], seq=None, seq_nums=None)
    if (d / f"{name}_marker.stl").exists():
        return dict(kind="marker", parts=[("base", 1), ("line", 2), ("marker", 3)], nfil=3,
                    colours=COLOURS["marker"], seq=OTHER_LAYERS_SEQUENCE_3F, seq_nums=OTHER_LAYERS_SEQUENCE_3F_NUMS)
    kind = "inverse" if name in INVERSE else "normal"
    return dict(kind=kind, parts=[("base", 1), ("line", 2)], nfil=2, colours=COLOURS[kind],
                seq=OTHER_LAYERS_SEQUENCE, seq_nums=OTHER_LAYERS_SEQUENCE_NUMS)


def tile_config(printer, tile, cache={}):
    """Project settings for a printer and tile, or None if the printer has no
    profile for that many filaments yet."""
    path = printer["profile"] if tile["nfil"] == 2 else printer.get("profile_3f")
    if path is None or not path.exists():
        return None
    if path not in cache:
        cache[path] = json.loads(path.read_text())
    cfg = dict(cache[path])
    cfg["filament_colour"] = list(tile["colours"])
    return cfg


def load_reference():
    spec = importlib.util.spec_from_file_location(
        "linetiles", ROOT / "reference" / "python" / "linetiles.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def model_settings(name, cfg, part_meshes, printer, tile):
    """Metadata/model_settings.config: object, parts with extruders, plate settings.
    part_meshes: [(part name, extruder, mesh)] in object id order 1, 2, ..."""
    cx, cy = printer["centre"]
    mat = "1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"
    obj_id = len(part_meshes) + 1
    parts = "".join(f'''    <part id="{i}" subtype="normal_part">
      <metadata key="name" value="{pname}"/>
      <metadata key="matrix" value="{mat}"/>
      <metadata key="extruder" value="{ext}"/>
      <mesh_stat face_count="{len(m.faces)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
''' for i, (pname, ext, m) in enumerate(part_meshes, start=1))
    faces = sum(len(m.faces) for _, _, m in part_meshes)
    filament_map = ""
    if printer["filament_map"]:
        filament_map = (f'    <metadata key="filament_map_mode" value="{cfg["filament_map_mode"]}"/>\n'
                        f'    <metadata key="filament_maps" value="{" ".join(cfg["filament_map"])}"/>\n')
    sequence = "" if tile["seq"] is None else (
        f'    <metadata key="other_layers_print_sequence" value="{" ".join(map(str, tile["seq"]))}"/>\n'
        f'    <metadata key="other_layers_print_sequence_nums" value="{tile["seq_nums"]}"/>\n')
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="{obj_id}">
    <metadata key="name" value="{name}"/>
    <metadata key="extruder" value="1"/>
    <metadata face_count="{faces}"/>
{parts}  </object>
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value=""/>
    <metadata key="locked" value="false"/>
{sequence}{filament_map}    <metadata key="gcode_file" value=""/>
    <model_instance>
      <metadata key="object_id" value="{obj_id}"/>
      <metadata key="instance_id" value="0"/>
      <metadata key="identify_id" value="101"/>
    </model_instance>
  </plate>
  <assemble>
   <assemble_item object_id="{obj_id}" instance_id="0" transform="1 0 0 0 1 0 0 0 1 {cx} {cy} 0" offset="0 0 0"/>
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


def _add_parts(model: bytes, objects: bytes, extra_meshes, mesh_xml):
    """Add meshes 3, 4, ... to the two-part 3MF written by linetiles.write_3mf:
    mesh objects into 3D/Objects/object_1.model, components into the assembly
    object, which moves from id 3 to id len(parts) + 1."""
    n_parts = 2 + len(extra_meshes)
    new_objs = "".join(mesh_xml(m, 3 + i) for i, m in enumerate(extra_meshes)).encode()
    objects = objects.replace(b" </resources>", new_objs + b" </resources>", 1)
    comp = re.search(rb'    <component p:path="/3D/Objects/object_1.model" objectid="2"[^\n]*\n', model).group(0)
    new_comps = b"".join(re.sub(rb'objectid="2" p:UUID="[^"]+"',
                                f'objectid="{3 + i}" p:UUID="{uuid.uuid4()}"'.encode(), comp)
                         for i in range(len(extra_meshes)))
    model = model.replace(comp, comp + new_comps, 1)
    model = model.replace(b'<object id="3" ', f'<object id="{n_parts + 1}" '.encode(), 1)
    model = re.sub(rb'<item objectid="3" ', f'<item objectid="{n_parts + 1}" '.encode(), model, count=1)
    return model, objects


def _drop_second_part(model: bytes, objects: bytes):
    """Reduce the two-part 3MF written by linetiles.write_3mf to its first part: remove
    mesh object 2 and its component; the assembly object moves from id 3 to id 2."""
    start = objects.index(b'  <object id="2" ')
    end = objects.index(b"  </object>\n", start) + len(b"  </object>\n")
    objects = objects[:start] + objects[end:]
    comp = re.search(rb'    <component p:path="/3D/Objects/object_1.model" objectid="2"[^\n]*\n', model).group(0)
    model = model.replace(comp, b"", 1)
    model = model.replace(b'<object id="3" ', b'<object id="2" ', 1)
    model = re.sub(rb'<item objectid="3" ', b'<item objectid="2" ', model, count=1)
    return model, objects


def write_project_3mf(ref, path, name, part_meshes, cfg, printer, tile):
    version = printer["app_version"] or cfg["version"]
    single = len(part_meshes) == 1
    base = part_meshes[0][2]
    line = base if single else part_meshes[1][2]   # placeholder, dropped again below
    extra = [m for _, _, m in part_meshes[2:]]
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "raw.3mf"
        ref.write_3mf(str(raw), name, base, line, plate_center=printer["centre"])
        with zipfile.ZipFile(raw) as zin, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zout:
            files = {i.filename: zin.read(i.filename) for i in zin.infolist()}
            if single:
                files["3D/3dmodel.model"], files["3D/Objects/object_1.model"] = _drop_second_part(
                    files["3D/3dmodel.model"], files["3D/Objects/object_1.model"])
            if extra:
                files["3D/3dmodel.model"], files["3D/Objects/object_1.model"] = _add_parts(
                    files["3D/3dmodel.model"], files["3D/Objects/object_1.model"], extra, ref._mesh_xml)
            for fname, data in files.items():
                if fname == "3D/3dmodel.model":
                    # declare the Bambu Studio version the settings were made with
                    data = re.sub(rb"BambuStudio-[0-9.]+", f"BambuStudio-{version}".encode(), data)
                elif fname == "Metadata/model_settings.config":
                    data = model_settings(name, cfg, part_meshes, printer, tile).encode()
                zout.writestr(fname, data)
            zout.writestr("Metadata/project_settings.config", json.dumps(cfg, indent=4, sort_keys=True))
            zout.writestr("Metadata/slice_info.config", slice_info(version))
            zout.writestr("Metadata/filament_sequence.json",
                          json.dumps({"plate_1": {"nozzle_sequence": [], "optimal_assignment": [], "sequence": []}}))


def load_parts(d: Path, name: str, tile):
    """[(part name, extruder, mesh)] of a tile, in object id order."""
    if tile["kind"] != "plain":
        return [(pn, ext, trimesh.load(d / f"{name}_{pn}.stl", force="mesh")) for pn, ext in tile["parts"]]
    # the pieces of <name>_x<n>.stl, front row first and left to right, centred on the
    # origin like a tile
    pair = trimesh.load(plain_stl(d, name), force="mesh")
    pair.merge_vertices()
    bodies = sorted(pair.split(only_watertight=False),
                    key=lambda b: (round(float(b.bounds[0][1]), 1), round(float(b.bounds[0][0]), 1)))
    if len(bodies) != len(tile["parts"]):
        raise SystemExit(f"{plain_stl(d, name).name}: {len(bodies)} bodies, expected {len(tile['parts'])}")
    centre = (pair.bounds[0] + pair.bounds[1]) / 2
    for b in bodies:
        b.apply_translation([-centre[0], -centre[1], 0])
    return [(pn, ext, b) for (pn, ext), b in zip(tile["parts"], bodies)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("patterns", nargs="*")
    ap.add_argument("--out", default=str(ROOT / "out"))
    ap.add_argument("--printer", choices=sorted(PRINTERS), action="append",
                    help="printer(s) to build for (default: all)")
    args = ap.parse_args(argv)
    out = Path(args.out)
    printers = {k: PRINTERS[k] for k in (args.printer or PRINTERS)}
    ref = load_reference()
    names = args.patterns or sorted(p.name for p in out.iterdir() if is_tile_dir(p))
    for name in names:
        d = out / name
        tile = tile_kind(d, name)
        part_meshes = load_parts(d, name, tile)
        made, skipped = [], []
        for key, printer in printers.items():
            cfg = tile_config(printer, tile)
            target = d / f"{name}_{key}.3mf"
            if cfg is None:
                skipped.append(key)
                continue
            write_project_3mf(ref, target, name, part_meshes, cfg, printer, tile)
            made.append(target.name)
        print(f"  {name} ({tile['kind']}): {', '.join(made)}  "
              + " / ".join(f"{pn} {len(m.faces)}" for pn, _, m in part_meshes) + " triangles"
              + (f"  SKIPPED {', '.join(skipped)}: no {tile['nfil']}-filament profile" if skipped else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
