#!/usr/bin/env python3
"""R4 campaign analysis: every number of the revised Results section (supervisor comments 1-9).

  python -m tgccs.r4_analysis <run_dir> [--out results_r4.md] [--json results_r4.json] [--quick]

<run_dir> is the campaign_r4.py output (results.csv, w/<workload_id>/telemetry). Settings are the registry
defaults fixed before the campaign (epsilon 0.3, alpha 0.1, 6-fold workload CV, seed unchanged); the cost uses the
ratio scale (every term a violation ratio per window).

Sections
  A  healthy start: no-action outcome per disturbance; share of decisions in which collateral harm was possible
  B  RQ1 collateral harm of each action on services that were healthy before it
  C  RQ2 where the delay arises (telemetry) and which domain's actions fix the threatened service
  D  decision quality, 6-fold CV: regret (overall and per service), harm, safety violations, workload-level tests
  E  the telemetry gate: decisions it changes and what that is worth
  F  coverage of the conformal quantile (runs and workloads as units)
  G  tolerance / risk-level sweep        H  degraded predictors        I  prediction accuracy (RQ4)
"""
import argparse, json, statistics as st
from collections import defaultdict
from pathlib import Path

from scipy.stats import wilcoxon, kendalltau

from . import SERVICES
from .actions import CATALOGUE, affects
from .config import Params
from .data import load_rows, build_units, load_segment_shares_r4
from .evaluate import run, cv_folds, confirm_parts, merge_cv, mean_outcomes, clopper_pearson, measure, setup_r4, METHODS
from .predictor import Predictor
from .selector import threatened_service
from .gate import dominant_segment

TG, MO, PA, RU, KN = ("TG-CCS", "model only (no gate, no conformal)", "per-action conformal gate (OpenTwin-style)",
                      "intuitive rule", "learned policy (k-NN)")
HEALTHY = 0.05          # a service counts as healthy when its violation ratio is at most 5 %


def ci(k, n):
    lo, hi = clopper_pearson(k, n)
    return f"{k}/{n} = {k / n:.2f} [{lo:.2f}, {hi:.2f}]" if n else "-"


def domain(a):
    c = CATALOGUE[a]
    if a == "none":
        return "none"
    n6 = c.uses_realloc or c.uses_discard
    if c.ran and (n6 or c.uses_app):
        return "cross-domain"
    if c.ran:
        return "RAN"
    if c.uses_app and n6:
        return "N6 + application"
    if c.uses_app:
        return "application"
    return "N6"


