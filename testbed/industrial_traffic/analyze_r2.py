#!/usr/bin/env python3
"""Analyse the R2 counterfactual campaign.

  analyze_r2.py <results.csv> [--weights control=10,camera=3,sensors=1] [--out report.md]

Production cost of one cell (lower is better), from measured KPIs:
  J = w_c * (ctrl_miss + survival_breaches_per_min) + w_v * cam_late + w_s * fresh_viol
Default weights rank a machine stop above inspection quality above monitoring freshness;
they are a modelling choice, so a sensitivity sweep over weights is printed as well.

Outputs (per workload, aggregated over repetitions):
  - data quality: failed cells, cells per (workload, action), spread across repetitions
  - threatened service under "no action"
  - best action (lowest mean J) and its margin
  - rule baseline ("give the threatened class more capacity"): its regret and whether it caused
    collateral harm (another service's KPI worse than under no action by > HARM_EPS)
  - per-action mean regret across workloads
"""
import argparse, csv, itertools, math, statistics as st
from collections import defaultdict

HARM_EPS = 0.05       # absolute increase in a violation ratio counted as harm
THREAT = 0.10         # violation ratio above which a service is "threatened" under no action
RULE = {"sensors": "realloc_s_large", "camera": None, "control": None}

def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return math.nan

def cost(r, w, window_s=9.0):
    breaches_per_min = f(r["ctrl_breaches"]) / (window_s / 60)
    return w["control"] * (f(r["ctrl_miss"]) + breaches_per_min) + w["camera"] * f(r["cam_late"]) + w["sensors"] * f(r["fresh_viol"])

def mean_ci(xs):
    xs = [x for x in xs if not math.isnan(x)]
    if not xs:
        return math.nan, math.nan
    m = st.mean(xs)
    if len(xs) < 2:
        return m, math.nan
    return m, 1.96 * st.stdev(xs) / math.sqrt(len(xs))

def analyse(rows, w):
    ok = [r for r in rows if r["status"] == "ok"]
    cells = defaultdict(list)
    for r in ok:
        cells[(r["camera_mbps"], r["n_sensors"], r["parent_mbps"]), r["action"]].append(r)
    workloads = sorted({k[0] for k in cells}, key=lambda t: tuple(map(float, t)))
    out = []
    for wl in workloads:
        acts = {a: rs for (w_, a), rs in cells.items() if w_ == wl}
        if "none" not in acts:
            continue
        J = {a: mean_ci([cost(r, w) for r in rs]) for a, rs in acts.items()}
        kpi = {a: {k: st.mean(f(r[k]) for r in rs) for k in ("ctrl_miss", "cam_late", "fresh_viol", "aoi_mean_ms")} for a, rs in acts.items()}
        base = kpi["none"]
        threatened = [s for s, k in (("control", "ctrl_miss"), ("camera", "cam_late"), ("sensors", "fresh_viol")) if base[k] > THREAT]
        best = min(J, key=lambda a: J[a][0])
        target = next((s for s in threatened if RULE.get(s)), None)
        rule_action = RULE[target] if target else None
        rule_info = None
        if rule_action and rule_action in kpi:
            harm = {s: kpi[rule_action][k] - base[k] for s, k in (("control", "ctrl_miss"), ("camera", "cam_late"), ("sensors", "fresh_viol"))}
            # collateral = any service other than the one the action targets got worse than under no action
            collateral = {s: round(d, 3) for s, d in harm.items() if s != target and d > HARM_EPS}
            rule_info = {"action": rule_action, "regret": J[rule_action][0] - J[best][0], "collateral": collateral}
        out.append({"workload": wl, "n_actions": len(acts), "reps": {a: len(rs) for a, rs in acts.items()},
                    "threatened": threatened, "best": best, "J": J, "kpi": kpi, "rule": rule_info})
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv"); ap.add_argument("--weights", default="control=10,camera=3,sensors=1"); ap.add_argument("--out")
    a = ap.parse_args()
    w = {k: float(v) for k, v in (p.split("=") for p in a.weights.split(","))}
    rows = list(csv.DictReader(open(a.csv)))
    lines = []
    p = lines.append
    failed = [r for r in rows if r["status"] != "ok"]
    p(f"# R2 analysis\n\ncells: {len(rows)} total, {len(rows) - len(failed)} ok, {len(failed)} failed; weights {w}\n")
    res = analyse(rows, w)
    complete = [x for x in res if x["n_actions"] >= 9]
    p(f"workloads with a 'none' baseline: {len(res)}; with all 9 actions: {len(complete)}\n")
    p("| workload (cam Mbit/s, sensors, N6 Mbit/s) | threatened | best action (J) | rule action | rule regret | rule collateral harm |")
    p("|---|---|---|---|---|---|")
    harmed = 0; ruled = 0
    for x in res:
        r = x["rule"]
        if r:
            ruled += 1; harmed += bool(r["collateral"])
        regret = f"{r['regret']:.2f}" if r else "-"
        p(f"| {x['workload']} | {','.join(x['threatened']) or '-'} | {x['best']} ({x['J'][x['best']][0]:.2f}) | "
          f"{r['action'] if r else '-'} | {regret} | {r['collateral'] if r else '-'} |")
    p(f"\n**Rule baseline caused collateral harm in {harmed} of {ruled} workloads where it applies.**\n")
    regrets = defaultdict(list)
    for x in complete:
        jb = x["J"][x["best"]][0]
        for act, (m, _) in x["J"].items():
            regrets[act].append(m - jb)
    if regrets:
        p("| action | mean regret over complete workloads | times best |")
        p("|---|---|---|")
        bestc = defaultdict(int)
        for x in complete:
            bestc[x["best"]] += 1
        for act, rs in sorted(regrets.items(), key=lambda kv: st.mean(kv[1])):
            p(f"| {act} | {st.mean(rs):.3f} | {bestc[act]} |")
    # weight sensitivity: does the best action change?
    p("\n## Sensitivity of the best action to production weights\n")
    grid = [dict(control=c, camera=v, sensors=s) for c, v, s in itertools.product((5, 10, 20), (1, 3, 10), (1, 3))]
    changes = 0; total = 0
    for g in grid:
        rg = {tuple(y["workload"]): y["best"] for y in analyse(rows, g) if y["n_actions"] >= 9}
        r0 = {tuple(y["workload"]): y["best"] for y in complete}
        for k in r0:
            total += 1; changes += rg.get(k) != r0[k]
    if total:
        p(f"best action differs from the default-weight choice in {changes} of {total} (workload, weight) pairs\n")
    text = "\n".join(lines)
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")

if __name__ == "__main__":
    main()
