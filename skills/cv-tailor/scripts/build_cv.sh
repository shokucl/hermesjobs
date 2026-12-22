#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo "Usage: $0 <input.typ> <output.pdf>" >&2
  exit 1
fi

IN="$1"
OUT="$2"

# Resolve Typst binary (explicit override, Docker persistent path, HERMES_HOME, user local bin, or PATH)
if [ -n "${TYPST_BIN:-}" ] && [ -x "$TYPST_BIN" ]; then
  TYPST="$TYPST_BIN"
elif [ -x "/opt/data/.local/bin/typst" ]; then
  TYPST="/opt/data/.local/bin/typst"
elif [ -n "${HERMES_HOME:-}" ] && [ -x "$HERMES_HOME/.local/bin/typst" ]; then
  TYPST="$HERMES_HOME/.local/bin/typst"
elif [ -x "$HOME/.local/bin/typst" ]; then
  TYPST="$HOME/.local/bin/typst"
elif command -v typst >/dev/null 2>&1; then
  TYPST="$(command -v typst)"
else
  echo "ERROR: typst binary not found. Run scripts/install_typst.sh first." >&2
  exit 127
fi

mkdir -p "$(dirname "$OUT")"

# Compile final PDF
"$TYPST" compile "$IN" "$OUT"

# Count pages using lightweight 36-PPI rasterization (zero external PDF tools required)
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
"$TYPST" compile --format png --ppi 36 "$IN" "$TMP/p-{p}.png"
PAGES="$(find "$TMP" -maxdepth 1 -name 'p-*.png' | wc -l | tr -d ' ')"

echo "PDF_OK: $OUT ($PAGES page(s))"
if [ "$PAGES" -gt 1 ]; then
  echo "WARNING_OVERFLOW: $PAGES pages. Trim content and recompile to fit 1 page." >&2
  exit 2
fi
