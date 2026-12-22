#!/usr/bin/env bash
# Runs the R4 campaign to completion: on a stop (health failure, 3 failed cells, crash) it restarts the RAN
# control plane in the safe order (restart_ran_control.sh: never the xApp alone), repairs the testbed and
# resumes (campaign_r4.py skips cells already recorded as ok). Gives up after 12 restarts.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; TB="${TESTBED_DIR:-$(cd "$HERE/.." && pwd)}"
IT=$TB/industrial_traffic
OUT=${R4_OUT:-$IT/results_r4}
LOG=$OUT.log
export PROFILES_JSON=$IT/profiles_ran_slices.json
cd "$IT"
for attempt in $(seq 0 12); do
  echo "=== $(date '+%F %T') run attempt $attempt" >> "$LOG"
  python3 campaign_r4.py campaign_r4.json "$OUT" >> "$LOG" 2>&1
  rc=$?
  done_ok=$(python3 -c "import csv;print(sum(r['status']=='ok' for r in csv.DictReader(open('$OUT/results.csv'))))" 2>/dev/null || echo 0)
  echo "=== $(date '+%F %T') campaign exit rc=$rc ok_cells=$done_ok" >> "$LOG"
  [ "$done_ok" -ge 1440 ] && { echo "=== R4 COMPLETE" >> "$LOG"; exit 0; }
  echo "=== $(date '+%F %T') restarting RAN control plane" >> "$LOG"
  RAN_UES="oai-nr-ue oai-nr-ue2 oai-nr-ue7" timeout 900 bash "$TB/ran/restart_ran_control.sh" >> "$LOG" 2>&1
  timeout 900 ./testbed_ready.sh --repair >> "$LOG" 2>&1
  python3 -I "$TB/ran/ran_ctl.py" get >> "$LOG" 2>&1
  sleep 10
done
echo "=== R4 GAVE UP after 12 restarts" >> "$LOG"
exit 1
