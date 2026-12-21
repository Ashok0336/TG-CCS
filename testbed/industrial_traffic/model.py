#!/usr/bin/env python3
"""Calibrated N6 queue model (first version) and action-ranking evaluation.

  model.py <results.csv> [--holdout parent=22,n_sensors=50]

Model, per workload x and action a:
 1. Rate sharing (HTB): each class gets min(demand, r_min); leftover parent capacity is offered
    to classes in priority order (lower value first), each capped at its r_max and its demand,
    shared within a priority level in proportion to r_min (HTB quantum ~ rate).
    Effective capacities are scaled by calibrated efficiencies eta_q (achieved/configured), fitted
    on training cells from measured per-queue throughput (q*_mb).
 2. KPIs from rates:
    camera: frame drain time = frame_bits / rate_cam; late ratio = sigmoid((drain + base - D_v)/s)
            if rate_cam >= demand, else 1 (unstable queue).
    sensors: overload rho = demand / rate. FIFO with buffer B packets: queueing delay
             d = B*pkt_bits/rate when rho > 1, else small; AoI ~ d + (N_s / accepted_rate)/2.
             Head-drop limit L: d = L*pkt_bits/rate (old updates are discarded).
             freshness violation ~ fraction of time AoI > target (approximated with an exponential tail).
    control: priority class with ample guarantee -> miss ratio ~ measured RAN-only baseline.
 3. Ranking: predicted cost J (same weights as analyze_r2.py) per action; compare with the measured
    best action on held-out workloads: top-1 accuracy, regret of the predicted choice, Kendall tau.
"""
import argparse, csv, math, statistics as st
from collections import defaultdict

import json as _json
from pathlib import Path as _Path
_P = _json.loads((_Path(__file__).resolve().parent / "profiles.json").read_text())["services"]
PKT_S = _P["process_sensors"]["payload_bytes"] * 8                 # sensor update size in bits
FRAG = _P["camera_inspection"]["fragment_bytes"] * 8               # camera fragment bits
FPS = _P["camera_inspection"]["fps"]
D_V = _P["camera_inspection"]["frame_deadline_ms"] / 1000
AOI_T = _P["process_sensors"]["aoi_target_ms"] / 1000
B_FIFO = 1000                                                       # default leaf queue limit (packets)
W = {"control": 10.0, "camera": 3.0, "sensors": 1.0}

def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return math.nan

def htb_share(parent, classes):
    """classes: {q: (demand, rmin, rmax, prio)} -> {q: rate}. All in bit/s."""
    rate = {q: min(d, mn) for q, (d, mn, mx, pr) in classes.items()}
    left = max(0.0, parent - sum(rate.values()))
    for pr in sorted({c[3] for c in classes.values()}):
        group = [q for q, c in classes.items() if c[3] == pr]
        for _ in range(10):  # water-filling within the level
            want = {q: min(classes[q][0], classes[q][2]) - rate[q] for q in group}
            want = {q: v for q, v in want.items() if v > 1e-6}
            if not want or left <= 1e-6:
                break
            wsum = sum(classes[q][1] for q in want) or len(want)
            give = {q: min(want[q], left * (classes[q][1] or 1) / wsum) for q in want}
            for q, g in give.items():
                rate[q] += g
            left -= sum(give.values())
    return rate

def predict(row, eta, cam_base=0.03, cam_scale=0.01):
    """cam_base: frame delay outside N6 (s); cam_scale: sigmoid scale (s); both fitted on training data."""
    parent = fnum(row["parent_mbps"]) * 1e6
    cam_d = fnum(row["camera_mbps"]) * 1e6
    sen_d = fnum(row["n_sensors"]) * 10 * PKT_S
    classes = {
        1: (cam_d, fnum(row["q1_min"]), fnum(row["q1_max"]) * eta[1], 1),
        2: (_P["motion_control"]["payload_bytes"] * 8 / (_P["motion_control"]["cycle_ms"] / 1000), 1e6, 2e6, 0),
        3: (sen_d, fnum(row["q3_min"]), fnum(row["q3_max"]) * eta[3], 1),
    }
    r = htb_share(parent * eta[0], classes)
    # capacity available to a class = its share if its own demand were unlimited (others unchanged)
    def capacity(q):
        c = dict(classes); d, mn, mx, pr = c[q]; c[q] = (1e12, mn, mx, pr)
        return htb_share(parent * eta[0], c)[q]
    cap1, cap3 = capacity(1), capacity(3)
    r = dict(r); r["cap1"], r["cap3"] = cap1, cap3
    # camera
    if cam_d > cap1 * 0.98:
        cam_late = 1.0
    else:
        drain = (cam_d / FPS) / cap1
        z = (drain + cam_base - D_V) / cam_scale
        cam_late = 1 / (1 + math.exp(-max(-60.0, min(60.0, z))))
    # sensors
    rho = sen_d / max(cap3, 1)
    L = fnum(row["q3_leaf"]) if row.get("q3_leaf") not in ("", None) else B_FIFO
    svc = PKT_S / cap3                       # per-update service time
    full = L * svc                           # delay with a full buffer of L updates
    if rho < 1:
        d = min(full, rho / (2 * (1 - rho)) * svc)   # M/D/1 mean wait, capped by the buffer
    else:
        d = full
    accepted = min(sen_d, r[3])
    interval = fnum(row["n_sensors"]) * PKT_S / accepted    # per-sensor inter-delivery time
    aoi = d + svc + interval / 2 + 0.003
    # sawtooth: AoI ramps from (d+svc) to (d+svc+interval); fraction of time above the target
    lo = d + svc + 0.003
    viol = min(1.0, max(0.0, (lo + interval - AOI_T) / interval))
    return {"r1": r[1], "r3": r[3], "cap1": cap1, "cap3": cap3, "cam_late": cam_late, "aoi_mean_ms": aoi * 1000, "fresh_viol": viol, "ctrl_miss": 0.0}

