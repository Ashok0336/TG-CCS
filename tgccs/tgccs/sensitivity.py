#!/usr/bin/env python3
"""Sensitivity of TG-CCS decisions to the production-cost weights (paper Sec. 7, threats to validity).

  python -m tgccs.sensitivity <results.csv> [--cv 6] [--alpha 0.1] [--out sensitivity.md]

The weights w = (w_control, w_camera, w_sensors) express production priorities and are a modelling choice.
For each weight set the whole pipeline is re-run (fit, calibration, decisions on held-out workloads), and the
decisions are compared with those under the reference weights. Regret is measured with the weight set's OWN
cost, both against the unconstrained best action and against the best action that satisfies the measured
collateral constraint (the constrained problem's oracle), so each row answers: does TG-CCS still choose well, and how many decisions change, if the plant values
its services differently?
"""
import argparse, statistics as st

from .config import Params
from .data import load_rows
from .evaluate import run, cv_folds, merge_cv, R2_ACTIONS, clopper_pearson

WEIGHT_SETS = [
    ("reference (10, 3, 1)", {"control": 10.0, "camera": 3.0, "sensors": 1.0}),
    ("equal (1, 1, 1)", {"control": 1.0, "camera": 1.0, "sensors": 1.0}),
    ("control-dominant (30, 3, 1)", {"control": 30.0, "camera": 3.0, "sensors": 1.0}),
    ("camera-heavy (10, 10, 1)", {"control": 10.0, "camera": 10.0, "sensors": 1.0}),
    ("sensor-heavy (10, 3, 5)", {"control": 10.0, "camera": 3.0, "sensors": 5.0}),
    ("reversed (1, 3, 10)", {"control": 1.0, "camera": 3.0, "sensors": 10.0}),
]
SHOW = ["TG-CCS", "intuitive rule", "model only (no gate, no conformal, no pruning)", "learned policy (k-NN)"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", nargs="+"); ap.add_argument("--cv", type=int, default=6); ap.add_argument("--out")
    ap.add_argument("--actions", default="r2", choices=["r2"]); ap.add_argument("--alpha", type=float, default=None)
    a = ap.parse_args()
    rows = load_rows(a.csv)
    base_dec = None
    L = ["| weights (control, camera, sensors) | method | regret | regret vs best safe action | collateral harm | violation rate [95 % CI] | decisions changed vs reference | acted |",
         "|---|---|---|---|---|---|---|---|"]
    for label, w in WEIGHT_SETS:
        p = Params(weights=w, **({"alpha": a.alpha} if a.alpha else {}))
        out = merge_cv([run(rows, R2_ACTIONS, p, parts=pt, invariance=False) for pt in cv_folds(rows, R2_ACTIONS, a.cv)])
        res = out["results"]
        dec = {m: [d[3] for d in res[m]["decisions"]] for m in SHOW}
        if base_dec is None:
            base_dec = dec
        for m in SHOW:
            r = res[m]; k, n = sum(r["viol"]), len(r["viol"]); lo, hi = clopper_pearson(k, n)
            changed = st.mean(x != y for x, y in zip(dec[m], base_dec[m]))
            L.append(f"| {label} | {m} | {st.mean(r['regret']):.3f} | {st.mean(r['safe_regret']):.3f} | {st.mean(r['harm']):.3f} | {k / n:.3f} [{lo:.3f}, {hi:.3f}] | {changed:.2f} | {st.mean(r['acted']):.2f} |")
    text = "# TG-CCS sensitivity to the production-cost weights, %d-fold workload CV, alpha=%s\n\n" % (a.cv, a.alpha or Params().alpha) + "\n".join(L)
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")


if __name__ == "__main__":
    main()
