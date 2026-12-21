#!/usr/bin/env python3
"""Results RQ1-RQ4 and plain-unit outcomes from the R3-RAN counterfactual campaign (paper Sec. 7).

  python -m tgccs.rq_analysis <results.csv> --telemetry <dir> --eval-json results_r3_ran_cv6.json --out results_r3_ran_rq.md

RQ1  harm of the obvious fixes: per action, in how many workloads it helps the threatened robot and in how
     many it harms another service (mean over repetitions), with Clopper-Pearson intervals over workloads.
RQ2  does the domain matter: robot outcome per action domain; delay share per path segment (telemetry).
RQ3  regimes of Proposition 1 vs the measured best sensor action.
RQ4  model accuracy: error of the predicted collateral change on held-out workloads (6-fold CV).
Plain units: robot miss, breaches per minute, camera late, sensor violations of each method's choices.
"""
import argparse, json, statistics as st
from collections import defaultdict

from .config import Params
from .data import load_rows, build_units, load_segment_shares
from .actions import CATALOGUE, enable_ran_actions
from .predictor import Predictor
from .evaluate import cv_folds, clopper_pearson
from . import regimes, SERVICES

NOTICE = 0.05          # a change of more than 5 percentage points of a violation ratio counts as noticeable


def domain(a):
    c = CATALOGUE[a]
    if a == "none":
        return "none"
    if c.ran and (c.uses_realloc or c.uses_discard or c.uses_app):
        return "cross-domain (RAN + N6/app)"
    if c.ran:
        return "RAN only"
    if c.uses_app:
        return "application (+N6)"
    return "N6 only"


def means(units):
    """{(workload, action): (mean y per service, mean breaches)} over repetitions."""
    acc = defaultdict(list)
    for (w, _), u in units.items():
        for a, o in u.items():
            acc[(w, a)].append(o)
    return {k: ({i: st.mean(o.y[i] for o in v) for i in SERVICES}, st.mean(o.breaches for o in v)) for k, v in acc.items()}


