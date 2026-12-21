#!/usr/bin/env python3
"""Sensitivity of TG-CCS to the collateral tolerance epsilon and the risk level alpha (workload cross-validation).

  python -m tgccs.sweep <results.csv> [--cv 6] [--actions r2|ran] [--out sweep.md]

--actions ran (R3-RAN): all 19 actions, RAN effects fitted in every fold (evaluate.run), epsilon extended to
0.4/0.5, and the same-run violation rate (the quantity Theorem thm:safety bounds by alpha) is reported next
to the violation of the mean outcome.
"""
import argparse, statistics as st
from .config import Params
from .data import load_rows
from .actions import CATALOGUE, enable_ran_actions
from .evaluate import run, cv_folds, merge_cv, R2_ACTIONS

MO = "model only (no gate, no conformal, no pruning)"
PA = "per-action conformal gate (OpenTwin-style)"
RR = "intuitive rule (with RAN grant)"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("csv", nargs="+"); ap.add_argument("--cv", type=int, default=6); ap.add_argument("--out")
    ap.add_argument("--actions", default="r2", choices=["r2", "ran"])
    a = ap.parse_args()
    rows = load_rows(a.csv)
    if a.actions == "ran":
        enable_ran_actions()
        actions, epss, same_run = list(CATALOGUE), (0.05, 0.1, 0.2, 0.3, 0.4, 0.5), True
    else:
        actions, epss, same_run = R2_ACTIONS, (0.05, 0.1, 0.2, 0.3), False
    L = ["| epsilon | alpha | q | test coverage | TG-CCS regret | TG-CCS violation (mean) | TG-CCS violation (same-run) | acted "
         "| rule regret | rule violation | model-only regret | model-only violation (mean) | model-only violation (same-run) "
         "| per-action regret | per-action violation (mean) | per-action violation (same-run) | RAN-rule regret | RAN-rule violation (mean) | RAN-rule violation (same-run) |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for eps in epss:
        for alpha in (0.05, 0.1, 0.2):
            p = Params(alpha=alpha, epsilon={"control": eps, "camera": eps, "sensors": eps})
            folds = list(cv_folds(rows, actions, a.cv))
            out = merge_cv([run(rows, actions, p, parts=pt, invariance=False) for pt in folds])
            r = out["results"]; t, ru, m, pa, rr = r["TG-CCS"], r["intuitive rule"], r[MO], r[PA], r[RR]
            ts = ms = ps = rs = "-"
            if same_run:
                s = merge_cv([run(rows, actions, p, parts=pt, invariance=False, truth_mode="unit") for pt in folds])["results"]
                ts, ms = f"{st.mean(s['TG-CCS']['viol']):.3f}", f"{st.mean(s[MO]['viol']):.3f}"
                ps, rs = f"{st.mean(s[PA]['viol']):.3f}", f"{st.mean(s[RR]['viol']):.3f}"
            L.append(f"| {eps} | {alpha} | {out['q']:.3f} | {out['coverage_test']:.2f} | {st.mean(t['regret']):.3f} | {st.mean(t['viol']):.3f} | {ts} | "
                     f"{st.mean(t['acted']):.2f} | {st.mean(ru['regret']):.3f} | {st.mean(ru['viol']):.3f} | {st.mean(m['regret']):.3f} | {st.mean(m['viol']):.3f} | {ms} | "
                     f"{st.mean(pa['regret']):.3f} | {st.mean(pa['viol']):.3f} | {ps} | {st.mean(rr['regret']):.3f} | {st.mean(rr['viol']):.3f} | {rs} |")
            print(L[-1], flush=True)
    text = "\n".join(L)
    if a.out:
        open(a.out, "w").write(f"# TG-CCS sensitivity (epsilon, alpha), {a.cv}-fold workload CV, actions={a.actions}\n\n" + text + "\n")


if __name__ == "__main__":
    main()
