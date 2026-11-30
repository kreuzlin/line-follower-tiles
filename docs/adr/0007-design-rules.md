# 0007 Design rules for line patterns

Status: Accepted (2026-11-30)

## Context
Tiles must combine freely, robots must be able to follow the line, and the line must not
run into the puzzle connectors.

## Decision
1. **Ports:** the line leaves the tile only at the edge centres N/E/S/W, at a right
   angle, 6 units wide.
2. **Minimum centreline radius 4.5 units (21.6 mm).** The inner edge then has a radius
   of 1.5 units (7.2 mm). Sharp corners are allowed only when intended (`T` command,
   `sharp = true`).
3. **Clearance:** outside the port windows (edge centre ± 6 units) the line edge stays at
   least 3 units from the grid edge; the slots reach 3 units into the tile.

The rules are documented in docs/new-pattern.md and checked by `check_tiles.py`.
A sine wave with **two full periods** across the tile was rejected: its radius drops
below 5 mm at the crests, which makes the inner line edge pointed. The `s_curve`
pattern uses one period with a sin(πu) envelope (min. radius 4.71 units).

## Consequences
- All 17 patterns pass. `wave` and `meander` sit at the limits (radius 4.5 and 5).
- The clearance rule was first implemented as "line within ±3 of the port axis near the
  edge"; that rejected `s_curve` and `wave`, which start to bend 2 units from the
  edge but far from any connector. The rule now uses the port window, which matches its
  purpose (keep away from tabs and slots).
