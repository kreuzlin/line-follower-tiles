#!/usr/bin/env python3
"""
make_3mf.py - build a Bambu Studio 3MF per tile from the exported STLs.

    python3 scripts/make_3mf.py [--out out] [pattern ...]

Each OUT/<name>/<name>.3mf holds one object "<name>" with two parts:
"base" on filament 1 and "line" on filament 2 (Metadata/model_settings.config).
Uses write_3mf() from the reference generator reference/python/linetiles.py.
"""
import argparse
import importlib.util
import sys
from pathlib import Path

import trimesh

ROOT = Path(__file__).resolve().parent.parent


def load_reference():
    spec = importlib.util.spec_from_file_location(
        "linetiles", ROOT / "reference" / "python" / "linetiles.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("patterns", nargs="*")
    ap.add_argument("--out", default=str(ROOT / "out"))
    args = ap.parse_args(argv)
    out = Path(args.out)
    write_3mf = load_reference().write_3mf
    names = args.patterns or sorted(p.name for p in out.iterdir() if (p / f"{p.name}_base.stl").exists())
    for name in names:
        d = out / name
        base = trimesh.load(d / f"{name}_base.stl", force="mesh")
        line = trimesh.load(d / f"{name}_line.stl", force="mesh")
        write_3mf(str(d / f"{name}.3mf"), name, base, line)
        print(f"  {name}.3mf  base {len(base.faces)} / line {len(line.faces)} triangles")
    return 0


if __name__ == "__main__":
    sys.exit(main())
