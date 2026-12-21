#!/usr/bin/env bash
# RAN unit tests: (1) slice budget logic (C, extracted from nr_slice_quota.c, built in the ran image),
# (2) TG-CCS RAN actuator + per-slice KPM aggregation (Python, offline, fake xApp server).
set -euo pipefail
RAN="$(cd "$(dirname "$0")/.." && pwd)"; ROOT="$(cd "$RAN/../../../.." && pwd)"
docker run --rm -v "$ROOT:/src:ro" ranfeas-oai-e2:proto bash -c '
  set -e; mkdir -p /tmp/t && cd /tmp/t
  awk "/^void nr_slice_slot_init/{p=1} /^void nr_slice_quota_account/{p=0} p" /src/openair2/LAYER2/NR_MAC_gNB/nr_slice_quota.c > extracted_budget.c
  gcc -std=gnu11 -Wall -I/src -I. -o t /src/ci-scripts/yaml_files/5g_rfsimulator/ran/tests/test_slice_quota.c && ./t | tail -1'
python3 -I "$RAN/tests/test_tgccs_ran.py" 2>&1 | tail -3
