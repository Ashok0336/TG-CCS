#!/usr/bin/env bash
# Recreate the directory layout that the analysis and figure scripts expect, pointing into data/.
# Run once from the repository root:  bash setup_paths.sh
set -euo pipefail
cd "$(dirname "$0")"
IT=ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic
QV=ci-scripts/yaml_files/5g_rfsimulator/automation
mkdir -p "$IT" "$QV"
ln -sfn ../../../../data/r3_ran          "$IT/results_r3_ran_2026-12-13"
ln -sfn ../../../../data/r3_ran_grid     "$IT/results_r3_ran_grid_2026-12-11"
ln -sfn ../../../../data/r2_n6           "$IT/results_campaign_r2_3gpp"
ln -sfn ../../../../data/baseline_3gpp   "$IT/results_baseline_3gpp"
ln -sfn ../../../../data/qos_validation  "$QV/qos_validation"
# testbed harness scripts (the TG-CCS predictor imports industrial_traffic/model.py)
for f in testbed/industrial_traffic/*; do ln -sfn "../../../../$f" "$IT/$(basename "$f")"; done
if [ ! -d data/closed_loop_r3 ]; then tar -xJf data/closed_loop_r3.tar.xz -C data; fi
ln -sfn ../data/closed_loop_r3 tgccs/results_closed_loop_r3
echo "layout ready"
