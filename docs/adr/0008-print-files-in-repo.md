# 0008 Print files are committed, only after the check passes

Status: Accepted (2026-11-30)

## Context
Most users want to print a tile, not install OpenSCAD and Python. Generated files in git
make the repository bigger (about 14 MB for 17 tiles) and can get out of date.

## Decision
The print files are committed in `tiles/<name>/` (`_base.stl`, `_line.stl`, `.3mf`,
`.png`) plus `tiles/overview.png`. They are generated into the untracked `out/` folder
and copied to `tiles/` only by `make publish`, which runs `check_tiles.py` first and
stops when it fails.

## Consequences
- Printing needs no toolchain.
- After a model change `make publish` must be run and the result committed; CI checks
  the model on every push.
- Larger repository; acceptable at the current size.
