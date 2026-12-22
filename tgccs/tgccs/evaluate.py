#!/usr/bin/env python3
"""Offline evaluation of TG-CCS on the counterfactual campaign (paper Sec. 7).

  python -m tgccs.evaluate <results.csv> [more.csv] [--telemetry DIR] [--actions r2|all] [--alpha A] [--out report.md]

Steps: split workloads (registry, frozen) -> fit eta on train -> fit score scales on train ->
conformal quantile on calibration -> decide on every test unit with each method -> score the decision
with the MEASURED outcome of that action in that unit (counterfactual), never with the prediction.
"""
import argparse, json, math, statistics as st
from collections import defaultdict

from . import SERVICES
from .actions import CATALOGUE, affects, RULE_RAN
from .config import Params, value
from .data import load_rows, build_units, split, load_segment_shares, load_segment_shares_r4, Outcome
from .predictor import Predictor
from .conformal import fit_scales, unit_score, quantile
from .selector import select, rule, threatened_service, candidates, Options, Decision

R2_ACTIONS = ["none", "realloc_s_small", "realloc_s_large", "headdrop_5", "headdrop_20", "headdrop_100",
              "realloc_s_small_headdrop_20", "tighten_camera", "tighten_camera_realloc_s_large"]

METHODS = {
    "no action": None,
    "intuitive rule": "rule",
    "intuitive rule (with RAN grant)": "rule_ran",
    "model only (no gate, no conformal, no pruning)": Options(gate=False, prune=False, conformal=False),
    # model-free learned baseline: nearest-neighbour policy on the counterfactual training data (no model, no
    # gate, no safety test); answers "would a data-driven policy do as well without TG-CCS's structure?"
    "learned policy (k-NN)": "knn",
    # per-action (marginal) conformal gate, as in calibrated-twin xApp gating (OpenTwin-style): each candidate is
    # certified with its own calibrated margin; no simultaneous score across the candidates the selector compares
    "per-action conformal gate (OpenTwin-style)": Options(gate=False, prune=False, per_action=True),
    "per-action conformal + gate + pruning": Options(per_action=True),
    "TG-CCS": Options(top_k=1),
    "TG-CCS (certify top-3)": Options(top_k=3),
    "TG-CCS (certify all)": Options(),
    "TG-CCS without gate": Options(gate=False, top_k=1),
    "TG-CCS without conformal test": Options(conformal=False, top_k=1),
    "TG-CCS without pruning": Options(prune=False, top_k=1),
    "TG-CCS without discard": Options(discard=False, top_k=1),
    "TG-CCS without application action": Options(app=False, top_k=1),
}

# R4 (supervisor comments 1-9): the robot grant is provisioning, not an action (no "rule with RAN grant");
# Proposition 1 moved to an appendix, so no method prunes by regime; ablations keep the same structure.
METHODS_R4 = {
    "no action": None,
    "intuitive rule": "rule",
    "model only (no gate, no conformal)": Options(gate=False, prune=False, conformal=False),
    "learned policy (k-NN)": "knn",
    "per-action conformal gate (OpenTwin-style)": Options(gate=False, prune=False, per_action=True),
    "per-action conformal + gate": Options(prune=False, per_action=True),
    "TG-CCS": Options(top_k=1, prune=False),
    # same method, quantile of the per-workload maximum score (carries the workload-level guarantee, comment 6)
    "TG-CCS (workload-level quantile)": Options(top_k=1, prune=False),
    "TG-CCS (certify top-3)": Options(top_k=3, prune=False),
    "TG-CCS (certify all)": Options(prune=False),
    "TG-CCS without gate": Options(gate=False, top_k=1, prune=False),
    "TG-CCS without conformal test": Options(conformal=False, top_k=1, prune=False),
    "TG-CCS without discard": Options(discard=False, top_k=1, prune=False),
    "TG-CCS without application action": Options(app=False, top_k=1, prune=False),
}


def use_r4_methods():
    METHODS.clear(); METHODS.update(METHODS_R4)


from .actions import R4_MODE as _R4
if _R4:
    use_r4_methods()


