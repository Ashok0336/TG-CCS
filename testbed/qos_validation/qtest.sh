#!/usr/bin/env bash
# Isolated OVS QoS enforcement test. Runs INSIDE the ovs container.
# Creates br-qtest + namespaces qa/qb only; never touches br-n6.
# Usage: qtest.sh <netdev|system> <outdir>
set -euo pipefail
DP="$1"; OUT="$2"; PHASE_S=15; BULK_MBPS=40
mkdir -p "$OUT"

teardown() {
  ovs-vsctl --if-exists del-br br-qtest
  ip netns del qa 2>/dev/null || true
  ip netns del qb 2>/dev/null || true
  ip link del qa-h 2>/dev/null || true
  ip link del qb-h 2>/dev/null || true
}
trap teardown EXIT
teardown

ip netns add qa; ip netns add qb
ip link add qa-h type veth peer name qa-c
ip link add qb-h type veth peer name qb-c
ip link set qa-c netns qa; ip link set qb-c netns qb
ip netns exec qa ip addr add 10.99.0.1/24 dev qa-c
ip netns exec qb ip addr add 10.99.0.2/24 dev qb-c
for ns in qa qb; do ip netns exec $ns ip link set lo up; done
ip netns exec qa ip link set qa-c up; ip netns exec qb ip link set qb-c up
ip link set qa-h up; ip link set qb-h up
ip netns exec qa python3 /tmp/txcsum_off.py qa-c
ip netns exec qb python3 /tmp/txcsum_off.py qb-c

ovs-vsctl add-br br-qtest -- set bridge br-qtest datapath_type="$DP" fail_mode=secure \
  -- add-port br-qtest qa-h -- set interface qa-h ofport_request=1 \
  -- add-port br-qtest qb-h -- set interface qb-h ofport_request=2
# Egress QoS toward qb: parent 20 Mbit/s. q1 = bulk, q2 = control (strict priority 0)
ovs-vsctl set port qb-h qos=@q -- --id=@q create qos type=linux-htb other-config:max-rate=20000000 \
  queues:1=@q1 queues:2=@q2 \
  -- --id=@q1 create queue other-config:min-rate=2000000 other-config:max-rate=20000000 other-config:priority=1 \
  -- --id=@q2 create queue other-config:min-rate=5000000 other-config:max-rate=20000000 other-config:priority=0 >/dev/null

base_flows() {
  ovs-ofctl -O OpenFlow13 del-flows br-qtest
  ovs-ofctl -O OpenFlow13 add-flow br-qtest "priority=100,arp,actions=NORMAL"
  ovs-ofctl -O OpenFlow13 add-flow br-qtest "priority=10,in_port=2,actions=output:1"
  ovs-ofctl -O OpenFlow13 add-flow br-qtest "priority=50,udp,in_port=1,tp_dst=5201,actions=set_queue:1,output:2"
}
policy() {  # correct: control->q2 ; wrong: control->q1 (behind bulk)
  local q=2; [[ "$1" == wrong ]] && q=1
  ovs-ofctl -O OpenFlow13 add-flow br-qtest "priority=60,udp,in_port=1,tp_dst=5202,actions=set_queue:${q},output:2"
}
snapshot() {
  { echo "## $1"; ovs-ofctl -O OpenFlow13 queue-stats br-qtest; tc -s class show dev qb-h;
    ovs-ofctl -O OpenFlow13 dump-flows br-qtest | grep udp; } >> "$OUT/counters.txt"
}

ovs-vsctl get bridge br-qtest datapath_type > "$OUT/datapath.txt"
ip netns exec qa ping -c 2 -W 1 10.99.0.2 > "$OUT/ping.txt" 2>&1 || echo "PING FAILED" >> "$OUT/ping.txt"

base_flows
for phase in correct wrong correct2; do
  p=$phase; [[ $p == correct2 ]] && p=correct
  base_flows; policy "$p"; snapshot "before_$phase"
  ip netns exec qb python3 /tmp/udp_load.py recv $((PHASE_S + 2)) "$OUT/$phase.json" &
  rpid=$!; sleep 0.5
  ip netns exec qa python3 /tmp/udp_load.py send 10.99.0.2 "$PHASE_S" "$BULK_MBPS"
  wait $rpid
  snapshot "after_$phase"
  sleep 2
done
echo done
