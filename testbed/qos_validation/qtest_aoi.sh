#!/usr/bin/env bash
# Isolated AoI test (runs INSIDE the ovs container; never touches br-n6).
# Kernel datapath bridge br-qtest; HTB parent 20 Mbit/s; q1 bulk, q2 sensors (min 0.5 / max 1 Mbit/s).
# Sensors offer ~1.6 Mbit/s into a 1 Mbit/s class => standing backlog.
# Phases: fifo (default leaf queue) -> headdrop (pfifo_head_drop limit $HD_LIMIT) -> fifo again.
# Usage: qtest_aoi.sh <outdir>
set -euo pipefail
OUT="$1"; PHASE_S=15; HD_LIMIT="${HD_LIMIT:-20}"
N_SENSORS=20; PPS=1000; BULK=15
mkdir -p "$OUT"
QOS_UUIDS=()

teardown() {
  ovs-vsctl --if-exists del-br br-qtest
  for u in "${QOS_UUIDS[@]}"; do
    qs=$(ovs-vsctl --bare get qos "$u" queues 2>/dev/null | tr -d '{}' | tr ',' '\n' | sed 's/.*=//') || true
    ovs-vsctl --if-exists destroy qos "$u" || true
    for q in $qs; do ovs-vsctl --if-exists destroy queue "$q" || true; done
  done
  ip netns del qa 2>/dev/null || true; ip netns del qb 2>/dev/null || true
  ip link del qa-h 2>/dev/null || true; ip link del qb-h 2>/dev/null || true
}
trap teardown EXIT
ip netns del qa 2>/dev/null || true; ip netns del qb 2>/dev/null || true
ovs-vsctl --if-exists del-br br-qtest

ip netns add qa; ip netns add qb
ip link add qa-h type veth peer name qa-c; ip link add qb-h type veth peer name qb-c
ip link set qa-c netns qa; ip link set qb-c netns qb
ip netns exec qa ip addr add 10.99.0.1/24 dev qa-c; ip netns exec qb ip addr add 10.99.0.2/24 dev qb-c
for ns in qa qb; do ip netns exec $ns ip link set lo up; done
ip netns exec qa ip link set qa-c up; ip netns exec qb ip link set qb-c up
ip link set qa-h up; ip link set qb-h up
ip netns exec qa python3 /tmp/txcsum_off.py qa-c >/dev/null; ip netns exec qb python3 /tmp/txcsum_off.py qb-c >/dev/null

ovs-vsctl add-br br-qtest -- set bridge br-qtest datapath_type=system fail_mode=secure \
  -- add-port br-qtest qa-h -- set interface qa-h ofport_request=1 \
  -- add-port br-qtest qb-h -- set interface qb-h ofport_request=2
QOS_UUIDS+=("$(ovs-vsctl -- set port qb-h qos=@q -- --id=@q create qos type=linux-htb other-config:max-rate=20000000 \
  queues:1=@q1 queues:2=@q2 \
  -- --id=@q1 create queue other-config:min-rate=2000000 other-config:max-rate=20000000 other-config:priority=1 \
  -- --id=@q2 create queue other-config:min-rate=500000 other-config:max-rate=1000000 other-config:priority=0 | head -1)")
ovs-ofctl -O OpenFlow13 add-flow br-qtest "priority=100,arp,actions=NORMAL"
ovs-ofctl -O OpenFlow13 add-flow br-qtest "priority=10,in_port=2,actions=output:1"
ovs-ofctl -O OpenFlow13 add-flow br-qtest "priority=50,udp,in_port=1,tp_dst=5201,actions=set_queue:1,output:2"
ovs-ofctl -O OpenFlow13 add-flow br-qtest "priority=50,udp,in_port=1,tp_dst=5203,actions=set_queue:2,output:2"
# OVS queue 2 -> HTB class 1:3
leaf() {
  tc qdisc del dev qb-h parent 1:3 2>/dev/null || true
  if [[ "$1" == headdrop ]]; then
    tc qdisc add dev qb-h parent 1:3 handle 30: pfifo_head_drop limit "$HD_LIMIT"
  fi
}
for phase in fifo headdrop fifo2; do
  mode=$phase; [[ $mode == fifo2 ]] && mode=fifo
  leaf "$mode"
  { echo "## $phase"; tc -s qdisc show dev qb-h; } >> "$OUT/qdisc.txt"
  ip netns exec qb python3 /tmp/aoi_probe.py recv $((PHASE_S + 3)) "$OUT/$phase.json" &
  rpid=$!; sleep 0.5
  ip netns exec qa python3 /tmp/aoi_probe.py send 10.99.0.2 "$PHASE_S" "$N_SENSORS" "$PPS" "$BULK"
  wait $rpid
  { echo "## after $phase"; tc -s qdisc show dev qb-h; tc -s class show dev qb-h; } >> "$OUT/qdisc.txt"
  sleep 3   # let any backlog drain between phases
done
echo done