def mean_outcomes(part, pool_control=True):
    """Expected outcome per (workload, action): mean over the repetitions of the measured outcomes.

    pool_control: the motion-control outcome is set in the RAN and does not depend on N6 actions
    (permutation test, control_invariance_test), so for 'none' and N6 actions its expectation is the
    pooled mean over all of them; application actions keep their own control mean.
    """
    acc = defaultdict(lambda: defaultdict(list))
    for (w, _), u in part.items():
        for a, o in u.items():
            acc[w][a].append(o)
    out = {}
    for w, by in acc.items():
        n6 = [o for a, os in by.items() if not (CATALOGUE[a].uses_app or CATALOGUE[a].uses_ran) for o in os]
        pooled = (st.mean(o.y["control"] for o in n6), st.mean(o.breaches for o in n6))
        out[w] = {}
        for a, os in by.items():
            y = {i: st.mean(o.y[i] for o in os) for i in SERVICES}
            br = st.mean(o.breaches for o in os)
            if pool_control and not (CATALOGUE[a].uses_app or CATALOGUE[a].uses_ran):
                y["control"], br = pooled
            out[w][a] = Outcome(y, br, {})
    return out


def control_invariance_test(units, actions, n_perm=2000, seed=1):
    """Permutation p-values for an effect of the N6 action on control misses and breaches within workloads."""
    import random
    rnd = random.Random(seed)
    n6 = [a for a in actions if not (CATALOGUE[a].uses_app or CATALOGUE[a].uses_ran)]
    data = defaultdict(list)
    for (w, _), u in units.items():
        data[w] += [(a, u[a].y["control"], u[a].breaches) for a in n6]

    def stat(d, k):
        tot = 0.0
        for obs in d.values():
            g = defaultdict(list)
            for o in obs:
                g[o[0]].append(o[k])
            m = st.mean(o[k] for o in obs)
            tot += sum(len(v) * (st.mean(v) - m) ** 2 for v in g.values())
        return tot
    res = {}
    for k, name in ((1, "control_miss"), (2, "breaches")):
        obs, cnt = stat(data, k), 0
        for _ in range(n_perm):
            perm = {}
            for w, o in data.items():
                lab = [x[0] for x in o]; rnd.shuffle(lab)
                perm[w] = [(l,) + x[1:] for l, x in zip(lab, o)]
            cnt += stat(perm, k) >= obs
        res[name] = (cnt + 1) / (n_perm + 1)
    return res


def clopper_pearson(k, n, conf=0.95):
    """Exact two-sided binomial confidence interval for k successes in n trials."""
    from scipy.stats import beta
    if n == 0:
        return (math.nan, math.nan)
    a = (1 - conf) / 2
    lo = 0.0 if k == 0 else float(beta.ppf(a, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - a, k + 1, n - k))
    return (lo, hi)


class KnnPolicy:
    """Model-free learned baseline. For a decision state, finds the k nearest training units (workload
    parameters and the observed KPIs under the current configuration, each scaled to [0, 1]) and picks the
    action with the lowest mean MEASURED cost among them. It uses the same counterfactual training data as
    TG-CCS but no model, no telemetry gate and no safety test."""

    def __init__(self, train_units, actions, p, k=5):
        import numpy as np
        self.np, self.k, self.actions = np, k, list(actions)
        keys = sorted(train_units, key=lambda kv: (kv[0].label(), kv[1]))
        self.X = np.array([self._feat(w, train_units[(w, r)]["none"]) for (w, r) in keys])
        self.J = np.array([[train_units[(w, r)][a].cost(p, CATALOGUE[a].cam_rate_factor) for a in self.actions]
                           for (w, r) in keys])
        self.lo, self.span = self.X.min(0), np.maximum(self.X.max(0) - self.X.min(0), 1e-9)

    @staticmethod
    def _feat(w, y0):
        return [w.camera_mbps, w.n_sensors, w.parent_mbps, w.bg_ul_mbps, y0.y["control"], y0.y["camera"], y0.y["sensors"]]

    def decide(self, w, y0):
        np = self.np
        x = (np.array(self._feat(w, y0)) - self.lo) / self.span
        d = np.linalg.norm((self.X - self.lo) / self.span - x, axis=1)
        nn = np.argsort(d, kind="stable")[: self.k]
        return self.actions[int(np.argmin(self.J[nn].mean(0)))]


