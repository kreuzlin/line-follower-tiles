# 0003 Raised line in 2 layers (0.4 mm) instead of a flush inlay

Status: Superseded by [ADR 0011](0011-line-half-inlaid.md) (2026-11-30). Was: Accepted (2026-11-30).

The raised line is still available as `line_inlay_layers = 0`, `line_raised_layers = 2`;
`line_mode` and `line_layers` no longer exist.

## Context
The first Python version sank the line 0.6 mm into the plate (flush inlay). Then every
layer that contains the line contains both colours: one colour change per line layer
(3 for 0.6 mm), each with purge waste and time.

## Decision
Default `line_mode = "raised"`: the plate is printed completely in white (3.8 mm since ADR 0009, originally 3.9 mm), then
the line on top in `line_layers = 2` layers of `layer_height = 0.2` mm (0.4 mm). The
inlay mode stays available (`line_mode = "inlay"`).

## Consequences
- One colour change per tile; faster print, less purge.
- The line stands 0.4 mm proud (electrical tape: about 0.15 mm). This may disturb fast
  robots ([#2](https://github.com/kreuzlin/line-follower-tiles/issues/2)).
- Whether one black layer would cover enough (0.2 mm step) is open ([#3](https://github.com/kreuzlin/line-follower-tiles/issues/3)).
- The line height must be a multiple of the layer height; the model expresses it in
  layers.
