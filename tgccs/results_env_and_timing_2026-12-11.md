# Testbed environment and decision timing (2026-12-11)

Measured after redeploying the RAN-controlled testbed with the 3GPP default 5QIs (80/7/7); readiness check READY (33/33),
RAN health OK (xApp reachable, slice reports fresh, 4 UEs).

## Software and host (paper Sec. 6.1 todo)
| Component | Version / image |
|---|---|
| OAI gNB (E2 agent + slice quota) | `oai-gnb:e2-slicequota` sha256:f3fbc1ecbe23 |
| OAI NR UE | `oai-nr-ue:e2-slicequota` sha256:2ee60471244a |
| OAI AMF / SMF / UPF | v2.1.9 (sha256:7adbec628bee / b05515e8beb0 / fca47a69b083) |
| FlexRIC near-RT RIC + xApp | 2.0.0 (built into the gNB image) |
| ONOS | 3.0.0 (`onosproject/onos` sha256:c3d8941030a6) |
| Open vSwitch | 2.17.12, kernel (`system`) datapath |
| Host | Intel Core Ultra 9 275HX, 24 CPUs, 30 GB RAM; Ubuntu 24.04.3 LTS, kernel 6.17.0-40; Docker 29.2.1 |

## TG-CCS decision time (paper Sec. 5.8 / 7.8 todo)
`PYTHONPATH=. python3 -m tgccs.time_select <R2 results.csv>` wraps `selector.select` in the 6-fold CV evaluation.
R2 (3GPP) campaign, N6 + application action set, 810 decisions: median 0.141 ms, p95 0.225 ms, max 0.836 ms
(single Python thread on the host above). To be re-measured with the full RAN action set after R3-RAN.

## Still to measure (from the campaigns, no separate test needed)
- telemetry capture overhead: R3-RAN repetitions with full capture vs without (`telemetry_reps`);
- camera rate-command latency and per-domain actuation latency: closed-loop run logs.
