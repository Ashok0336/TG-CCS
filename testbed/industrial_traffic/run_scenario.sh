#!/usr/bin/env bash
# Run one industrial scenario on the real 5G path with a given N6 corrective action (runs on the host).
#   run_scenario.sh <outdir> <label> <action>
# action: none | realloc_sensors | headdrop_sensors
# Pilot N6 profile (uplink, v-edn-host egress): parent 22 Mbit/s (PARENT env);
#   q1 production (camera)  min 14 / max 21, prio 1
#   q2 control              min 1  / max 2,  prio 0
#   q3 telemetry (sensors)  min 1  / max 2,  prio 1
# realloc_sensors = the "obvious" fix: q3 -> min 6 / max 8 Mbit/s
# headdrop_sensors = value-aware discard: pfifo_head_drop (limit 20) as q3's leaf queue
set -euo pipefail
OUT="$1"; LABEL="$2"; ACTION="$3"; DUR="${DUR:-20}"; LO="${LO:-4}"; HI="${HI:-18}"
HERE="$(cd "$(dirname "$0")" && pwd)"; P="$HERE/profiles.json"
eval "$(python3 "$HERE/testbed_env.py" sh)"   # OVS EDN DST UE_* IP_* (env-overridable)
mkdir -p "$OUT"

QOS=$(docker exec "$OVS" ovs-vsctl get port v-edn-host qos)
q() { docker exec "$OVS" ovs-vsctl get qos "$QOS" "queues:$1"; }
Q1=$(q 1); Q2=$(q 2); Q3=$(q 3)
setq() { docker exec "$OVS" ovs-vsctl set queue "$1" other_config:min-rate="$2" other_config:max-rate="$3" other_config:priority="$4"; }
leaf_clear() { docker exec "$OVS" tc qdisc del dev v-edn-host parent 1:4 2>/dev/null || true; }

docker exec "$OVS" ovs-vsctl set qos "$QOS" other_config:max-rate="${PARENT:-22000000}"
setq "$Q1" 14000000 21000000 1
setq "$Q2" 1000000 2000000 0
setq "$Q3" 1000000 2000000 1
leaf_clear
case "$ACTION" in
  none) ;;
  realloc_sensors) setq "$Q3" 6000000 8000000 1 ;;
  headdrop_sensors) sleep 1; docker exec "$OVS" tc qdisc add dev v-edn-host parent 1:4 handle 40: pfifo_head_drop limit 20 ;;
  *) echo "unknown action $ACTION" >&2; exit 2 ;;
esac
sleep 2
docker exec "$OVS" tc -s class show dev v-edn-host > "$OUT/${LABEL}_tc_before.txt"
docker exec "$OVS" tc qdisc show dev v-edn-host >> "$OUT/${LABEL}_tc_before.txt"
qs() { docker exec "$OVS" ovs-ofctl -O OpenFlow13 queue-stats br-n6 | sed -n 's/.*queue \([0-9]\): bytes=\([0-9]*\).*/\1 \2/p'; }
qs > "$OUT/${LABEL}_q0.txt"

docker exec -d "$EDN" python3 /tmp/sink.py $((DUR + 4)) "/tmp/${LABEL}.json" 5201,5202,5203
sleep 1
read -r c_ue c_src c_port c_cyc c_pay < <(python3 -c "import json;s=json.load(open('$P'))['services']['motion_control'];print(s['ue'],s['src_ip'],s['port'],s['cycle_ms'],s['payload_bytes'])")
read -r v_ue v_src v_port v_fps v_mbps v_frag < <(python3 -c "import json;s=json.load(open('$P'))['services']['camera_inspection'];print(s['ue'],s['src_ip'],s['port'],s['fps'],s['bitrate_mbps'],s['fragment_bytes'])")
read -r s_ue s_src s_port s_n s_hz s_pay < <(python3 -c "import json;s=json.load(open('$P'))['services']['process_sensors'];print(s['ue'],s['src_ip'],s['port'],s['n_sensors'],s['update_hz_per_sensor'],s['payload_bytes'])")
docker exec "$c_ue" python3 /tmp/gen.py control "$c_src" "$DST" "$c_port" "$DUR" "$c_cyc" "$c_pay" > "$OUT/${LABEL}_gen_control.txt" &
docker exec "$v_ue" python3 /tmp/gen.py camera "$v_src" "$DST" "$v_port" "$DUR" "$v_fps" "$v_mbps" "$v_frag" > "$OUT/${LABEL}_gen_camera.txt" &
docker exec "$s_ue" python3 /tmp/gen.py sensors "$s_src" "$DST" "$s_port" "$DUR" "$s_n" "$s_hz" "$s_pay" > "$OUT/${LABEL}_gen_sensors.txt" &
wait
sleep 4
qs > "$OUT/${LABEL}_q1.txt"
docker exec "$OVS" tc -s qdisc show dev v-edn-host > "$OUT/${LABEL}_tc_after.txt"
docker cp "$EDN:/tmp/${LABEL}.json" "$OUT/${LABEL}_raw.json"
leaf_clear
join "$OUT/${LABEL}_q0.txt" "$OUT/${LABEL}_q1.txt" | awk '{printf "q%s=%.1fMB ", $1, ($3-$2)/1e6}' > "$OUT/${LABEL}_qdelta.txt"
python3 "$HERE/metrics.py" "$OUT/${LABEL}_raw.json" "$P" "$LO" "$HI" > "$OUT/${LABEL}_kpis.json"
echo "$LABEL action=$ACTION $(cat "$OUT/${LABEL}_qdelta.txt")"
cat "$OUT/${LABEL}_kpis.json"
