#!/usr/bin/env bash
# Switch (or roll back) the N6 OVS bridge datapath type and report the result.
#   ./set_br_n6_datapath.sh system   # kernel datapath: set_queue -> Linux HTB works
#   ./set_br_n6_datapath.sh netdev   # rollback to the original userspace datapath
# Backup of the pre-switch state: <your backup directory>/
set -euo pipefail
DP="${1:?usage: $0 <system|netdev>}"
OVS="${OVS_CONTAINER_NAME:-ovs}"
BR="${OVS_BRIDGE_NAME:-br-n6}"
[[ "$DP" == system || "$DP" == netdev ]] || { echo "datapath must be system or netdev" >&2; exit 2; }

echo "[datapath] before: $(docker exec "$OVS" ovs-vsctl get bridge "$BR" datapath_type)"
docker exec "$OVS" ovs-vsctl set bridge "$BR" datapath_type="$DP"
for _ in $(seq 1 30); do
  if docker exec "$OVS" ovs-vsctl get controller "$BR" is_connected 2>/dev/null | grep -q true; then
    break
  fi
  sleep 1
done
echo "[datapath] after:  $(docker exec "$OVS" ovs-vsctl get bridge "$BR" datapath_type)"
echo "[datapath] controller connected: $(docker exec "$OVS" ovs-vsctl get controller "$BR" is_connected)"
docker exec "$OVS" ovs-ofctl -O OpenFlow13 show "$BR" | grep -E '^ [0-9]+\(' || true
echo "[datapath] flows: $(docker exec "$OVS" ovs-ofctl -O OpenFlow13 dump-flows "$BR" | grep -c cookie)"
docker exec "$OVS" ovs-vsctl --columns=name,qos list port