def measure(unit, a, i0, p):
    """Measured regret, collateral harm and safety violation of action a against the outcomes in `unit`."""
    J = {b: o.cost(p, CATALOGUE[b].cam_rate_factor) for b, o in unit.items()}
    y0 = unit["none"].y
    # services the action cannot affect have no collateral change by construction (Assumption, permutation
    # test); counting their run-to-run noise as harm would score measurement noise, not the action
    others = [i for i in SERVICES if i != i0 and affects(CATALOGUE[a], i)]
    d = {i: unit[a].y[i] - y0[i] for i in SERVICES}
    harm = sum(p.weights[i] * max(0.0, d[i] - p.epsilon[i]) for i in others)
    viol = any(d[i] > p.epsilon[i] for i in others)
    return J[a] - min(J.values()), harm, viol, J[a]


def safe_regret(unit, a, i0, p):
    """Regret against the best action that satisfies the MEASURED collateral constraint (eq. chance with the
    true outcomes): the oracle of the constrained problem. Plain regret compares with the unconstrained best
    action, which may harm another service beyond its tolerance; this measure separates the price of the
    safety constraint from decision errors. Negative for an action that is cheaper than every safe action,
    i.e. one that bought its cost by violating the constraint."""
    y0 = unit["none"].y
    J = {b: o.cost(p, CATALOGUE[b].cam_rate_factor) for b, o in unit.items()}

    def feasible(b):
        return all(unit[b].y[i] - y0[i] <= p.epsilon[i] for i in SERVICES if i != i0 and affects(CATALOGUE[b], i))
    return J[a] - min(J[b] for b in J if b == "none" or feasible(b))


