# 0004 Both filaments on the main nozzle

Status: Accepted (2026-11-30), decision of the owner

## Context
The Bambu Lab X2D has two nozzles. Printing the line with the second (auxiliary) nozzle
would avoid purging at the colour change. Putting both filaments on the main nozzle
(both fed from the AMS) causes a purge at each change.

## Decision
Both filaments are printed with the main nozzle. Since ADR 0010 the tile 3MFs set this
themselves (filament map mode "Manual", both filaments on extruder 1). For the STL
fallback it is set by hand with the filament grouping "Custom Mode" (docs/printing.md).

## Consequences
- Purge waste and time at every colour change. With the half-inlaid line (ADR 0011,
  before: the raised line, ADR 0003) that is one change per tile.
- No nozzle offset calibration issues between white and black; the auxiliary nozzle
  stays free.
- No prime tower is needed: the purge goes to the waste chute (ADR 0010).
