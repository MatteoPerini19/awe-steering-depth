#!/bin/bash
# Build awe_steering.pdf (the article) and awe_steering_supplement.pdf (the Supplementary Materials). LaTeX's auxiliary
# files stay out of the source folder: the sources are copied to a temporary directory, latexmk runs there, and only the two PDFs
# are copied back. Each document reads the other's .aux file (the article cites the supplementary tables S1, S2, ...; the
# supplement cites the article's Table 1), so the order is: supplement, article, supplement again.
# Usage, from the paper's folder:  bash scripts/build.sh
set -euo pipefail
cd "$(dirname "$0")/.."
HERE=$(pwd)
export PATH="/Library/TeX/texbin:$PATH"
WORK=$(mktemp -d "${TMPDIR:-/tmp}/awe_steering_build.XXXXXX")
cp awe_steering.tex awe_steering_supplement.tex method_full.tex references.bib "$WORK/"
cp -R generated figures "$WORK/"
cd "$WORK"
n=0
for doc in awe_steering_supplement awe_steering awe_steering_supplement; do
  n=$((n + 1))
  force=""; [ "$n" -eq 3 ] && force="-g"
  latexmk -pdf $force -interaction=nonstopmode -halt-on-error "$doc.tex" > "build_${n}_$doc.log" 2>&1 || { tail -40 "build_${n}_$doc.log"; echo "build of $doc failed; files in $WORK"; exit 1; }
  cp "$doc.pdf" "$HERE/$doc.pdf"
done
for doc in awe_steering awe_steering_supplement; do
  grep -E "Warning|Overfull|undefined" "$doc.log" | grep -v -E "fvextra|parboxrestore" | sort | uniq -c | sort -rn | head -20 || true
done
echo "built: $HERE/awe_steering.pdf and awe_steering_supplement.pdf  (auxiliary files in $WORK)"
