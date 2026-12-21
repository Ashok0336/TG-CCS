#!/usr/bin/env python3
"""Statistics promised in the results methodology (paper Sec. 7):
 - workload-clustered bootstrap 95 % CIs of mean regret and Wilcoxon signed-rank tests (TG-CCS vs each method,
   paired on the same test units), from evaluate.py --json outputs;
 - futile-action rate (chosen action cannot affect the threatened service);
 - RQ4 ranking quality: Kendall's tau between predicted and measured cost of all actions, and top-1 hit rate,
   per test unit of the 6-fold CV;
 - closed loop: time to recovery of the robot (first second after which its per-second miss ratio stays
   below 0.05 for 3 s).
  python -m tgccs.stats_extra --eval <name>=<json> ... --r3 <results.csv> --closed <dir> --out stats.md
"""
import argparse, json, random, statistics as st
from collections import defaultdict
from pathlib import Path
from scipy.stats import wilcoxon, kendalltau

from .actions import CATALOGUE, affects, enable_ran_actions
from .config import Params
from .data import load_rows
from .evaluate import cv_folds, mean_outcomes, measure
from .predictor import Predictor
from .selector import threatened_service
from . import SERVICES

TG = "TG-CCS"


def boot_ci(vals, groups, B=10000, seed=7):
    rnd = random.Random(seed)
    by = defaultdict(list)
    for v, g in zip(vals, groups):
        by[g].append(v)
    keys = list(by)
    ms = []
    for _ in range(B):
        s = [x for k in (rnd.choice(keys) for _ in keys) for x in by[k]]
        ms.append(sum(s) / len(s))
    ms.sort()
    return ms[int(0.025 * B)], ms[int(0.975 * B) - 1]


def eval_tables(name, path):
    d = json.load(open(path)); R = d["results"]
    t = R[TG]
    L = [f"\n### {name}\n", "| method | mean regret [95 % cluster-bootstrap CI] | Wilcoxon vs TG-CCS (p) | futile-action rate |", "|---|---|---|---|"]
    for m, r in R.items():
        groups = [x[0] for x in r["decisions"]]
        lo, hi = boot_ci(r["regret"], groups)
        if m == TG:
            p = "-"
        else:
            diff = [a - b for a, b in zip(r["regret"], t["regret"])]
            p = "identical" if all(abs(x) < 1e-12 for x in diff) else f"{wilcoxon(r['regret'], t['regret'], zero_method='zsplit').pvalue:.2g}"
        fut = [x for x in r["decisions"] if x[3] != "none" and x[2] and not affects(CATALOGUE[x[3]], x[2])]
        acted = [x for x in r["decisions"] if x[3] != "none"]
        fr = f"{len(fut)}/{len(acted)}" if acted else "-"
        L.append(f"| {m} | {st.mean(r['regret']):.3f} [{lo:.3f}, {hi:.3f}] | {p} | {fr} |")
    return L


def ranking(csv):
    p = Params(); rows = load_rows([csv]); acts = list(CATALOGUE)
    taus, hits, n = [], 0, 0
    for parts in cv_folds(rows, acts, 6):
        pr = Predictor().fit([o.row for u in parts["train"].values() for a, o in u.items() if not CATALOGUE[a].ran])
        pr.fit_ran(parts["train"], [a for a in acts if CATALOGUE[a].ran])
        truth = mean_outcomes(parts["test"])
        for (w, _), u in parts["test"].items():
            y0 = u["none"]; i0 = threatened_service(y0, p)
            pc = [pr.predicted_cost(pr.predict(w, a, y0), a, p, y0.breaches, y0.y["control"]) for a in acts]
            mc = [measure(truth[w], a, i0, p)[3] for a in acts]
            taus.append(kendalltau(pc, mc).statistic)
            best_m = min(mc)
            hits += mc[pc.index(min(pc))] <= best_m + 1e-9; n += 1
    return [f"\n### RQ4 ranking quality (R3-RAN, 6-fold CV, {n} test runs, {len(acts)} actions)\n",
            f"Kendall's tau (predicted vs measured cost): mean {st.mean(taus):.3f}, median {st.median(taus):.3f}, min {min(taus):.3f}; "
            f"top-1 hit rate (predicted best = measured best): {hits}/{n} = {hits / n:.2f}"]


def recovery(d):
    g = defaultdict(list)
    for f in sorted(Path(d).glob("*_result.json")):
        r = json.loads(f.read_text())
        lab = r["tag"][len(r["scenario"]) + 1: r["tag"].rfind("_r")]
        s = r["series"]; tt = None
        for i in range(len(s) - 2):
            if all(s[j]["control_miss"] is not None and s[j]["control_miss"] < 0.05 for j in (i, i + 1, i + 2)):
                tt = s[i]["t"]; break
        g[(r["scenario"], lab)].append(tt)
    L = ["\n### Closed loop: robot time to recovery (s from run start; '-' = not recovered)\n", "| scenario | policy | per run | median |", "|---|---|---|---|"]
    for (sc, lab), v in sorted(g.items()):
        ok = [x for x in v if x is not None]
        L.append(f"| {sc} | {lab} | {', '.join('-' if x is None else str(x) for x in v)} | {st.median(ok) if ok else '-'} |")
    return L


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--eval", nargs="*", default=[]); ap.add_argument("--r3"); ap.add_argument("--closed")
    ap.add_argument("--out"); a = ap.parse_args()
    enable_ran_actions()
    L = ["# Additional statistics (bootstrap CIs, Wilcoxon, futile actions, ranking, recovery)"]
    for e in a.eval:
        n, pth = e.split("=", 1); L += eval_tables(n, pth)
    if a.r3:
        L += ranking(a.r3)
    if a.closed:
        L += recovery(a.closed)
    text = "\n".join(L); print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")


if __name__ == "__main__":
    main()
