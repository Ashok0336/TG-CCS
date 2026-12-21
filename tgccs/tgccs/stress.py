#!/usr/bin/env python3
"""Stress test of the collateral-safety guarantee with deliberately degraded predictors.

A good model rarely harms other services, so it cannot show the safety test at work. Here the predictor
is degraded in controlled ways (after fitting on the training workloads), the conformal quantile is
calibrated FOR THAT degraded predictor, and we compare the model-only choice with TG-CCS.
Expected: model-only harms other services; TG-CCS keeps the violation rate <= alpha, at a regret cost.

  python -m tgccs.stress <results.csv> [--cv 6] [--actions r2|ran] [--out stress.md]

--actions ran (R3-RAN campaign): all 19 actions; every predictor also fits the RAN effects (as freeze()), and
two RAN degradations are added (defined 2026-12-14 before any stress result on R3-RAN was seen).
"""
import argparse, statistics as st
from .config import Params
from .data import load_rows, build_units
from .actions import CATALOGUE, enable_ran_actions
from .evaluate import run, cv_folds, merge_cv, R2_ACTIONS
from .predictor import Predictor

DEGRADATIONS = {
    "fitted (reference)": lambda pr: pr,
    "capacity over-estimated 30% (eta=1.3)": lambda pr: setattr(pr, "eta", {0: 1.3, 1: 1.3, 3: 1.3}) or pr,
    "capacity under-estimated 30% (eta=0.7)": lambda pr: setattr(pr, "eta", {0: 0.7, 1: 0.7, 3: 0.7}) or pr,
    "camera delay outside N6 ignored (d_v0=0)": lambda pr: setattr(pr, "cam_base", 0.0) or pr,
    "camera delay outside N6 doubled (d_v0=0.06)": lambda pr: setattr(pr, "cam_base", 0.06) or pr,
}


def _ran_camera_ignored(pr):
    """RAN error: the camera side effect of every RAN policy is predicted as zero."""
    for e in pr.ran_effects.values():
        e["camera"] = 0.0
    return pr


def _ran_optimistic(pr):
    """RAN error: RAN effects 50 % too optimistic (improvements 1.5x larger, harms halved): e -> e - 0.5|e|."""
    for e in pr.ran_effects.values():
        for i in ("control", "camera", "sensors"):
            e[i] = e[i] - 0.5 * abs(e[i])
    return pr


RAN_DEGRADATIONS = {
    "RAN: camera side effect ignored": _ran_camera_ignored,
    "RAN: effects 50% too optimistic": _ran_optimistic,
}


def _fit(train_rows, actions):
    """N6/application model on non-RAN rows; RAN effects on top of it (same as freeze() and evaluate.run)."""
    pr = Predictor().fit([r for r in train_rows if not CATALOGUE[r["action"]].ran])
    ran = [a for a in actions if CATALOGUE[a].ran]
    if ran:
        pr.fit_ran(build_units(train_rows), ran)
    return pr


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("csv", nargs="+"); ap.add_argument("--cv", type=int, default=6)
    ap.add_argument("--actions", default="r2", choices=["r2", "ran"])
    ap.add_argument("--epsilon", type=float, default=0.3); ap.add_argument("--alpha", type=float, default=0.1); ap.add_argument("--out")
    a = ap.parse_args()
    rows = load_rows(a.csv)
    if a.actions == "ran":
        enable_ran_actions()
        actions = list(CATALOGUE)
        degradations = {**DEGRADATIONS, **RAN_DEGRADATIONS}
    else:
        actions, degradations = R2_ACTIONS, DEGRADATIONS
    p = Params(alpha=a.alpha, epsilon={"control": a.epsilon, "camera": a.epsilon, "sensors": a.epsilon})
    L = [f"# Stress test: degraded predictors (epsilon={a.epsilon}, alpha={a.alpha}, {a.cv}-fold workload CV)\n",
         "Regret and harm use the expected (mean over repetitions) outcome; 'violation (theorem)' uses the same-run",
         "outcome that Theorem thm:safety bounds by alpha.\n",
         "| predictor | method | regret | collateral harm | violation (mean outcome) | violation (theorem, same-run) | acted | conformal q | test coverage |",
         "|---|---|---|---|---|---|---|---|---|"]
    for name, degrade in degradations.items():
        mk = lambda tr, d=degrade: d(_fit(tr, actions))
        out = merge_cv([run(rows, actions, p, parts=pt, invariance=False, make_predictor=mk) for pt in cv_folds(rows, actions, a.cv)])
        same = merge_cv([run(rows, actions, p, parts=pt, invariance=False, make_predictor=mk, truth_mode="unit")
                         for pt in cv_folds(rows, actions, a.cv)])
        for m in ("intuitive rule", "intuitive rule (with RAN grant)", "model only (no gate, no conformal, no pruning)",
                  "per-action conformal gate (OpenTwin-style)", "per-action conformal + gate + pruning", "TG-CCS"):
            r = out["results"][m]
            q = f"{out['q']:.3f}" if m == "TG-CCS" else "-"
            cov = f"{out['coverage_test']:.2f}" if m == "TG-CCS" else "-"
            v_same = st.mean(same["results"][m]["viol"])
            L.append(f"| {name} | {m} | {st.mean(r['regret']):.3f} | {st.mean(r['harm']):.3f} | {st.mean(r['viol']):.3f} | {v_same:.3f} | {st.mean(r['acted']):.2f} | {q} | {cov} |")
    text = "\n".join(L)
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")


if __name__ == "__main__":
    main()
