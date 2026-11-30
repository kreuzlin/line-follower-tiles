# 0005 Default fit exactly like the original (tab_grow = 0)

Status: Accepted (2026-11-30)

## Context
The original tiles have 0.1 units = 0.48 mm play between neighbouring tiles. A tighter
fit may hold better but would no longer match tiles already printed from the original
STLs.

## Decision
`tab_grow = 0` by default, reproducing the original connectors exactly. The parameter
(mm, + = tighter, − = looser) allows adjusting the fit for a specific printer.

## Consequences
- New tiles fit tiles printed from the original files.
- Whether 0.48 mm is a good fit in practice is tested in [#5](https://github.com/kreuzlin/line-follower-tiles/issues/5).
- `check_tiles.py` checks the fit (no overlap, 0.48 mm play) in all four rotations.
