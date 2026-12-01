#!/usr/bin/env bash
# Export all tiles with the OpenSCAD CLI.
#
#   scripts/export.sh [-o OUTDIR] [--no-png] [pattern ...]
#
# Per pattern: OUTDIR/<name>/<name>_base.stl, <name>_line.stl, <name>.png,
# and <name>_marker.stl for patterns with marker fields (e.g. crossing_marker)
# plus OUTDIR/overview.png. Default OUTDIR is out/ (not tracked by git).
# Extra OpenSCAD parameters can be passed via OPENSCAD_ARGS, e.g.
#   OPENSCAD_ARGS="-D tab_grow=0.1" scripts/export.sh
#   OPENSCAD_ARGS="-D line_inlay_layers=0 -D line_raised_layers=2" scripts/export.sh   (line on top)
# Set OPENSCAD to the binary if it is not on PATH.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCAD="$ROOT/scad/line_follower_tile.scad"
OUT="$ROOT/out"
PNG=1
PATTERNS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    -o) OUT="$2"; shift 2 ;;
    --no-png) PNG=0; shift ;;
    -h|--help) sed -n '2,13p' "$0"; exit 0 ;;
    *) PATTERNS+=("$1"); shift ;;
  esac
done

if [[ -z "${OPENSCAD:-}" ]]; then
  if command -v openscad >/dev/null; then OPENSCAD=openscad
  elif [[ -x /Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD ]]; then
    OPENSCAD=/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD
  else
    echo "OpenSCAD not found. macOS: brew install --cask openscad" >&2; exit 1
  fi
fi

BACKEND=()
if "$OPENSCAD" --help 2>&1 | grep -q -- "--backend"; then BACKEND=(--backend Manifold); fi
# PNG export needs a display on Linux; use xvfb-run when there is none.
PNGRUN=()
if [[ "$(uname)" == "Linux" && -z "${DISPLAY:-}" ]] && command -v xvfb-run >/dev/null; then
  PNGRUN=(xvfb-run -a)
fi
CAM=(--projection=ortho --camera=0,0,0,0,0,0,0 --viewall --autocenter --colorscheme=Tomorrow)
EXTRA=(${OPENSCAD_ARGS:-})

if [[ ${#PATTERNS[@]} -eq 0 ]]; then
  tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
  "$OPENSCAD" -D 'part="list"' -o "$tmp/list.echo" "$SCAD" 2>/dev/null
  while read -r name; do PATTERNS+=("$name"); done < <(sed -n 's/^ECHO: "PATTERN \([a-z0-9_]*\) |.*/\1/p' "$tmp/list.echo")
fi

echo "OpenSCAD: $("$OPENSCAD" --version 2>&1 | head -1)  ${BACKEND[*]:-}  ${EXTRA[*]:-}  out=$OUT"
start=$(date +%s)
mkdir -p "$OUT"
for name in "${PATTERNS[@]}"; do
  d="$OUT/$name"; mkdir -p "$d"
  common=(${BACKEND[@]+"${BACKEND[@]}"} -D "pattern=\"$name\"" ${EXTRA[@]+"${EXTRA[@]}"})
  parts=(base line)
  "$OPENSCAD" "${common[@]}" -D 'part="has_marker"' -o "$d/${name}_has_marker.echo" "$SCAD" 2>/dev/null
  if grep -q "HAS_MARKER true" "$d/${name}_has_marker.echo"; then parts+=(marker); fi
  rm -f "$d/${name}_has_marker.echo"
  for part in "${parts[@]}"; do
    "$OPENSCAD" "${common[@]}" -D "part=\"$part\"" --export-format=binstl \
      -o "$d/${name}_${part}.stl" "$SCAD" 2>"$d/${name}_${part}.log" \
      || { cat "$d/${name}_${part}.log" >&2; exit 1; }
  done
  "$OPENSCAD" "${common[@]}" -D 'part="centreline"' -o "$d/${name}_centreline.echo" "$SCAD" 2>/dev/null
  if [[ $PNG -eq 1 ]]; then
    ${PNGRUN[@]+"${PNGRUN[@]}"} "$OPENSCAD" "${common[@]}" -D 'part="both"' "${CAM[@]}" --imgsize=800,800 \
      -o "$d/$name.png" "$SCAD" 2>/dev/null
  fi
  grep -h "WARNING" "$d"/*.log || true
  echo "  $name"
done
if [[ $PNG -eq 1 ]]; then
  ${PNGRUN[@]+"${PNGRUN[@]}"} "$OPENSCAD" ${BACKEND[@]+"${BACKEND[@]}"} "${CAM[@]}" --imgsize=1600,2800 \
    -o "$OUT/overview.png" "$ROOT/scad/overview.scad" 2>/dev/null
fi
echo "Exported ${#PATTERNS[@]} tiles in $(( $(date +%s) - start )) s"
