#!/usr/bin/env bash
# Recreate the directory layout that the analysis and figure scripts expect, pointing into data/.
# Run once from the repository root:  bash setup_paths.sh
set -euo pipefail
cd "$(dirname "$0")"
IT=ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic
QV=ci-scripts/yaml_files/5g_rfsimulator/automation
mkdir -p "$IT" "$QV"
# current campaigns (healthy start)
ln -sfn ../../../../data/r4              "$IT/results_r4_2026-12-22"
ln -sfn ../../../../data/r5              "$IT/results_r5_2026-12-22"
# earlier campaigns (first version of the article; see data/earlier_campaigns/README.md)
ln -sfn ../../../../data/earlier_campaigns/r3_ran      "$IT/results_r3_ran_2026-12-13"
ln -sfn ../../../../data/earlier_campaigns/r3_ran_grid "$IT/results_r3_ran_grid_2026-12-11"
ln -sfn ../../../../data/earlier_campaigns/r2_n6       "$IT/results_campaign_r2_3gpp"
ln -sfn ../../../../data/baseline_3gpp   "$IT/results_baseline_3gpp"
ln -sfn ../../../../data/qos_validation  "$QV/qos_validation"
# testbed harness scripts (the TG-CCS predictor imports industrial_traffic/model.py)
for f in testbed/industrial_traffic/*; do ln -sfn "../../../../$f" "$IT/$(basename "$f")"; done
if [ ! -d data/earlier_campaigns/closed_loop_r3 ]; then tar -xJf data/earlier_campaigns/closed_loop_r3.tar.xz -C data/earlier_campaigns; fi
ln -sfn ../data/earlier_campaigns/closed_loop_r3 tgccs/results_closed_loop_r3
# R4 closed loop: per-run results are in data/closed_loop_r4; the archive adds the raw arrival logs
if [ ! -d tgccs/results_closed_loop_r4 ] && [ -f data/closed_loop_r4.tar.xz ]; then tar -xJf data/closed_loop_r4.tar.xz -C tgccs; fi
echo "layout ready"
