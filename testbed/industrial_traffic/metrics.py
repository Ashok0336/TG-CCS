#!/usr/bin/env python3
"""Offline industrial KPIs from sink.py raw records, over a fixed analysis window.

  metrics.py <raw.json> <profiles.json> <win_start_s> <win_end_s> [sent_counts.json]

Control: deadline miss = not received or one-way delay > deadline. Survival breach = a run of
  more than survival_cycles consecutive misses (counted once per run). Sequence numbers are mapped
  to send slots, so losses count as misses.
Camera: a frame is on time if all fragments arrive within frame_deadline_ms of frame generation. Survival breach
  (TS 22.104: survival time = transfer interval) = a run of more than survival_intervals consecutive late frames.
Sensors: AoI(t) = t - generation time of the newest update received for each sensor, sampled every
  10 ms on the same grid for every mode; freshness violation = AoI > aoi_target_ms.
"""
import json, sys

def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None

def control_kpis(rows, cfg, lo, hi, _unused=None):
    cyc = cfg["cycle_ms"] / 1000; dl = cfg["deadline_ms"]; surv = cfg["survival_cycles"]
    if not rows:
        return {"slots": 0, "deadline_miss_ratio": 1.0, "survival_breaches": None}
    got = {r[1]: r[2] for r in rows}
    # absolute send schedule: slot k generated at t_offset + k*cyc (estimate t_offset from received rows)
    t_offset = min(r[3] - r[1] * cyc for r in rows)
    k0 = int(max(0, lo - t_offset) / cyc); k1 = int(max(0, hi - t_offset) / cyc)
    misses = 0; run = 0; breaches = 0; delays = []
    for k in range(k0, k1):
        d = got.get(k)
        miss = d is None or d > dl
        if d is not None:
            delays.append(d)
        if miss:
            misses += 1; run += 1
            if run == surv + 1:
                breaches += 1
        else:
            run = 0
    n = max(1, k1 - k0)
    return {"slots": n, "received": len(rows), "deadline_miss_ratio": round(misses / n, 4), "survival_breaches": breaches,
            "delay_p50_ms": pct(delays, .5), "delay_p99_ms": pct(delays, .99)}

def camera_kpis(rows, cfg, lo, hi):
    dl = cfg["frame_deadline_ms"] / 1000
    frames = {}
    for arr, fr, i, n, g in rows:
        f = frames.setdefault(fr, {"n": n, "g": g, "got": set(), "last": 0})
        f["got"].add(i); f["last"] = max(f["last"], arr)
    sel = [f for f in frames.values() if lo <= f["g"] <= hi]
    late = sum(1 for f in sel if len(f["got"]) < f["n"] or f["last"] - f["g"] > dl)
    lat = [(f["last"] - f["g"]) * 1000 for f in sel if len(f["got"]) == f["n"]]
    surv = cfg.get("survival_intervals", 1); run = 0; breaches = 0
    for f in sorted(sel, key=lambda f: f["g"]):
        if len(f["got"]) < f["n"] or f["last"] - f["g"] > dl:
            run += 1
            if run == surv + 1:
                breaches += 1
        else:
            run = 0
    return {"frames": len(sel), "fragments_received": len(rows), "late_or_incomplete_ratio": round(late / max(1, len(sel)), 4),
            "survival_breaches": breaches,
            "frame_latency_p50_ms": pct(lat, .5), "frame_latency_p95_ms": pct(lat, .95)}

def sensor_kpis(rows, cfg, lo, hi):
    target = cfg["aoi_target_ms"] / 1000
    rows = sorted(rows)
    newest = {}; i = 0; t = lo; ages = []; viol = 0; samples = 0; surv_breach = 0
    # 3GPP TS 22.104 Table 5.2-2 (process monitoring): survival time = 3 x transfer interval
    survival = cfg.get("survival_x_interval", 3) / cfg["update_hz_per_sensor"]
    # warm-up: consume arrivals before the window
    while i < len(rows) and rows[i][0] < lo:
        _, sid, _, g = rows[i]; newest[sid] = max(newest.get(sid, -1e9), g); i += 1
    while t <= hi:
        while i < len(rows) and rows[i][0] <= t:
            _, sid, _, g = rows[i]; newest[sid] = max(newest.get(sid, -1e9), g); i += 1
        for sid in cfg.get("sensor_ids") or range(cfg["n_sensors"]):
            a = t - newest.get(sid, lo - 10)   # never-received sensor counts as very stale
            ages.append(a); samples += 1
            if a > target:
                viol += 1
            if a > survival:
                surv_breach += 1
        t += 0.01
    return {"aoi_mean_ms": round(sum(ages) / max(1, len(ages)) * 1000, 2),
            "aoi_p95_ms": round(pct(ages, .95) * 1000, 2) if ages else None,
            "freshness_violation_ratio": round(viol / max(1, samples), 4),
            "survival_breach_ratio": round(surv_breach / max(1, samples), 4),
            "updates_received": sum(1 for r in rows if lo <= r[0] <= hi)}

if __name__ == "__main__":
    raw = json.load(open(sys.argv[1])); prof = json.load(open(sys.argv[2]))["services"]
    lo, hi = float(sys.argv[3]), float(sys.argv[4])
    out = {"motion_control": control_kpis(raw["control"], prof["motion_control"], lo, hi),
           "camera_inspection": camera_kpis(raw["camera"], prof["camera_inspection"], lo, hi),
           "process_sensors": sensor_kpis(raw["sensors"], prof["process_sensors"], lo, hi)}
    print(json.dumps(out))
