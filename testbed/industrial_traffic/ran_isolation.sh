#!/usr/bin/env bash
# Isolate RAN-uplink effects: run motion control alone and with each other service, N6 limit lifted.
#   ran_isolation.sh <outdir>
set -euo pipefail
OUT="$1"; HERE="$(cd "$(dirname "$0")" && pwd)"; P="$HERE/profiles.json"; DUR=15
eval "$(python3 "$HERE/testbed_env.py" sh)"   # OVS EDN DST UE_* IP_* (env-overridable)
mkdir -p "$OUT"
QOS=$(docker exec "$OVS" ovs-vsctl get port v-edn-host qos)
docker exec "$OVS" ovs-vsctl set qos "$QOS" other_config:max-rate=120000000
for q in 1 2 3; do u=$(docker exec "$OVS" ovs-vsctl get qos "$QOS" "queues:$q"); docker exec "$OVS" ovs-vsctl set queue "$u" other_config:max-rate=100000000; done
run() {
  local label="$1"; shift
  docker exec -d "$EDN" python3 /tmp/sink.py $((DUR + 3)) "/tmp/iso_${label}.json" 5201,5202,5203
  sleep 1
  docker exec "$UE_MC" python3 /tmp/gen.py control "$IP_MC" "$DST" 5202 "$DUR" 10 200 >/dev/null &
  for extra in "$@"; do
    case "$extra" in
      camera) docker exec "$UE_CAM" python3 /tmp/gen.py camera "$IP_CAM" "$DST" 5201 "$DUR" 30 "${CAM_MBPS:-26}" 1200 >/dev/null & ;;
      sensors) docker exec "$UE_SENS" python3 /tmp/gen.py sensors "$IP_SENS" "$DST" 5203 "$DUR" 50 10 1000 >/dev/null & ;;
    esac
  done
  wait; sleep 3
  docker cp "$EDN:/tmp/iso_${label}.json" "$OUT/${label}_raw.json"
  python3 "$HERE/metrics.py" "$OUT/${label}_raw.json" "$P" 3 13 > "$OUT/${label}_kpis.json"
  python3 - "$OUT/${label}_kpis.json" "$label" <<'E'
import json,sys; k=json.load(open(sys.argv[1])); c=k["motion_control"]; v=k["camera_inspection"]; s=k["process_sensors"]
print(f'{sys.argv[2]:22s} control p50={c.get("delay_p50_ms")} p99={c.get("delay_p99_ms")} miss={c["deadline_miss_ratio"]} | camera late={v["late_or_incomplete_ratio"]} frames={v["frames"]} | sensors AoI={s["aoi_mean_ms"]} rx={s["updates_received"]}')
E
}
[[ -z "${ONLY_ALL:-}" ]] && run control_only
[[ -z "${ONLY_ALL:-}" ]] && run control_sensors sensors
[[ -z "${ONLY_ALL:-}" ]] && run control_camera camera
[[ -z "${ONLY_ALL:-}" ]] && CAM_MBPS=10 run control_camera10 camera
run all_three camera sensors
