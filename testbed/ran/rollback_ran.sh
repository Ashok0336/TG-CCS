#!/usr/bin/env bash
# Return the testbed to the stock images (oai-gnb/oai-nr-ue :develop), no RIC/xApp, original CN config.
# DRY-RUN by default.   rollback_ran.sh [--apply]
set -euo pipefail
APPLY="${1:-}"
RAN="$(cd "$(dirname "$0")" && pwd)"; TB="$(cd "${TESTBED_DIR:-$RAN/..}" && pwd)"
C0="docker compose -f $TB/docker-compose.yaml"
C="docker compose -f $TB/docker-compose.yaml -f $RAN/gen/docker-compose.ran.override.yaml"
run() { echo "+ $*"; [[ "$APPLY" == "--apply" ]] && eval "$@" || true; }
[[ "$APPLY" == "--apply" ]] || echo "### DRY RUN: nothing is executed. Re-run with --apply after review. ###"
run "test -f $RAN/backup/mini_nonrf_config.yaml.orig"
run "$C stop slice-ctrl oai-nr-ue oai-nr-ue2 oai-nr-ue3 oai-nr-ue7 oai-gnb nearRT-RIC"
run "docker container rm rfsim5g-slice-ctrl rfsim5g-nearrt-ric"
run "cp -p $RAN/backup/mini_nonrf_config.yaml.orig $TB/mini_nonrf_config.yaml"
run "$C0 restart oai-smf"
run "$C0 up -d --no-deps --force-recreate oai-gnb"
run "sleep 5"
for ue in oai-nr-ue oai-nr-ue2 oai-nr-ue3 oai-nr-ue7; do
  run "$C0 up -d --no-deps --force-recreate $ue"
  run "for i in \$(seq 1 60); do docker exec rfsim5g-${ue} ip -br addr show oaitun_ue1 2>/dev/null | grep -q 12.1. && break; sleep 2; done"
done
echo "Then run testbed_ready.sh."
