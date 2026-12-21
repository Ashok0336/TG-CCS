#!/usr/bin/env bash
# End-to-end testbed readiness check for the journal experiments (runs on the host).
#   testbed_ready.sh            check only; exit 0 = READY, 1 = NOT READY
#   testbed_ready.sh --repair   also apply the known safe repairs, then re-check
# Known safe repairs (all reversible, no rebuilds, no container restarts):
#   - experiment code deployed into the containers (gen.py, sink.py, telem_capture.py); python3 installed in the
#     UPF / Ext-DN if missing (their images ship without it; needed by the taps and the sink)
#   - TX checksum offload off on UPF n6ovs0 and Ext-DN dn0
#   - missing slice queue rules -> restart the existing ONOS slice bundle (install-slice-flows.sh)
#   - leftover head-drop leaf on the telemetry class -> removed
#   - N6 QoS profile -> baseline (parent 120 Mbit/s; q1 50-100, q2 10-20, q3 1-5 Mbit/s)
# It never changes the datapath, never restarts containers and never touches the 5G core config.
set -uo pipefail
REPAIR=0; [[ "${1:-}" == "--repair" ]] && REPAIR=1
TESTBED="${TESTBED_DIR:?set TESTBED_DIR to the 5g_rfsimulator directory of the OAI checkout}"
HERE="$(cd "$(dirname "$0")" && pwd)"
eval "$(python3 "$HERE/testbed_env.py" sh)"   # PFX OVS ONOS DST EDN UPF UES CONTAINERS (env-overridable)
FAIL=0
ok()   { printf "  [ OK ] %s\n" "$1"; }
bad()  { printf "  [FAIL] %s\n" "$1"; FAIL=1; }
warn() { printf "  [WARN] %s\n" "$1"; }

repair() {
  echo "== repair"
  for pair in "$UPF:n6ovs0" "$EDN:dn0"; do
    docker exec "${pair%%:*}" ethtool -K "${pair#*:}" tx off >/dev/null 2>&1 && echo "  offload off on ${pair}"
  done
  if [[ "$(docker exec "$OVS" ovs-ofctl -O OpenFlow13 dump-flows br-n6 2>/dev/null | grep -c set_queue)" -lt 3 ]]; then
    (cd "$TESTBED" && timeout 180 bash install-slice-flows.sh >/dev/null 2>&1) && echo "  slice rules reinstalled" || echo "  slice rule repair FAILED"
  fi
  docker exec "$OVS" tc qdisc del dev v-edn-host parent 1:4 >/dev/null 2>&1 && echo "  removed leftover head-drop leaf"
  (cd "$HERE" && python3 -c "import campaign; campaign.restore_baseline()") && echo "  baseline N6 profile restored"
}