def run(rows, actions, p, shares=None, rule_split=None, truth_mode="mean", parts=None, invariance=True, make_predictor=None):
    units = {k: {a: u[a] for a in actions} for k, u in build_units(rows).items() if all(a in u for a in actions)}
    if parts is None:
        parts = split(units, rule_split or value("split"))
    train_rows = [o.row for u in parts["train"].values() for o in u.values()]
    if make_predictor:
        pred = make_predictor(train_rows)
    else:
        # as in freeze(): N6/application model on the rows of non-RAN actions, RAN effects on top of it
        pred = Predictor().fit([o.row for u in parts["train"].values() for a, o in u.items() if not CATALOGUE[a].ran])
        pred.fit_ran(parts["train"], [a for a in actions if CATALOGUE[a].ran])
    scales = fit_scales(parts["train"], pred, actions)

    def scores(part, opt):
        out = []
        for (w, _), u in part.items():
            i0, cand, _, _ = candidates(w, u["none"], actions, pred, p, shares.get((w, "none")) if shares else None, opt)
            out.append(unit_score(w, u, pred, cand, scales, [i for i in SERVICES if i != i0]))
        return out

    def per_action_q(part, opt):
        sc = defaultdict(list)
        for (w, _), u in part.items():
            i0, cand, _, _ = candidates(w, u["none"], actions, pred, p, shares.get((w, "none")) if shares else None, opt)
            for a in cand:
                sc[a].append(unit_score(w, u, pred, [a], scales, [i for i in SERVICES if i != i0]))
        return {a: quantile(v, p.alpha) for a, v in sc.items()}

    qs, cover, qa = {}, {}, {}
    for name, opt in METHODS.items():
        if isinstance(opt, Options) and opt.per_action:
            qa[name] = per_action_q(parts["calibration"], opt)
        elif isinstance(opt, Options) and opt.conformal:
            cal = scores(parts["calibration"], opt)
            qs[name] = quantile(cal, p.alpha)
            ts = scores(parts["test"], opt)
            cover[name] = sum(s <= qs[name] for s in ts) / len(ts) if ts else math.nan
    q, coverage, n_cal = qs["TG-CCS"], cover["TG-CCS"], len(parts["calibration"])
    # conformal coverage with whole workloads as units (repetitions of one workload are correlated): the score
    # of a workload is the max over its repetitions; reported next to the per-run coverage
    def by_workload(part, opt):
        g = defaultdict(list)
        for (w, rep), s in zip(part.keys(), scores(part, opt)):
            g[w].append(s)
        return [max(v) for v in g.values()]
    cal_w, test_w = by_workload(parts["calibration"], METHODS["TG-CCS"]), by_workload(parts["test"], METHODS["TG-CCS"])
    q_w = quantile(cal_w, p.alpha)
    if "TG-CCS (workload-level quantile)" in METHODS:
        qs["TG-CCS (workload-level quantile)"] = q_w
    cover_w = (sum(s <= q_w for s in test_w), len(test_w))
    n_cover = (sum(s <= q for s in scores(parts["test"], METHODS["TG-CCS"])), len(parts["test"]))
    knn = KnnPolicy(parts["train"], actions, p)
    res = defaultdict(lambda: defaultdict(list))
    truth = mean_outcomes(parts["test"]) if truth_mode == "mean" else None
    invariance = control_invariance_test(units, actions) if invariance else None
    for (w, rep), u in sorted(parts["test"].items(), key=lambda kv: (kv[0][0].label(), kv[0][1])):
        y0 = u["none"]
        i0 = threatened_service(y0, p)
        sh = shares.get((w, "none")) if shares else None
        for name, opt in METHODS.items():
            if opt is None:
                d = Decision("none", i0)
            elif opt == "rule":
                d = rule(w, y0, actions, p)
            elif opt == "rule_ran":
                d = rule(w, y0, actions, p, RULE_RAN)
            elif opt == "knn":
                d = Decision(knn.decide(w, y0), i0)
            else:
                d = select(w, y0, actions, pred, p, qa[name] if opt.per_action else qs.get(name), scales, sh if shares else None, opt)
            reg, harm, viol, J = measure(truth[w] if truth else u, d.action, i0, p)
            r = res[name]
            r["regret"].append(reg); r["harm"].append(harm); r["viol"].append(viol); r["J"].append(J)
            r["safe_regret"].append(safe_regret(truth[w] if truth else u, d.action, i0, p))
            r["acted"].append(d.action != "none")
            r["decisions"].append((w.label(), rep, i0, d.action))
            tu = truth[w] if truth else u
            best = min(tu, key=lambda b: tu[b].cost(p, CATALOGUE[b].cam_rate_factor))
            for i in SERVICES:   # per-service regret: violation of the chosen action minus that of the best action
                r["svc_regret_" + i].append(tu[d.action].y[i] - tu[best].y[i])
                r["svc_viol_" + i].append(tu[d.action].y[i])
            # collateral harm possible at all: some other affected service has room to degrade by more than epsilon
            r["harm_possible"].append(any(tu["none"].y[i] <= 1 - p.epsilon[i] for i in SERVICES if i != i0))
    return {"eta": pred.eta, "cam": (pred.cam_base, pred.cam_scale), "scales": scales, "q": q, "qs": qs, "cover": cover,
            "n_cal": n_cal, "coverage_test": coverage, "cover_counts": n_cover,
            "workload_units": {"n_cal": len(cal_w), "q": q_w, "cover_counts": cover_w}, "truth": "mean over repetitions" if truth_mode == "mean" else "same-run", "invariance": invariance,
            "split": {k: sorted({w.label() for (w, _) in v}) for k, v in parts.items()},
            "n_units": {k: len(v) for k, v in parts.items()}, "results": res}


def confirm_parts(train_rows, test_rows, actions, cal_frac=0.5, seed=20261204):
    """Confirmatory split (R5 pre-registration): training and calibration workloads from `train_rows` only (seeded
    random split, `cal_frac` of them for calibration); every workload of `test_rows` is a test workload."""
    import random
    def complete(rows):
        return {key: {a: u[a] for a in actions} for key, u in build_units(rows).items() if all(a in u for a in actions)}
    tr, te = complete(train_rows), complete(test_rows)
    wls = sorted({w for (w, _) in tr}, key=lambda w: w.label())
    assert not {w for (w, _) in te} & set(wls), "test workloads must not appear in the training campaign"
    random.Random(seed).shuffle(wls); cal = set(wls[:max(1, round(len(wls) * cal_frac))])
    parts = {"train": {}, "calibration": {}, "test": dict(te)}
    for key, u in tr.items():
        parts["calibration" if key[0] in cal else "train"][key] = u
    return parts


