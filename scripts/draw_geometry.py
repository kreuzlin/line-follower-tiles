#!/usr/bin/env python3
"""Draw docs/img/connectors.png: dimensioned sketch of the north edge connectors
(tile units). Uses the independent spec outline from check_tiles.py."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely import affinity

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_tiles import spec_outline, SCALE_XY  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
o = affinity.scale(spec_outline(), 1 / SCALE_XY, 1 / SCALE_XY, origin=(0, 0))

fig, axes = plt.subplots(1, 2, figsize=(14, 5.6), gridspec_kw=dict(width_ratios=[1, 2.3]))
for ax in axes:
    for g in getattr(o, "geoms", [o]):
        x, y = g.exterior.xy
        ax.fill(x, y, color="#eee", ec="#444", lw=1)
    ax.set_aspect("equal")

ax = axes[0]
ax.set_title("Tile (units, 1 unit = 4.8 mm)")
ax.fill([-20, 20, 20, -20], [-3, -3, 3, 3], color="#222")
for n, (px, py) in {"N": (0, 20), "E": (20, 0), "S": (0, -20), "W": (-20, 0)}.items():
    ax.plot(px, py, "o", color="tab:red")
    ax.annotate(n, (px, py), (px * 1.18, py * 1.18), ha="center", va="center", color="tab:red")
ax.annotate("body ±19.95, corner r 0.5", (-19.95, -19.95), (-12, -27), ha="center", fontsize=8,
            arrowprops=dict(arrowstyle="->"))
ax.annotate("line width 6", (0, 3), (0, 10), ha="center", fontsize=8, arrowprops=dict(arrowstyle="->"))
ax.set_xlim(-27, 27); ax.set_ylim(-29, 27); ax.axis("off")

ax = axes[1]
ax.set_title("North edge connectors (other edges: rotations by 90/180/270 deg)")
ax.set_xlim(-16, 16); ax.set_ylim(15.5, 24.5)
ax.grid(True, lw=0.3)
ax.axhline(19.95, color="tab:blue", lw=0.6, ls="--"); ax.text(-15.8, 19.65, "body edge y = 19.95", fontsize=7, color="tab:blue")
ax.axhline(20, color="tab:green", lw=0.6, ls=":"); ax.text(-15.8, 20.1, "grid line y = 20", fontsize=7, color="tab:green")
notes = [
    ((-10, 20.3), "tab neck\nx -12.4..-7.6\ny 19.45..21.21"),
    ((-10, 22.0), "tab head: stadium\n(-13.05, 22)-(-6.95, 22), r 0.8"),
    ((10, 19.7), "slot neck\nx 7.5..12.5\ny 18.99..20.45"),
    ((10, 18.0), "slot head: stadium\n(7, 18)-(13, 18), r 1.0"),
]
offs = [(-5.5, -3.4), (-5.5, 1.8), (5.5, 3.0), (5.5, -1.9)]
for (p, t), (dx, dy) in zip(notes, offs):
    ax.plot(*p, ".", color="tab:red")
    ax.annotate(t, p, (p[0] + dx, p[1] + dy), fontsize=8, ha="center",
                arrowprops=dict(arrowstyle="->", lw=0.7), bbox=dict(fc="white", ec="#aaa", lw=0.5))
for x, y in [(-13.05, 22), (-6.95, 22), (7, 18), (13, 18)]:
    ax.plot(x, y, "+", color="tab:red")
fig.tight_layout()
out = ROOT / "docs" / "img" / "connectors.png"
fig.savefig(out, dpi=120)
print(out)
