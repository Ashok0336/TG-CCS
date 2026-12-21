#!/usr/bin/env bash
# Build the RAN-control images from this repository (run from anywhere).
#   build_images.sh [JOBS]        default JOBS=8 (use 2 while timing-sensitive experiments run)
# 1 ranfeas-oai-e2:dev     OAI gNB/UE with the E2 agent (E2AP_V2, KPM_V2_03, gcc-12) + FlexRIC 2.0.0 (vendored)
# 2 ranfeas-oai-e2:proto   + RAN slice quota / proactive UL grant / KPM fixes + xApps (incremental)
# 3 oai-gnb:e2-slicequota  drop-in for oai-gnb:develop (also runs nearRT-RIC and the xApps)
# 4 oai-nr-ue:e2-slicequota drop-in for oai-nr-ue:develop (same source as the gNB; RF simulator format)
set -euo pipefail
JOBS="${1:-8}"
ROOT="$(cd "$(dirname "$0")/../../../.." && pwd)"; D="ci-scripts/yaml_files/5g_rfsimulator/ran/docker"
cd "$ROOT"
b() { echo "== $2"; DOCKER_BUILDKIT=1 docker build --progress=plain -f "$D/$1" --build-arg JOBS="$JOBS" -t "$2" . ; }
docker image inspect ranfeas-oai-e2:dev >/dev/null 2>&1 || b Dockerfile.build ranfeas-oai-e2:dev
b Dockerfile.ran  ranfeas-oai-e2:proto
b Dockerfile.gnb  oai-gnb:e2-slicequota
b Dockerfile.nrue oai-nr-ue:e2-slicequota
docker images --format '{{.Repository}}:{{.Tag}} {{.Size}}' | grep -E "e2-slicequota|ranfeas-oai-e2"
