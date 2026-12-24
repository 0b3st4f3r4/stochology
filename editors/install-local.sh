#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_FONTS="${SCRIPT_DIR}/fonts/dist"
DEST_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/fonts/stochology"

if [ ! -d "${SRC_FONTS}" ]; then
  echo "ERROR: font build directory missing: ${SRC_FONTS}" >&2
  exit 1
fi

mkdir -p "${DEST_DIR}"
rm -f "${DEST_DIR}"/Stokhos*.ttf "${DEST_DIR}"/SkoposStochs*.ttf "${DEST_DIR}"/TelosStochs*.ttf
cp -f "${SRC_FONTS}"/*.ttf "${DEST_DIR}/"
fc-cache -f "${DEST_DIR}"

echo "Installed $(ls -1 "${DEST_DIR}"/*.ttf | wc -l) fonts into ${DEST_DIR}:"
fc-list : family style weight file | grep -iE "Skopos Stochs|Telos Stochs" | sort
echo ""
echo "Next step for Zed:"
echo "  1. Open Command Palette -> 'zed: install dev extension'"
echo "  2. Select: ${SCRIPT_DIR}/zed"