def ci(k, n):
    lo, hi = clopper_pearson(k, n)
    return f"{k}/{n} [{lo:.2f}, {hi:.2f}]"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("csv", nargs="+"); ap.add_argument("--telemetry")
    ap.add_argument("--eval-json"); ap.add_argument("--out")
    a = ap.parse_args()
    enable_ran_actions()
    p = Params()
    per_min = 60.0 / p.window_s
    rows = load_rows(a.csv)
    units = build_units(rows)
    actions = [x for x in CATALOGUE if all(x in u for u in units.values())]
    M = means(units)
    W = sorted({w for (w, _) in units}, key=lambda w: w.label())
    L = ["# R3-RAN results: RQ1-RQ4 and plain units\n",
         f"{len(rows)} rows, {len(W)} workloads x {len(actions)} actions x reps; outcomes are means over repetitions; "
         f"'noticeable' = change > {NOTICE:.2f}; tolerance epsilon = {p.epsilon['camera']}; breaches per minute = breaches x {per_min:.2f}.\n"]

    # ---------------------------------------------------------------- RQ1
    L += ["## RQ1: does fixing the robot harm other services?\n",
          "| action | domain | robot helped (miss down > 0.05) | camera harmed > 0.05 | sensors harmed > 0.05 | any other harmed > epsilon | mean robot miss | mean camera late | mean sensor viol |",
          "|---|---|---|---|---|---|---|---|---|"]
    for x in actions:
        helped = cam = sen = big = 0
        for w in W:
            y0, y = M[(w, "none")][0], M[(w, x)][0]
            helped += (y0["control"] - y["control"]) > NOTICE
            cam += (y["camera"] - y0["camera"]) > NOTICE
            sen += (y["sensors"] - y0["sensors"]) > NOTICE
            big += any(y[i] - y0[i] > p.epsilon[i] for i in ("camera", "sensors"))
        n = len(W)
        mc = st.mean(M[(w, x)][0]["control"] for w in W); mv = st.mean(M[(w, x)][0]["camera"] for w in W)
        ms = st.mean(M[(w, x)][0]["sensors"] for w in W)
        L.append(f"| {x} | {domain(x)} | {ci(helped, n)} | {ci(cam, n)} | {ci(sen, n)} | {ci(big, n)} | {mc:.3f} | {mv:.3f} | {ms:.3f} |")

    # ---------------------------------------------------------------- RQ2
    L += ["\n## RQ2: does the domain of the action matter?\n",
          "Per workload, the best robot outcome reachable in each domain (mean over repetitions), summarised over workloads.\n",
          "| domain | actions | robot miss: mean of per-workload best [min, max] | breaches/min: mean [min, max] | workloads where robot miss < 0.05 |",
          "|---|---|---|---|---|"]
    doms = defaultdict(list)
    for x in actions:
        doms[domain(x)].append(x)
    for d, xs in sorted(doms.items()):
        best = [min(M[(w, x)][0]["control"] for x in xs) for w in W]
        brs = [min(M[(w, x)][1] for x in xs) * per_min for w in W]
        L.append(f"| {d} | {len(xs)} | {st.mean(best):.3f} [{min(best):.3f}, {max(best):.3f}] | {st.mean(brs):.1f} [{min(brs):.1f}, {max(brs):.1f}] | "
                 f"{ci(sum(b < NOTICE for b in best), len(W))} |")
    if a.telemetry:
        sh = load_segment_shares(a.telemetry)
        L += ["\nDelay share per path segment without action (telemetry, mean over workloads [min, max]):\n",
              "| service | RAN | UPF | N6 | workloads where RAN dominates (share >= 0.5) |", "|---|---|---|---|---|"]
        for svc in SERVICES:
            vals = {seg: [sh[(w, "none")][svc].get(seg, 0.0) for w in W if (w, "none") in sh and svc in sh[(w, "none")]] for seg in ("RAN", "UPF", "N6")}
            if not vals["RAN"]:
                continue
            cells = " | ".join(f"{st.mean(v):.2f} [{min(v):.2f}, {max(v):.2f}]" for v in vals.values())
            L.append(f"| {svc} | {cells} | {ci(sum(r >= 0.5 for r in vals['RAN']), len(vals['RAN']))} |")

    # ---------------------------------------------------------------- RQ3
    pred_all = Predictor().fit([r for r in rows if not CATALOGUE[r["action"]].ran])
    fam = {"plenty": lambda c: c.uses_realloc and not c.uses_discard and not c.uses_app,
           "contested": lambda c: c.uses_discard and not c.uses_app,
           "infeasible": lambda c: c.uses_app}
    L += ["\n## RQ3: regimes of Proposition 1 vs the measured best sensor action (N6/application actions)\n",
          "Best = lowest mean sensor violation among N6/application actions whose camera change stays within epsilon "
          "(ties within 0.02 resolved towards the regime's family; 'none' if no action improves the sensors by > 0.05).\n",
          "| workload | regime (Prop. 1) | S [Mbit/s] | lambda_s | rho_HD | best measured action | sensor viol (none -> best) | in regime family? |",
          "|---|---|---|---|---|---|---|---|"]
    agree = n3 = 0
    nonran = [x for x in actions if not CATALOGUE[x].ran and x != "none"]
    for w in W:
        cap = w.parent_mbps * 1e6 * pred_all.eta.get(0, 1.0)
        cam_req = w.camera_mbps * 1e6 / max(0.05, 1 - 10 * pred_all.cam_base)
        reg, qn = regimes.classify(w, cap, cam_req)
        y0 = M[(w, "none")][0]
        ok = [x for x in nonran if M[(w, x)][0]["camera"] - y0["camera"] <= p.epsilon["camera"]]
        if not ok:
            continue
        lo = min(M[(w, x)][0]["sensors"] for x in ok)
        tied = [x for x in ok if M[(w, x)][0]["sensors"] <= lo + 0.02]
        inf = [x for x in tied if fam[reg](CATALOGUE[x])]
        best = (inf or sorted(tied, key=lambda x: M[(w, x)][0]["sensors"]))[0]
        if y0["sensors"] - M[(w, best)][0]["sensors"] <= NOTICE:
            best = "none"
        match = best != "none" and fam[reg](CATALOGUE[best])
        n3 += 1; agree += match
        L.append(f"| {w.label()} | {reg} | {qn['S']/1e6:.1f} | {qn['lambda_s']/1e6:.1f} | {qn['rho_hd']/1e6:.2f} | {best} | "
                 f"{y0['sensors']:.2f} -> {M[(w, best)][0]['sensors']:.2f} | {'yes' if match else 'no'} |")
    L.append(f"\nAgreement: {ci(agree, n3)} workloads.")

    # ---------------------------------------------------------------- RQ4
    err = defaultdict(list)
    for parts in cv_folds(rows, actions, 6):
        pr = Predictor().fit([o.row for u in parts["train"].values() for x, o in u.items() if not CATALOGUE[x].ran])
        pr.fit_ran(parts["train"], [x for x in actions if CATALOGUE[x].ran])
        for (w, _), u in parts["test"].items():
            y0 = u["none"]; p0 = pr.predict(w, "none", y0)
            for x in actions:
                if x == "none":
                    continue
                px = pr.predict(w, x, y0)
                for i in SERVICES:
                    err[(domain(x), i)].append((px[i] - p0[i]) - (u[x].y[i] - y0.y[i]))
    L += ["\n## RQ4: accuracy of the predicted collateral change on held-out workloads (6-fold CV, per run)\n",
          "error = predicted change - measured change (negative = harm under-predicted).\n",
          "| domain | service | n | mean abs. error | bias | |error| <= 0.1 | under-predicted by > 0.1 |", "|---|---|---|---|---|---|---|"]
    for (d, i), e in sorted(err.items()):
        L.append(f"| {d} | {i} | {len(e)} | {st.mean(abs(x) for x in e):.3f} | {st.mean(e):+.3f} | "
                 f"{sum(abs(x) <= 0.1 for x in e) / len(e):.2f} | {sum(x < -0.1 for x in e) / len(e):.2f} |")

    # ---------------------------------------------------------------- plain units
    if a.eval_json:
        ev = json.load(open(a.eval_json))
        lab = {w.label(): w for w in W}
        L += ["\n## Outcomes of each method's choices in plain units (6-fold CV test runs, mean outcome of the chosen action)\n",
              "| method | acted | robot miss | robot breaches / min | camera late | sensor violation |", "|---|---|---|---|---|---|"]
        for m, r in ev["results"].items():
            ds = r["decisions"]
            ys = [M[(lab[wl], x)] for wl, _, _, x in ds]
            L.append(f"| {m} | {st.mean(x != 'none' for _, _, _, x in ds):.2f} | {st.mean(y['control'] for y, _ in ys):.3f} | "
                     f"{st.mean(b for _, b in ys) * per_min:.1f} | {st.mean(y['camera'] for y, _ in ys):.3f} | {st.mean(y['sensors'] for y, _ in ys):.3f} |")
    text = "\n".join(L)
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")


if __name__ == "__main__":
    main()
