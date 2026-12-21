# Telemetry-gate robustness to capture-point clock offsets (gamma=0.5)

222 (run, service) segment summaries; gate class under exact clocks: {'control': {'RAN': 74}, 'camera': {'RAN': 72, 'N6': 2}, 'sensors': {'N6': 58, 'RAN': 16}}  
offsets of the N3, N6 and edge capture clocks ~ U[-d, d] relative to the UE clock, 200 draws per record

| offset bound d (ms) | agreement (all) | control | camera | sensors | RAN<->N6 flips |
|---|---|---|---|---|---|
| 0.1 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 |
| 0.5 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 |
| 1 | 0.999 | 1.000 | 1.000 | 0.998 | 0.001 |
| 2 | 0.997 | 1.000 | 1.000 | 0.992 | 0.003 |
| 5 | 0.990 | 0.985 | 0.999 | 0.986 | 0.006 |
| 10 | 0.937 | 0.850 | 0.987 | 0.973 | 0.031 |
