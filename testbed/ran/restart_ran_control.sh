#!/usr/bin/env bash
# Restart the RAN control plane in the only order FlexRIC 2.0.0 recovers from:
#   xApp -> UEs -> gNB -> nearRT-RIC down;  RIC -> gNB (wait E2 setup) -> UEs one by one -> xApp up.
# A RIC-only restart does NOT recover (the gNB's E2 agent does not re-register), and a RIC that still has
# subscriptions of a vanished xApp keeps failing SCTP sends and stalls new subscriptions/controls.
# Use when `ran_ctl.py health` fails (e.g. between campaign cells).
#   RAN_COMPOSE="docker compose -f <testbed>/docker-compose.yaml -f <ran>/gen/docker-compose.ran.override.yaml" \
#   TESTBED_PREFIX=rfsim5g- restart_ran_control.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; TB="$(cd "${TESTBED_DIR:-$HERE/..}" && pwd)"
C="${RAN_COMPOSE:-docker compose -f $TB/docker-compose.yaml -f $HERE/gen/docker-compose.ran.override.yaml}"
P="${TESTBED_PREFIX:-rfsim5g-}"
UES="${RAN_UES:-oai-nr-ue oai-nr-ue2 oai-nr-ue7}"
XAPP="${TGCCS_RAN_XAPP:-192.168.71.171:7000}"
$C stop slice-ctrl $UES oai-gnb nearRT-RIC
$C up -d --no-deps --force-recreate nearRT-RIC; sleep 3
$C up -d --no-deps --force-recreate oai-gnb
for i in $(seq 1 90); do docker logs "${P}oai-gnb" 2>&1 | grep -q "E2 SETUP RESPONSE rx" && break; sleep 1; done
docker logs "${P}oai-gnb" 2>&1 | grep -q "E2 SETUP RESPONSE rx" || { echo "gNB E2 setup failed"; exit 1; }
for ue in $UES; do
  $C up -d --no-deps --force-recreate "$ue"
  for i in $(seq 1 60); do docker exec "${P}$ue" ip -br addr show oaitun_ue1 2>/dev/null | grep -q "12\.1\." && break; sleep 2; done
  echo "$ue: $(docker exec "${P}$ue" ip -br addr show oaitun_ue1 2>/dev/null | awk '{print $3}')"
done
$C up -d --no-deps --force-recreate slice-ctrl
for i in $(seq 1 30); do python3 -I "$HERE/ran_ctl.py" --xapp "$XAPP" health >/dev/null 2>&1 && break; sleep 1; done
python3 -I "$HERE/ran_ctl.py" --xapp "$XAPP" health
echo "RAN control plane restarted; re-deploy the experiment code into the new UEs: testbed_ready.sh --repair"
