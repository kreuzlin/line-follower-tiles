# Architecture decision records

Format: Context, Decision, Consequences, Status. Numbered in order of creation.

| # | Decision |
|---|---|
| [0001](0001-rebuild-geometry-parametrically.md) | Rebuild the tile geometry parametrically instead of reusing the original STLs |
| [0002](0002-line-as-separate-body.md) | Line as a separate body instead of the 0.013 mm step |
| [0003](0003-raised-line-two-layers.md) | Raised line in 2 layers (0.4 mm) instead of a flush inlay (superseded by 0011) |
| [0004](0004-both-filaments-main-nozzle.md) | Both filaments on the main nozzle |
| [0005](0005-default-fit-like-original.md) | Default fit exactly like the original (tab_grow = 0) |
| [0006](0006-openscad-primary-python-reference.md) | OpenSCAD as the primary source, Python generator as reference and checker |
| [0007](0007-design-rules.md) | Design rules for line patterns |
| [0008](0008-print-files-in-repo.md) | Print files are committed, only after the check passes |
| [0009](0009-plate-thickness-whole-layers.md) | Plate thickness 3.8 mm, in whole layers |
| [0010](0010-print-ready-3mf-projects.md) | Print-ready 3MF projects with embedded Bambu Studio settings, prime tower off |
| [0011](0011-line-half-inlaid.md) | Line half inlaid: 1 layer in the plate, 1 layer raised |
| [0012](0012-kobra-s1-3mf-and-printer-in-file-name.md) | Print-ready 3MFs for the Anycubic Kobra S1, printer name in the file name |
| [0013](0013-new-tiles-marker-part-inverse-colours.md) | Nine new tiles, a marker part for a third colour, inverse colours |
| [0014](0014-kobra-s1-thick-internal-bridges.md) | Kobra S1: thick internal bridges over the sparse infill |
| [0015](0015-kobra-s1-five-top-shell-layers.md) | Kobra S1: five top shell layers |
| [0016](0016-border-piece.md) | Border piece: half a tile, one colour, sloping outer edge |
| [0017](0017-corner-piece.md) | Corner piece: a quarter tile that joins two borders |
| [0018](0018-blank-tile.md) | Blank tile without a line |
