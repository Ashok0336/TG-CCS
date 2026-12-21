# Telemetry capture overhead (R3-RAN): repetition 1 (full capture at UE, N3, N6, edge) vs repetitions 2-5 (no capture), paired per cell

| KPI | cells | median paired diff (capture - no capture) | mean diff | IQR of diff | rep-to-rep sd (no-capture reps) |
|---|---|---|---|---|---|
| ctrl_p50_ms | 342 | -0.563 | +0.680 | [-4.645, +2.030] | 6.299 |
| ctrl_p99_ms | 342 | -0.801 | +1.513 | [-8.709, +3.445] | 12.739 |
| ctrl_miss | 342 | +0.000 | +0.004 | [-0.017, +0.003] | 0.026 |
| cam_p50_ms | 335 | -4.075 | -31.012 | [-19.500, +5.100] | 133.908 |
| cam_late | 342 | +0.000 | +0.000 | [-0.047, +0.033] | 0.101 |
| aoi_mean_ms | 342 | -0.353 | +1.826 | [-14.317, +10.512] | 54.521 |
| fresh_viol | 342 | +0.000 | -0.003 | [+0.000, +0.000] | 0.010 |

CPU overhead was not logged in the campaign (not measured).
