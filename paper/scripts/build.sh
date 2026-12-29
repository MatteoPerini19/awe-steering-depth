#!/bin/bash
# bash scripts/build.sh builds the official article with its supplement, the
# double-spaced manuscript and the standalone Supplementary Materials.
# Pass any combination of the three base names to select outputs.
set -euo pipefail
cd "$(dirname "$0")/.."
HERE=$PWD
export PATH="/Library/TeX/texbin:$PATH"
if [[ $# -eq 0 ]]; then
  set -- awe_depth awe_depth_manuscript awe_depth_supplement
fi
official=no
manuscript=no
for name in "$@"; do
  case "$name" in
    awe_depth) official=yes ;;
    awe_depth_manuscript) manuscript=yes ;;
    awe_depth_supplement) ;; # Both layouts need its labels.
    *) echo "Unknown PDF target: $name" >&2; exit 2 ;;
  esac
done

WORK=$(mktemp -d "${TMPDIR:-/tmp}/awe_depth_build.XXXXXX")
trap 'echo "Build files in $WORK" >&2' EXIT
cp ./*.tex references.bib "$WORK/"
cp -R generated figures "$WORK/"
cd "$WORK"

compile() {
  local doc=$1
  echo "Building $doc.pdf"
  if ! latexmk -pdf -interaction=nonstopmode -halt-on-error -Werror "$doc.tex" > "build_$doc.log" 2>&1; then
    tail -40 "build_$doc.log" >&2
    exit 1
  fi
  grep -E "Warning|Overfull|undefined|Output written" "$doc.log" |
    grep -v -E "fvextra|parboxrestore|Font shape|microtype" || true
}

# Typeset Figure 1 once for both article layouts. The PNG is a preview only.
if [[ $official == yes || $manuscript == yes ]]; then
  (
    cd figures
    compile fig_design
    if command -v pdftoppm >/dev/null; then
      pdftoppm -r 220 -singlefile -png fig_design.pdf fig_design
    fi
  )
fi

# Always rebuild the single-column supplement before the article, even for
# 'build.sh awe_depth'. pdfpages reads the actual PDF and pax restores its links.
compile awe_depth_supplement
cp awe_depth_supplement.aux generated/
texlua "$HERE/scripts/supplement_links.lua"
mv awe_depth_supplement.pax generated/
if [[ $official == yes ]]; then compile awe_depth; fi
if [[ $manuscript == yes ]]; then compile awe_depth_manuscript; fi

# Publish only after every requested compilation succeeds.
if [[ $official == yes || $manuscript == yes ]]; then
  cp figures/fig_design.pdf "$HERE/figures/"
  if command -v pdftoppm >/dev/null; then cp figures/fig_design.png "$HERE/figures/"; fi
fi
cp generated/awe_depth_supplement.{aux,pax} "$HERE/generated/"
cp awe_depth_supplement.pdf "$HERE/"
if [[ $manuscript == yes ]]; then cp awe_depth_manuscript.pdf "$HERE/"; fi
if [[ $official == yes ]]; then cp awe_depth.pdf "$HERE/"; fi