def cv_folds(rows, actions, k=6, cal_frac=1 / 3, seed=20261204):
    """Workload-level K-fold: each fold tests k-th of the workloads; the rest are split at random into
    calibration (cal_frac) and training workloads. Yields `parts` dicts for run()."""
    import random
    units = {key: {a: u[a] for a in actions} for key, u in build_units(rows).items() if all(a in u for a in actions)}
    wls = sorted({w for (w, _) in units}, key=lambda w: w.label())
    rnd = random.Random(seed); rnd.shuffle(wls)
    for f in range(k):
        test = set(wls[f::k]); rest = [w for w in wls if w not in test]
        rnd.shuffle(rest); ncal = max(1, round(len(rest) * cal_frac)); cal = set(rest[:ncal])
        parts = {"train": {}, "calibration": {}, "test": {}}
        for key, u in units.items():
            parts["test" if key[0] in test else "calibration" if key[0] in cal else "train"][key] = u
        yield parts


def merge_cv(outs):
    """Pool the per-unit results of all folds."""
    res = defaultdict(lambda: defaultdict(list))
    for o in outs:
        for m, r in o["results"].items():
            for k, v in r.items():
                res[m][k] += v
    first = outs[0]
    return {"eta": first["eta"], "cam": first["cam"], "scales": first["scales"],
            "q": st.mean(o["q"] for o in outs), "qs": {k: st.mean(o["qs"][k] for o in outs) for k in first["qs"]},
            "cover": {k: st.mean(o["cover"][k] for o in outs) for k in first["cover"]},
            "n_cal": sum(o["n_cal"] for o in outs) / len(outs), "coverage_test": st.mean(o["coverage_test"] for o in outs),
            "cover_counts": tuple(sum(o["cover_counts"][i] for o in outs) for i in (0, 1)),
            "workload_units": {"n_cal": st.mean(o["workload_units"]["n_cal"] for o in outs),
                               "q": st.mean(o["workload_units"]["q"] for o in outs),
                               "cover_counts": tuple(sum(o["workload_units"]["cover_counts"][i] for o in outs) for i in (0, 1))},
            "truth": first["truth"] + f", {len(outs)}-fold workload cross-validation", "invariance": first["invariance"],
            "split": {"folds": [f"test={','.join(o['split']['test'])}" for o in outs]},
            "n_units": {k: sum(o["n_units"][k] for o in outs) for k in first["n_units"]}, "results": res}


