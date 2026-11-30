# 0002 Line as a separate body instead of the 0.013 mm step

Status: Accepted (2026-11-30)

## Context
The original STLs mark the line with a 0.013 mm deep step in the top surface, so that
the slicer's automatic colour painting can find it. That depends on a slicer feature,
on manual painting steps and on a step far below the layer height.

## Decision
The line is its own solid ("line" part), exported as `<name>_line.stl` and as a second
part of the same object in the 3MF, assigned to filament 2. The plate is the "base" part
on filament 1.

## Consequences
- No painting in the slicer; colours are fixed by the file.
- Two STLs per tile (or one 3MF); the user must load them as one object with two parts
  if the 3MF does not work ([#1](https://github.com/kreuzlin/line-follower-tiles/issues/1)).
- The line shape is exact (28.8 mm wide), independent of slicer painting resolution.
