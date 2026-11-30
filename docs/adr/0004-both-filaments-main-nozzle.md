# 0004 Both filaments on the main nozzle

Status: Accepted (2026-11-30), decision of the owner

## Context
The Bambu Lab X2D has two nozzles. Printing the line with the second (auxiliary) nozzle
would avoid purging at the colour change. Putting both filaments on the main nozzle
(both fed from the AMS) causes a purge at each change.

## Decision
Both filaments are printed with the main nozzle. In Bambu Studio this is set with the
filament grouping "Custom Mode" (docs/printing.md).

## Consequences
- Purge waste and time at every colour change. With the raised line (ADR 0003) that is
  one change per tile.
- No nozzle offset calibration issues between white and black; the auxiliary nozzle
  stays free.