def workload_means(units):
    acc = defaultdict(lambda: defaultdict(list))
    for (w, _), u in units.items():
        for a, o in u.items():
            acc[w][a].append(o)
    return {w: {a: {i: st.mean(o.y[i] for o in os) for i in SERVICES} for a, os in by.items()} for w, by in acc.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir"); ap.add_argument("--out"); ap.add_argument("--json"); ap.add_argument("--quick", action="store_true")
    ap.add_argument("--cv", type=int, default=6)
    ap.add_argument("--cal-frac", type=float, default=1 / 3,
                    help="share of the non-test workloads used for calibration (pre-specified: 1/3)")
    ap.add_argument("--train-run-dir", help="confirmatory mode (R5 pre-registration): fit and calibrate on this "
                    "campaign only (seeded split, --cal-frac), test on every workload of run_dir")
    a = ap.parse_args()
    setup_r4()
    rows = load_rows([str(Path(a.run_dir) / "results.csv")])
    actions = list(CATALOGUE)
    shares = load_segment_shares_r4(a.run_dir, rows)
    confirm = bool(a.train_run_dir)
    if confirm:
        rows_tr = load_rows([str(Path(a.train_run_dir) / "results.csv")])
        shares = {**load_segment_shares_r4(a.train_run_dir, rows_tr), **shares}
    p = Params(cost_scale="ratio")
    units = {k: u for k, u in build_units(rows).items() if all(x in u for x in actions)}
    dist = {}
    for r in rows:
        from .data import workload_of
        dist[workload_of(r)] = r["disturbance"]
    W = sorted({w for (w, _) in units}, key=lambda w: (dist[w], w.label()))
    lab = {w.label(): w for w in W}
    M = workload_means(units)
    L, J = [], {}
    L.append(("# R5 confirmatory test (models fitted and calibrated on the training campaign only)\n\n" if confirm else "# R4 results\n\n") + f"{len(rows)} ok rows, {len(units)} complete units, {len(W)} workloads, {len(actions)} actions; "
             f"epsilon={p.epsilon['camera']}, alpha={p.alpha}, cost scale = ratio, weights {p.weights}; calibration share of non-test workloads {a.cal_frac:.2f}.\n")

    # ---------------------------------------------------------------- A healthy start
    L += ["## A. No-action state per disturbance (mean violation ratio over workloads and repetitions)\n",
          "| disturbance | workloads | robot miss | camera late | sensor violation | threatened service (runs) | harm possible |",
          "|---|---|---|---|---|---|---|"]
    for d in sorted(set(dist[w] for w in W)):
        ws = [w for w in W if dist[w] == d]
        us = [(w, u) for (w, _), u in units.items() if w in ws]
        thr = defaultdict(int); hp = 0
        for w, u in us:
            i0 = threatened_service(u["none"], p); thr[i0 or "none"] += 1
            hp += any(u["none"].y[i] <= 1 - p.epsilon[i] for i in SERVICES if i != i0)
        L.append(f"| {d} | {len(ws)} | " + " | ".join(f"{st.mean(M[w]['none'][i] for w in ws):.3f}" for i in SERVICES)
                 + f" | {dict(thr)} | {hp}/{len(us)} |")

    # ---------------------------------------------------------------- B collateral harm
    L += ["\n## B. RQ1: collateral harm on services that were healthy before the action (workload means)\n",
          "Harm = the healthy service's violation ratio rises by more than 0.10 (noticeable) / more than epsilon (beyond tolerance).\n",
          "| action | domain | fixes the threatened service (viol. falls by > 0.10) | healthy service harmed > 0.10 | harmed > epsilon |",
          "|---|---|---|---|---|"]
    rq1 = {}
    for x in actions:
        if x == "none":
            continue
        fix = harm1 = harme = nfix = nh = 0
        for w in W:
            y0, y = M[w]["none"], M[w][x]
            i0 = max(SERVICES, key=lambda i: y0[i])
            if y0[i0] > HEALTHY:
                nfix += 1; fix += (y0[i0] - y[i0]) > 0.10
            for i in SERVICES:
                if i != i0 and y0[i] <= HEALTHY and affects(CATALOGUE[x], i):
                    nh += 1; harm1 += (y[i] - y0[i]) > 0.10; harme += (y[i] - y0[i]) > p.epsilon[i]
        rq1[x] = dict(fix=(fix, nfix), harm10=(harm1, nh), harm_eps=(harme, nh))
        L.append(f"| {x} | {domain(x)} | {ci(fix, nfix)} | {ci(harm1, nh)} | {ci(harme, nh)} |")
    J["rq1"] = rq1

    # ---------------------------------------------------------------- C domain
    L += ["\n## C. RQ2: where the threatened service's delay arises and which domain fixes it\n",
          "| disturbance | threatened | telemetry share RAN / UPF / N6 (mean) | dominant segment (workloads) | best reachable violation per domain: N6 / application / RAN / cross-domain |",
          "|---|---|---|---|---|"]
    for d in sorted(set(dist[w] for w in W)):
        ws = [w for w in W if dist[w] == d]
        i0 = max(SERVICES, key=lambda i: st.mean(M[w]["none"][i] for w in ws))
        sh = [shares[(w, "none")][i0] for w in ws if (w, "none") in shares and i0 in shares[(w, "none")]]
        segs = " / ".join(f"{st.mean(s.get(g, 0) for s in sh):.2f}" for g in ("RAN", "UPF", "N6")) if sh else "-"
        dom = defaultdict(int)
        for s in sh:
            dom[dominant_segment(s)] += 1
        best = []
        for dm in ("N6", "application", "RAN", "cross-domain"):
            grp = {"N6": ("N6",), "application": ("application", "N6 + application"), "RAN": ("RAN",), "cross-domain": ("cross-domain",)}[dm]
            xs = [x for x in actions if domain(x) in grp]
            best.append(f"{st.mean(min(M[w][x][i0] for x in xs) for w in ws):.2f}" if xs else "-")
        L.append(f"| {d} | {i0} | {segs} | {dict(dom)} | {' / '.join(best)} |")

    # ---------------------------------------------------------------- D decision quality
    if confirm:
        folds = [confirm_parts(rows_tr, rows, actions, cal_frac=a.cal_frac)]
        rows_run = rows_tr + rows
        design = (f"confirmatory: {len({w for (w, _) in folds[0]['train']})} training / "
                  f"{len({w for (w, _) in folds[0]['calibration']})} calibration workloads from the training campaign, "
                  f"{len({w for (w, _) in folds[0]['test']})} new test workloads")
    else:
        folds = list(cv_folds(rows, actions, a.cv, cal_frac=a.cal_frac))
        rows_run = rows
        design = f"{a.cv}-fold workload CV"
    out = merge_cv([run(rows_run, actions, p, shares, parts=pt) for pt in folds])
    same = merge_cv([run(rows_run, actions, p, shares, parts=pt, truth_mode="unit", invariance=False) for pt in folds])
    R, S = out["results"], same["results"]
    L += [f"\n## D. Decision quality, {design} ({out['n_units']['test']} test runs)\n",
          "Regret/harm use the mean outcome over repetitions; 'safety violation (same run)' is the event Theorem 1 bounds by alpha.\n",
          "| method | acted | mean regret | regret when acted | regret when not acted | collateral harm | safety violation (mean outcome) | safety violation (same run) [95 % CI] |",
          "|---|---|---|---|---|---|---|---|"]
    for m, r in R.items():
        acted = [g for g, x in zip(r["regret"], r["acted"]) if x]; idle = [g for g, x in zip(r["regret"], r["acted"]) if not x]
        k, n = sum(S[m]["viol"]), len(S[m]["viol"])
        L.append(f"| {m} | {st.mean(r['acted']):.2f} | {st.mean(r['regret']):.3f} | {st.mean(acted) if acted else float('nan'):.3f} | "
                 f"{st.mean(idle) if idle else float('nan'):.3f} | {st.mean(r['harm']):.3f} | {st.mean(r['viol']):.3f} | {ci(k, n)} |")
    L += ["\n### Per-service outcome of the chosen action (mean violation; regret = chosen minus cost-optimal action)\n",
          "| method | robot miss | camera late | sensor violation | robot regret | camera regret | sensor regret | harm possible |",
          "|---|---|---|---|---|---|---|---|"]
    for m, r in R.items():
        L.append(f"| {m} | " + " | ".join(f"{st.mean(r['svc_viol_' + i]):.3f}" for i in SERVICES) + " | "
                 + " | ".join(f"{st.mean(r['svc_regret_' + i]):+.3f}" for i in SERVICES) + f" | {st.mean(r['harm_possible']):.2f} |")
    # workload-level paired tests (each workload is in exactly one test fold)
    def per_w(r, key="regret"):
        g = defaultdict(list)
        for d_, v in zip(r["decisions"], r[key]):
            g[d_[0]].append(v)
        return {k: st.mean(v) for k, v in g.items()}
    tw = per_w(R[TG])
    L += ["\n### Futile actions (chosen action does not reduce the threatened service's violation by > 0.10)\n",
          "| method | futile / acted |", "|---|---|"]
    for m, r in R.items():
        ac = [d_ for d_ in r["decisions"] if d_[3] != "none"]
        L.append(f"| {m} | {sum(_futile(d_, M, lab) for d_ in ac)}/{len(ac)} |")
    L += ["\n### TG-CCS vs each method, workloads as units (Wilcoxon signed-rank on per-workload mean regret)\n",
          "| method | workloads where TG-CCS regret is lower / equal / higher | p (two-sided) |", "|---|---|---|"]
    for m, r in R.items():
        if m == TG:
            continue
        ow = per_w(r); ks = sorted(tw)
        diff = [tw[k] - ow[k] for k in ks]
        lo, eq, hi = sum(x < -1e-9 for x in diff), sum(abs(x) <= 1e-9 for x in diff), sum(x > 1e-9 for x in diff)
        pv = "identical" if lo + hi == 0 else f"{wilcoxon([tw[k] for k in ks], [ow[k] for k in ks], zero_method='zsplit').pvalue:.3g}"
        L.append(f"| {m} | {lo} / {eq} / {hi} | {pv} |")
    if confirm:
        # pre-registered E2: safety violations per workload (a workload is violated if any repetition is)
        L += ["\n### E2. Same-run safety violations, runs and workloads as units\n",
              "| method | runs violated | workloads violated |", "|---|---|---|"]
        e2 = {}
        for m, r in S.items():
            g = defaultdict(bool)
            for d_, v in zip(r["decisions"], r["viol"]):
                g[d_[0]] |= bool(v)
            e2[m] = dict(runs=[sum(r["viol"]), len(r["viol"])], workloads=[sum(g.values()), len(g)])
            L.append(f"| {m} | {ci(sum(r['viol']), len(r['viol']))} | {ci(sum(g.values()), len(g))} |")
        J["e2"] = e2
        # pre-registered E3: Holm over the four primary comparisons, for both TG-CCS versions
        L += ["\n### E3. Regret, TG-CCS vs the four primary baselines (Wilcoxon, Holm-corrected over the four)\n",
              "| TG-CCS version | baseline | mean regret TG-CCS / baseline | lower / equal / higher | p | p (Holm) | significant |",
              "|---|---|---|---|---|---|---|"]
        e3 = []
        for tgv in (TG, "TG-CCS (workload-level quantile)"):
            if tgv not in R:
                continue
            tv = per_w(R[tgv]); rows3 = []
            for m in (RU, MO, KN, PA):
                ow = per_w(R[m]); ks = sorted(tv)
                diff = [tv[k] - ow[k] for k in ks]
                lo, eq, hi = sum(x < -1e-9 for x in diff), sum(abs(x) <= 1e-9 for x in diff), sum(x > 1e-9 for x in diff)
                pv = 1.0 if lo + hi == 0 else wilcoxon([tv[k] for k in ks], [ow[k] for k in ks], zero_method="zsplit").pvalue
                rows3.append([m, st.mean(tv.values()), st.mean(ow.values()), lo, eq, hi, pv])
            order = sorted(range(len(rows3)), key=lambda j: rows3[j][6]); adj = [0.0] * len(rows3); run_max = 0.0
            for rank, j in enumerate(order):
                run_max = max(run_max, min(1.0, (len(rows3) - rank) * rows3[j][6])); adj[j] = run_max
            for j, (m, a1, a2, lo, eq, hi, pv) in enumerate(rows3):
                sig = "yes, TG-CCS lower" if adj[j] < 0.05 and a1 < a2 else ("yes, TG-CCS higher" if adj[j] < 0.05 else "no")
                L.append(f"| {tgv} | {m} | {a1:.3f} / {a2:.3f} | {lo} / {eq} / {hi} | {pv:.3g} | {adj[j]:.3g} | {sig} |")
                e3.append(dict(tg=tgv, baseline=m, regret_tg=a1, regret_base=a2, lower=lo, equal=eq, higher=hi, p=pv, p_holm=adj[j]))
        J["e3"] = e3
    J["cv"] = {m: {k: (st.mean(v) if k in ("regret", "harm", "viol", "acted", "J", "safe_regret") else None) for k, v in r.items()} for m, r in R.items()}
    J["cv_same_run_viol"] = {m: st.mean(r["viol"]) for m, r in S.items()}

    # ---------------------------------------------------------------- E gate
    L += ["\n## E. The telemetry gate (comment 1): decisions it changes\n",
          "| pair | test runs where the decision differs | regret with gate / without (those runs) | collateral harm with / without | futile actions with / without |",
          "|---|---|---|---|---|"]
    for with_, without in ((TG, "TG-CCS without gate"), ("per-action conformal + gate", PA)):
        if with_ not in R or without not in R:
            continue
        a_, b_ = R[with_], R[without]
        idx = [k for k, (x, y) in enumerate(zip(a_["decisions"], b_["decisions"])) if x[3] != y[3]]
        fut = lambda r: sum(1 for k in idx if _futile(r["decisions"][k], M, lab))
        if idx:
            L.append(f"| {with_} vs {without} | {len(idx)}/{len(a_['decisions'])} | {st.mean(a_['regret'][k] for k in idx):.3f} / "
                     f"{st.mean(b_['regret'][k] for k in idx):.3f} | {st.mean(a_['harm'][k] for k in idx):.3f} / {st.mean(b_['harm'][k] for k in idx):.3f} | "
                     f"{fut(a_)} / {fut(b_)} |")
        else:
            L.append(f"| {with_} vs {without} | 0/{len(a_['decisions'])} | - | - | - |")
    by_d = defaultdict(lambda: [0, 0])
    for x, y in zip(R[TG]["decisions"], R["TG-CCS without gate"]["decisions"]):
        d_ = next(dist[w] for w in W if w.label() == x[0]); by_d[d_][1] += 1; by_d[d_][0] += x[3] != y[3]
    L.append("\nDecisions changed by the gate per disturbance: " + "; ".join(f"{k}: {v[0]}/{v[1]}" for k, v in sorted(by_d.items())))

    # ---------------------------------------------------------------- F coverage
    k, n = out["cover_counts"]; wu = out["workload_units"]; kw, nw = wu["cover_counts"]
    L += ["\n## F. Coverage of the conformal quantile\n",
          f"runs as units: {ci(k, n)} (target >= {1 - p.alpha:.2f}); mean q = {out['q']:.3f}; calibration runs per fold = {out['n_cal']:.1f}  ",
          f"workloads as units (score = max over repetitions): calibration workloads per fold = {wu['n_cal']:.1f}, mean q_w = {wu['q']:.3f}, "
          f"test coverage {ci(kw, nw)}"]
    J["coverage"] = {"runs": [k, n], "workloads": [kw, nw], "q": out["q"], "q_w": wu["q"], "n_cal_w": wu["n_cal"]}

    if not a.quick:
        # ---------------------------------------------------------------- G sweep
        L += ["\n## G. Tolerance epsilon x risk level alpha (6-fold CV)\n",
              "| epsilon | alpha | q | coverage | method | regret | acted | violation (mean) | violation (same run) |",
              "|---|---|---|---|---|---|---|---|---|"]
        sweep = []
        for eps in (0.1, 0.2, 0.3, 0.4):
            for al in (0.05, 0.1, 0.2):
                pp = Params(cost_scale="ratio", alpha=al, epsilon={i: eps for i in SERVICES})
                o = merge_cv([run(rows_run, actions, pp, shares, parts=pt, invariance=False) for pt in folds])
                s = merge_cv([run(rows_run, actions, pp, shares, parts=pt, invariance=False, truth_mode="unit") for pt in folds])
                for m in (TG, MO, PA, RU, KN):
                    r = o["results"][m]; vs = st.mean(s["results"][m]["viol"])
                    sweep.append(dict(eps=eps, alpha=al, method=m, regret=st.mean(r["regret"]), acted=st.mean(r["acted"]),
                                      viol=st.mean(r["viol"]), viol_same=vs, q=o["q"], cov=o["coverage_test"]))
                    L.append(f"| {eps} | {al} | {o['q']:.3f} | {o['coverage_test']:.2f} | {m} | {st.mean(r['regret']):.3f} | "
                             f"{st.mean(r['acted']):.2f} | {st.mean(r['viol']):.3f} | {vs:.3f} |")
                print(f"sweep eps={eps} alpha={al} done", flush=True)
        J["sweep"] = sweep
        within = defaultdict(int)
        for x in sweep:
            within[x["method"]] += x["viol_same"] <= x["alpha"]
        L.append("\nSettings (of 12) with same-run violation <= alpha: " + "; ".join(f"{m}: {v}" for m, v in within.items()))

        # ---------------------------------------------------------------- H stress
        from .stress import DEGRADATIONS, RAN_DEGRADATIONS, _fit
        L += ["\n## H. Degraded predictors (epsilon 0.3, alpha 0.1)\n",
              "| predictor | method | regret | violation (mean) | violation (same run) | acted |", "|---|---|---|---|---|---|"]
        stress = []
        for name, deg in {**DEGRADATIONS, **RAN_DEGRADATIONS}.items():
            mk = lambda tr, d=deg: d(_fit(tr, actions))
            o = merge_cv([run(rows_run, actions, p, shares, parts=pt, invariance=False, make_predictor=mk) for pt in folds])
            s = merge_cv([run(rows_run, actions, p, shares, parts=pt, invariance=False, make_predictor=mk, truth_mode="unit") for pt in folds])
            for m in (TG, MO, PA, RU):
                r = o["results"][m]; vs = st.mean(s["results"][m]["viol"])
                stress.append(dict(predictor=name, method=m, regret=st.mean(r["regret"]), viol=st.mean(r["viol"]), viol_same=vs))
                L.append(f"| {name} | {m} | {st.mean(r['regret']):.3f} | {st.mean(r['viol']):.3f} | {vs:.3f} | {st.mean(r['acted']):.2f} |")
            print(f"stress {name} done", flush=True)
        J["stress"] = stress

    # ---------------------------------------------------------------- I accuracy
    err = defaultdict(list); taus, hits, n_r = [], 0, 0
    for parts in folds:
        pr = Predictor().fit([o.row for u in parts["train"].values() for x, o in u.items() if not CATALOGUE[x].ran])
        pr.fit_ran(parts["train"], [x for x in actions if CATALOGUE[x].ran])
        truth = mean_outcomes(parts["test"])
        for (w, _), u in parts["test"].items():
            y0 = u["none"]; p0 = pr.predict(w, "none", y0); i0 = threatened_service(y0, p)
            for x in actions:
                if x == "none":
                    continue
                px = pr.predict(w, x, y0)
                for i in SERVICES:
                    err[(domain(x), i)].append((px[i] - p0[i]) - (u[x].y[i] - y0.y[i]))
            pc = [pr.predicted_cost(pr.predict(w, x, y0), x, p, y0.breaches, y0.y["control"]) for x in actions]
            mc = [measure(truth[w], x, i0, p)[3] for x in actions]
            t = kendalltau(pc, mc).statistic
            if t == t:
                taus.append(t)
            hits += mc[pc.index(min(pc))] <= min(mc) + 1e-9; n_r += 1
    L += ["\n## I. RQ4: accuracy of the predicted change (held-out workloads, per run)\n",
          "| domain | service | n | mean abs. error | bias | under-predicted harm by > 0.1 |", "|---|---|---|---|---|---|"]
    for (dm, i), e in sorted(err.items()):
        L.append(f"| {dm} | {i} | {len(e)} | {st.mean(abs(x) for x in e):.3f} | {st.mean(e):+.3f} | {sum(x < -0.1 for x in e) / len(e):.2f} |")
    L.append(f"\nRanking: Kendall tau predicted vs measured cost, mean {st.mean(taus):.2f} (median {st.median(taus):.2f}); "
             f"predicted best = measured best in {hits}/{n_r} runs.")

    text = "\n".join(L)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n")
    if a.json:
        out2 = dict(out); out2["results"] = {m: dict(r) for m, r in R.items()}
        J["full_cv"] = out2
        Path(a.json).write_text(json.dumps(J, indent=1, default=str))


def _futile(decision, M, lab):
    """An action is futile when it does not reduce the threatened service's mean violation by more than 0.10."""
    wl, _, i0, act = decision
    if act == "none" or not i0:
        return False
    y = M[lab[wl]]
    return y[act][i0] > y["none"][i0] - 0.10


if __name__ == "__main__":
    main()