def report(out, p, actions):
    L = []
    a = L.append
    a(f"# TG-CCS offline evaluation\n")
    a(f"decisions use the observed state of each test run; regret/harm/violation use the {out['truth']} outcome  ")
    a(f"control outcome vs N6 action (permutation p-values, all workloads): {out['invariance']}  ")
    a(f"actions ({len(actions)}): {', '.join(actions)}  ")
    a(f"alpha={p.alpha}, epsilon={p.epsilon}, weights={p.weights}, gamma={p.gamma}  ")
    a(f"units: {out['n_units']}; calibration units n={out['n_cal']}; conformal quantile q={out['q']:.3f}; "
      f"empirical test coverage P[S<=q]={out['coverage_test']:.3f} (target >= {1 - p.alpha:.2f})  ")
    a(f"eta={ {k: round(v, 3) for k, v in out['eta'].items()} }; camera d_v0={out['cam'][0]:.3f} s, scale={out['cam'][1]} s; scales={out['scales']}  ")
    k, n = out["cover_counts"]; lo, hi = clopper_pearson(k, n)
    a(f"test coverage with 95 % Clopper-Pearson interval (runs as units): {k}/{n} = {k / n:.3f} [{lo:.3f}, {hi:.3f}]  ")
    wu = out["workload_units"]; k, n = wu["cover_counts"]; lo, hi = clopper_pearson(k, n)
    a(f"workloads as units (score = max over repetitions): calibration workloads n={wu['n_cal']:.1f}, q={wu['q']:.3f}, "
      f"test coverage {k}/{n} = {k / max(1, n):.3f} [{lo:.3f}, {hi:.3f}]  ")
    a("per-method conformal quantile / test coverage: " + "; ".join(f"{k}: q={out['qs'][k]:.3f}, cov={out['cover'][k]:.2f}" for k in out["qs"]) + "\n")
    a("Workload split: " + "; ".join(f"**{k}**: {', '.join(v)}" for k, v in out["split"].items()) + "\n")
    a("| method | mean regret | regret vs best safe action | mean collateral harm | safety-violation rate [95 % CI] | acted | mean J |")
    a("|---|---|---|---|---|---|---|")
    for name, r in out["results"].items():
        k, n = sum(r["viol"]), len(r["viol"]); lo, hi = clopper_pearson(k, n)
        a(f"| {name} | {st.mean(r['regret']):.3f} | {st.mean(r['safe_regret']):.3f} | {st.mean(r['harm']):.3f} | {k / n:.3f} [{lo:.3f}, {hi:.3f}] | "
          f"{st.mean(r['acted']):.2f} | {st.mean(r['J']):.3f} |")
    a("\n## Per-service outcome of the chosen action (mean violation ratio; regret = chosen minus best-cost action)\n")
    a("| method | robot miss | camera late | sensor violation | robot regret | camera regret | sensor regret | harm possible |")
    a("|---|---|---|---|---|---|---|---|")
    for name, r in out["results"].items():
        if "svc_viol_control" not in r:
            continue
        a(f"| {name} | " + " | ".join(f"{st.mean(r['svc_viol_' + i]):.3f}" for i in SERVICES) + " | "
          + " | ".join(f"{st.mean(r['svc_regret_' + i]):+.3f}" for i in SERVICES) + f" | {st.mean(r['harm_possible']):.2f} |")
    a("\n## TG-CCS decisions on test units\n")
    a("| workload | rep | threatened | TG-CCS | rule |")
    a("|---|---|---|---|---|")
    tg = out["results"]["TG-CCS"]["decisions"]; ru = out["results"]["intuitive rule"]["decisions"]
    for (wl, rep, i0, act), (_, _, _, ra) in zip(tg, ru):
        a(f"| {wl} | {rep} | {i0 or '-'} | {act} | {ra} |")
    return "\n".join(L)


def setup_r4():
    """R4 campaign: R4 action catalogue and base queues, R4 methods (callable from the other analysis modules)."""
    from .actions import enable_r4_actions
    enable_r4_actions(); use_r4_methods()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="+"); ap.add_argument("--telemetry"); ap.add_argument("--actions", default="r2", choices=["r2", "all", "ran", "r4"])
    ap.add_argument("--run-dir", help="R4 campaign directory (telemetry under w/<workload_id>/telemetry)")
    ap.add_argument("--alpha", type=float); ap.add_argument("--out"); ap.add_argument("--json")
    ap.add_argument("--cv", type=int, default=0, help="K-fold cross-validation over workloads (0 = frozen registry split)")
    ap.add_argument("--truth", default="mean", choices=["mean", "unit"],
                    help="score decisions against the mean outcome over repetitions (default) or the same run")
    a = ap.parse_args()
    over = {"alpha": a.alpha} if a.alpha else {}
    rows = load_rows(a.csv)
    if a.actions == "ran":
        from .actions import enable_ran_actions
        enable_ran_actions()
    if a.actions == "r4":
        setup_r4(); over["cost_scale"] = "ratio"
    p = Params(**over)
    actions = R2_ACTIONS if a.actions == "r2" else [n for n in CATALOGUE]
    if a.run_dir:
        shares = load_segment_shares_r4(a.run_dir, rows)
    else:
        shares = load_segment_shares(a.telemetry) if a.telemetry else None
    if a.cv:
        out = merge_cv([run(rows, actions, p, shares, truth_mode=a.truth, parts=pt) for pt in cv_folds(rows, actions, a.cv)])
    else:
        out = run(rows, actions, p, shares, truth_mode=a.truth)
    text = report(out, p, actions)
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")
    if a.json:
        out2 = dict(out); out2["results"] = {k: {m: v for m, v in r.items()} for k, r in out["results"].items()}
        json.dump(out2, open(a.json, "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
