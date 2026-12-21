#!/usr/bin/env bash
# Switch the testbed to RAN control: slice-quota gNB + matching UEs in their 3GPP slices + nearRT-RIC + xApp.
# DRY-RUN by default (prints every command). Needs the user's explicit go-ahead to run with --apply.
#   deploy_ran.sh [--apply]
# Inputs: ue_slices.yaml -> gen_ran_configs.py -> gen/. Images: build_images.sh.
# Order matters (FlexRIC 2.0.0 nearRT-RIC can segfault on indications for unknown subscriptions; a parallel
# UE attach once stalled in AMF authentication): UEs+gNB down -> SMF config -> RIC -> gNB -> UEs one by one -> xApp.
set -euo pipefail
APPLY="${1:-}"
RAN="$(cd "$(dirname "$0")" && pwd)"; TB="$(cd "${TESTBED_DIR:-$RAN/..}" && pwd)"
C="docker compose -f $TB/docker-compose.yaml -f $RAN/gen/docker-compose.ran.override.yaml"
run() { echo "+ $*"; [[ "$APPLY" == "--apply" ]] && eval "$@" || true; }
[[ "$APPLY" == "--apply" ]] || echo "### DRY RUN: nothing is executed. Re-run with --apply after review. ###"
python3 -I "$RAN/gen_ran_configs.py" --testbed "$TB"
run "docker image inspect oai-gnb:e2-slicequota oai-nr-ue:e2-slicequota >/dev/null"
run "! pgrep -f 'campaign.py|run_scenario.sh' >/dev/null || { echo 'an experiment is running: abort'; exit 1; }"
run "mkdir -p $RAN/backup && cp -p $TB/mini_nonrf_config.yaml $RAN/backup/mini_nonrf_config.yaml.orig"
run "docker compose -f $TB/docker-compose.yaml config > $RAN/backup/compose_resolved_before.yaml"
echo "--- CN config change (review):"; cat "$RAN/gen/cn_config.diff" | grep -v -i pass || true
run "$C stop oai-nr-ue oai-nr-ue2 oai-nr-ue3 oai-nr-ue7 oai-gnb"
run "cp $RAN/gen/cn_config.ran.yaml $TB/mini_nonrf_config.yaml"
run "$C restart oai-smf"
run "$C up -d --no-deps nearRT-RIC"
run "sleep 3"
run "$C up -d --no-deps --force-recreate oai-gnb"
run "for i in \$(seq 1 60); do docker logs rfsim5g-oai-gnb 2>&1 | grep -q 'E2 SETUP RESPONSE rx' && break; sleep 1; done"
for ue in oai-nr-ue oai-nr-ue2 oai-nr-ue3 oai-nr-ue7; do
  run "$C up -d --no-deps --force-recreate $ue"
  run "for i in \$(seq 1 60); do docker exec rfsim5g-${ue} ip -br addr show oaitun_ue1 2>/dev/null | grep -q 12.1. && break; sleep 2; done"
done
run "$C up -d --no-deps slice-ctrl"
run "docker logs rfsim5g-oai-gnb 2>&1 | grep -E 'E2 SETUP RESPONSE|NGSetupResponse'"
run "for u in rfsim5g-oai-nr-ue rfsim5g-oai-nr-ue2 rfsim5g-oai-nr-ue7; do docker exec \$u ip -br addr show oaitun_ue1; done"
run "python3 -I $RAN/ran_ctl.py ping && python3 -I $RAN/ran_ctl.py get"
echo "Then: point the harness at gen/services_ran.json (UE addresses now from the slice pools) and run testbed_ready.sh."
