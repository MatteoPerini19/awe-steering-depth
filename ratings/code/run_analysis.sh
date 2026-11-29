#!/bin/bash
# The analysis of PLAN.md, sections 8 to 10. Usage, from this folder:  bash code/run_analysis.sh <rater> [<rater> ...]
# A rater whose results are in another folder is given as name=folder, e.g. qwen=../local_rater/judging.
# Requirement: every input is read in full, and the models are fitted in a local working folder. A file of a synced folder
# (such as iCloud Drive) can be cloud-only, and its first read empty: the Python steps read every file through read_full
# (code/analysis.py), and the R scripts run in a working folder made with mktemp. At the end the outputs replace those in
# analysis/. Two R processes at a time. If any step fails, the script stops before the report and lists the failed steps.
set -euo pipefail
cd "$(dirname "$0")/.."
HERE=$(pwd)
PY=${PY:-python3}
export PYTHONDONTWRITEBYTECODE=1
WORK=$(mktemp -d "${TMPDIR:-/tmp}/prereg_depth_analysis.XXXXXX")
export ANALYSIS_OUT="$WORK"
FAILED="$WORK.failed"
: > "$FAILED"
echo "$(date +%H:%M:%S) working folder $WORK"
cp code/mixed_models.R code/multistart.R code/sensitivity.R code/lrt_linear.R code/ordinal_models.R "$WORK/"
$PY code/analysis.py admission --raters "$@"
$PY code/analysis.py export --raters "$@"
cd "$WORK"
OUTS="depth r1 P C2 D I"
CASES=""
for L in qwen3_4b smollm3_3b; do for P in "awe baseline" "joy baseline" "amusement baseline" "curiosity baseline" "random baseline" "awe joy" "awe amusement" "awe curiosity" "awe random"; do CASES="$CASES $L $P"; done; done
# two jobs at a time; a job that fails is listed in $FAILED
run2() { local i=0; for job in "$@"; do { bash -c "$job" || echo "$job" >> "$FAILED"; } & i=$((i + 1)); if [ $((i % 2)) -eq 0 ]; then wait; fi; done; wait; }
JOBS=()
for o in $OUTS; do JOBS+=("Rscript mixed_models.R long_${o}_panel.csv mixed_${o}_panel > mixed_${o}_panel_output.txt 2>&1"); done
run2 "${JOBS[@]}"; echo "$(date +%H:%M:%S) mixed models done"
JOBS=()
for o in $OUTS; do JOBS+=("Rscript multistart.R long_${o}_panel.csv $CASES > multistart_${o}_panel.txt 2>&1"); done
run2 "${JOBS[@]}"; echo "$(date +%H:%M:%S) multistart done"
JOBS=("Rscript mixed_models.R long_depth_complete_messages.csv mixed_depth_complete > mixed_depth_complete_output.txt 2>&1")
for f in long_depth_without_*.csv; do t=${f#long_depth_}; t=${t%.csv}; JOBS+=("Rscript mixed_models.R $f mixed_depth_${t} > mixed_depth_${t}_output.txt 2>&1"); done
JOBS+=("Rscript sensitivity.R long_depth_panel.csv long_depth_family.csv sensitivity_fixed.csv > sensitivity_fixed_output.txt 2>&1")
JOBS+=("Rscript lrt_linear.R long_r1_panel.csv lrt_linear_r1.csv > lrt_linear_r1_output.txt 2>&1")
run2 "${JOBS[@]}"; echo "$(date +%H:%M:%S) sensitivity and likelihood-ratio tests done"
Rscript ordinal_models.R long_r1_panel.csv ordinal_r1_panel 2 tests > ordinal_r1_panel_output.txt 2>&1 || echo "ordinal_models.R long_r1_panel.csv ordinal_r1_panel 2 tests" >> "$FAILED"
echo "$(date +%H:%M:%S) ordinal model done"
cd "$HERE"
$PY code/analysis.py profiles --raters "$@"
if [ -s "$FAILED" ]; then
  echo "$(date +%H:%M:%S) steps that failed (outputs in $WORK); no report written:"; cat "$FAILED"; exit 1
fi
$PY code/analysis.py summaries --raters "$@"
$PY code/analysis.py report --raters "$@"
rm -f "$WORK"/*.R "$FAILED"
mkdir -p analysis
rm -f analysis/*
cp -p "$WORK"/* analysis/
echo "$(date +%H:%M:%S) analysis done; outputs copied from $WORK to analysis/"