def cost(k):
    return W["control"] * k["ctrl_miss"] + W["camera"] * k["cam_late"] + W["sensors"] * k["fresh_viol"]

def fit_eta(train):
    """Efficiency per class = measured bytes / predicted-at-eta=1 bytes, median over saturated cells."""
    eta = {0: 1.0, 1: 1.0, 3: 1.0}
    ratios = defaultdict(list)
    for r in train:
        p = predict(r, eta)
        dur = 9.0 + 4.0 + 4.0  # q*_mb are counted over the full run (~ duration + drain), approximate
        for q, key in ((1, "q1_mb"), (3, "q3_mb")):
            meas_bps = fnum(r[key]) * 8e6 / 15.0
            pred = p[f"r{q}"]
            if pred > 0 and not math.isnan(meas_bps):
                ratios[q].append(meas_bps / pred)
    for q in (1, 3):
        if ratios[q]:
            eta[q] = min(1.0, st.median(ratios[q]))
    return eta

def kendall(a, b):
    keys = list(a)
    c = d = 0
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            s = (a[keys[i]] - a[keys[j]]) * (b[keys[i]] - b[keys[j]])
            c += s > 0; d += s < 0
    return (c - d) / max(1, c + d)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("csv"); ap.add_argument("--holdout", default="parent_mbps=22,n_sensors=50")
    a = ap.parse_args()
    rows = [r for r in csv.DictReader(open(a.csv)) if r["status"] == "ok"]
    hold = dict(p.split("=") for p in a.holdout.split(","))
    is_hold = lambda r: all(r[k] == v for k, v in hold.items())
    train = [r for r in rows if not is_hold(r)]; test = [r for r in rows if is_hold(r)]
    eta = fit_eta(train)
    print(f"cells: train={len(train)} test={len(test)}; fitted efficiencies eta={ {k: round(v, 3) for k, v in eta.items()} }")
    # per-cell KPI prediction error (all cells, for a first look)
    errs = defaultdict(list)
    for r in rows:
        p = predict(r, eta)
        for k in ("cam_late", "fresh_viol"):
            errs[k].append(abs(p[k] - fnum(r[k])))
        errs["aoi_rel"].append(abs(p["aoi_mean_ms"] - fnum(r["aoi_mean_ms"])) / max(fnum(r["aoi_mean_ms"]), 1))
    print("mean abs error: " + ", ".join(f"{k}={st.mean(v):.3f}" for k, v in errs.items()))
    # ranking per workload
    by = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by[(r["camera_mbps"], r["n_sensors"], r["parent_mbps"])][r["action"]].append(r)
    for split, cond in (("train", lambda w: not all(dict(zip(("camera_mbps", "n_sensors", "parent_mbps"), w))[k] == v for k, v in hold.items())),
                        ("test", lambda w: all(dict(zip(("camera_mbps", "n_sensors", "parent_mbps"), w))[k] == v for k, v in hold.items()))):
        top1 = []; regrets = []; taus = []; rule_regrets = []; none_regrets = []
        for w_, acts in by.items():
            if not cond(w_) or len(acts) < 3 or "none" not in acts:
                continue
            meas = {an: st.mean(cost({k: fnum(r[k]) for k in ("ctrl_miss", "cam_late", "fresh_viol")}) for r in rs) for an, rs in acts.items()}
            pred = {an: cost(predict(rs[0], eta)) for an, rs in acts.items()}
            pbest = min(pred, key=pred.get); mbest = min(meas, key=meas.get)
            top1.append(meas[pbest] - meas[mbest] <= 0.05)       # within tolerance of the true best
            regrets.append(meas[pbest] - meas[mbest]); taus.append(kendall(pred, meas))
            # rule baseline: give the threatened class more capacity (sensors -> realloc_s_large)
            base = {k: st.mean(fnum(r[k]) for r in acts["none"]) for k in ("cam_late", "fresh_viol")}
            rule = "realloc_s_large" if base["fresh_viol"] > 0.10 and "realloc_s_large" in meas else "none"
            rule_regrets.append(meas[rule] - meas[mbest]); none_regrets.append(meas["none"] - meas[mbest])
        if top1:
            print(f"{split}: workloads={len(top1)} model_top1(regret<=0.05)={sum(top1)}/{len(top1)} "
                  f"regret model={st.mean(regrets):.3f} rule={st.mean(rule_regrets):.3f} no-action={st.mean(none_regrets):.3f} "
                  f"kendall_tau={st.mean(taus):.2f}")
        else:
            print(f"{split}: no workloads with >=3 actions yet")

if __name__ == "__main__":
    main()
