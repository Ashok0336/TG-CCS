#!/usr/bin/env bash
# A2/A4: N6 enforcement on br-n6 (runs on the host).
# Sender is either the UPF (direct N6) or a UE (full 5G path); receiver is the Ext-DN.
# Probes: 5202 (protected queue 2) and 5201 (same queue as bulk, reference). Bulk to 5201.
# Records per-queue byte deltas from OVS queue-stats.
# Usage: n6_enforcement_test.sh <outdir> <run_label> <sender_container> <bulk_mbps> <bulk_procs> [src_ip]
set -euo pipefail
OUT="$1"; RUN="$2"; SENDER="$3"; BULK="$4"; PROCS="$5"; SRC_IP="${6:-}"
EDN=rfsim5g-oai-ext-dn; DST=192.168.72.135; DUR=15
mkdir -p "$OUT"
qstats() { docker exec ovs ovs-ofctl -O OpenFlow13 queue-stats br-n6 | sed -n 's/.*queue \([0-9]\): bytes=\([0-9]*\).*/\1 \2/p'; }
qstats > "$OUT/${RUN}_q_before.txt"
docker exec -d "$EDN" python3 /tmp/n6_probe.py recv $((DUR + 3)) "/tmp/${RUN}.json" 5201,5202
sleep 1
if [[ -n "$SRC_IP" ]]; then
  docker exec -e SRC="$SRC_IP" "$SENDER" python3 /tmp/n6_probe.py send "$DST" "$DUR" "$BULK" "$PROCS" 5201,5202 > "$OUT/${RUN}_sender.txt"
else
  docker exec "$SENDER" python3 /tmp/n6_probe.py send "$DST" "$DUR" "$BULK" "$PROCS" 5201,5202 > "$OUT/${RUN}_sender.txt"
fi
sleep 4
qstats > "$OUT/${RUN}_q_after.txt"
docker cp "$EDN:/tmp/${RUN}.json" "$OUT/${RUN}.json"
join "$OUT/${RUN}_q_before.txt" "$OUT/${RUN}_q_after.txt" | awk '{printf "queue %s: +%.1f MB\n", $1, ($3-$2)/1e6}' > "$OUT/${RUN}_q_delta.txt"
cat "$OUT/${RUN}_q_delta.txt"