check() {
  FAIL=0
  echo "== containers"
  for c in "${CONTAINERS[@]}"; do
    st="$(docker inspect -f '{{.State.Status}}' "$c" 2>/dev/null)"
    [[ "$st" == running ]] && ok "$c running" || bad "$c is '${st:-missing}'"
  done
  echo "== N6 SDN switch"
  dp="$(docker exec "$OVS" ovs-vsctl get bridge br-n6 datapath_type 2>/dev/null)"
  [[ "$dp" == system ]] && ok "br-n6 datapath = system (kernel)" || bad "br-n6 datapath = '${dp}' (must be system)"
  [[ "$(docker exec "$OVS" ovs-vsctl get controller br-n6 is_connected 2>/dev/null)" == true ]] && ok "ONOS controller connected" || bad "ONOS controller not connected"
  n="$(docker exec "$OVS" ovs-ofctl -O OpenFlow13 dump-flows br-n6 2>/dev/null | grep -c set_queue)"
  [[ "$n" -ge 3 ]] && ok "slice queue rules present ($n)" || bad "slice queue rules missing ($n < 3)"
  qos="$(docker exec "$OVS" ovs-vsctl get port v-edn-host qos 2>/dev/null)"
  if [[ -n "$qos" && "$qos" != "[]" ]]; then
    nq="$(docker exec "$OVS" ovs-vsctl get qos "$qos" queues | tr ',' '\n' | grep -c '=')"
    [[ "$nq" -ge 3 ]] && ok "QoS on v-edn-host with $nq queues" || bad "QoS has only $nq queues"
  else
    bad "no QoS on v-edn-host"
  fi
  parent="$(docker exec "$OVS" ovs-vsctl get qos "$qos" other_config:max-rate 2>/dev/null | tr -d '"')"
  [[ "$parent" == 120000000 ]] && ok "baseline N6 profile (parent 120 Mbit/s)" || warn "N6 parent rate is ${parent:-?} (not baseline; a campaign may be running)"
  if docker exec "$OVS" tc qdisc show dev v-edn-host | grep -q pfifo_head_drop; then
    warn "head-drop leaf present on telemetry class (expected only during a campaign cell)"
  else
    ok "no leftover head-drop leaf"
  fi
  echo "== N6 interfaces"
  for pair in "$UPF:n6ovs0" "$EDN:dn0"; do
    s="$(docker exec "${pair%%:*}" ethtool -k "${pair#*:}" 2>/dev/null | sed -n 's/^tx-checksumming: //p')"
    [[ "$s" == off ]] && ok "TX checksum offload off on ${pair}" || bad "TX checksum offload '${s}' on ${pair}"
  done
  echo "== UEs and 5G path"
  local pool
  for e in "${UES[@]}"; do
    ue="${e%%:*}"; ip="${e#*:}"
    pool=""; for pe in "${POOLS[@]}"; do [[ "${pe%%:*}" == "$ue" ]] && pool="${pe#*:}"; done
    if [[ -n "$pool" && -n "$ip" ]] && ! python3 -c "import ipaddress,sys; sys.exit(ipaddress.ip_address('$ip') not in ipaddress.ip_network('$pool'))"; then
      bad "$ue address $ip is outside its slice pool $pool"
    elif [[ -n "$ip" ]] && docker exec "$ue" ip -br addr show oaitun_ue1 2>/dev/null | grep -q "$ip"; then
      loss="$(docker exec "$ue" ping -I oaitun_ue1 -c 3 -W 2 "$DST" 2>/dev/null | grep -o '[0-9]*% packet loss')"
      [[ "$loss" == "0% packet loss" ]] && ok "$ue PDU $ip, path to edge OK" || bad "$ue PDU $ip but path to edge: ${loss:-no reply}"
    else
      bad "$ue has no PDU address $ip"
    fi
  done
  echo "== experiment code deployed"
  local g s
  g="$(md5sum < "$HERE/gen.py" | cut -d' ' -f1)"; s="$(md5sum < "$HERE/sink.py" | cut -d' ' -f1)"
  for c in "$UE_MC" "$UE_CAM" "$UE_SENS"; do
    [[ "$(docker exec "$c" md5sum /tmp/gen.py 2>/dev/null | cut -d' ' -f1)" == "$g" ]] && ok "gen.py current in $c" || bad "gen.py missing/outdated in $c"
  done
  [[ "$(docker exec "$EDN" md5sum /tmp/sink.py 2>/dev/null | cut -d' ' -f1)" == "$s" ]] && ok "sink.py current in Ext-DN" || bad "sink.py missing/outdated in Ext-DN"
  # segment telemetry taps (telem_capture.py) run in the UEs, the UPF (N3, N6) and the Ext-DN, and the edge sink
  # runs in the Ext-DN: these need python3 with the standard library (json), which the UPF and Ext-DN images lack
  local t; t="$(md5sum < "$HERE/telem_capture.py" | cut -d' ' -f1)"
  for c in "$UPF" "$EDN"; do
    docker exec "$c" python3 -c "import json, socket, struct" >/dev/null 2>&1 && ok "python3 (stdlib) in $c" || bad "python3 with stdlib missing in $c"
  done
  for c in "$UE_MC" "$UE_CAM" "$UE_SENS" "$UPF" "$EDN"; do
    [[ "$(docker exec "$c" md5sum /tmp/telem_capture.py 2>/dev/null | cut -d' ' -f1)" == "$t" ]] && ok "telem_capture.py current in $c" || bad "telem_capture.py missing/outdated in $c"
  done
}

check
if (( FAIL && REPAIR )); then
  repair
  for c in "$UE_MC" "$UE_CAM" "$UE_SENS"; do docker cp "$HERE/gen.py" "$c:/tmp/gen.py"; done
  docker cp "$HERE/sink.py" "$EDN":/tmp/sink.py
  for c in "$UPF" "$EDN"; do                       # python3 for taps/sink (not in the UPF/Ext-DN images)
    docker exec "$c" python3 -c "import json" >/dev/null 2>&1 || docker exec "$c" sh -c \
      'export DEBIAN_FRONTEND=noninteractive; apt-get update -qq && apt-get install -y -qq --no-install-recommends python3 >/dev/null'
  done
  for c in "$UE_MC" "$UE_CAM" "$UE_SENS" "$UPF" "$EDN"; do docker cp "$HERE/telem_capture.py" "$c:/tmp/telem_capture.py"; done
  echo "== re-check"; check
fi
if (( FAIL )); then echo "RESULT: NOT READY"; exit 1; else echo "RESULT: READY"; exit 0; fi
