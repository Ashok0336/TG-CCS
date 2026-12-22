#!/usr/bin/env python3
"""Fit and freeze the TG-CCS model used by the live controller.

  python -m tgccs.freeze <results.csv> [more.csv] [--out config/frozen_model.json] [--top-k 1]

Workloads are split at random (seeded) into training (2/3) and calibration (1/3). The predictor is fitted
on training workloads only; the conformal quantile q is calibrated on the calibration workloads for the
same candidate-set options the live controller uses. Nothing is fitted after freezing.
"""
import argparse, json, random, time
from .config import Params, ROOT
from .data import load_rows, build_units
from .predictor import Predictor
from .conformal import fit_scales, unit_score, quantile
from .selector import candidates, Options
from .evaluate import R2_ACTIONS
from . import SERVICES
from .actions import CATALOGUE, RAN_CATALOGUE, enable_ran_actions


def freeze(rows, actions, p, opt, seed=20261204, shares=None):
    units = {k: {a: u[a] for a in actions} for k, u in build_units(rows).items() if all(a in u for a in actions)}
    wls = sorted({w for (w, _) in units}, key=lambda w: w.label())
    rnd = random.Random(seed); rnd.shuffle(wls)
    cal_w = set(wls[: max(1, round(len(wls) / 3))])
    train = {k: u for k, u in units.items() if k[0] not in cal_w}
    cal = {k: u for k, u in units.items() if k[0] in cal_w}
    # N6/application model on the rows of non-RAN actions; RAN effects on top of it (fit_ran)
    pred = Predictor().fit([o.row for u in train.values() for a, o in u.items() if not CATALOGUE[a].ran])
    pred.fit_ran(train, [a for a in actions if CATALOGUE[a].ran])
    scales = fit_scales(train, pred, actions)
    scores = []
    for (w, _), u in cal.items():
        # same candidate set as the live controller: the gate reads the measured segment shares of the
        # no-action state (calibration without them would certify against actions the gate never offers)
        sh = shares.get((w, "none")) if shares else None
        i0, cand, _, _ = candidates(w, u["none"], actions, pred, p, sh, opt)
        scores.append(unit_score(w, u, pred, cand, scales, [i for i in SERVICES if i != i0]))
    q = quantile(scores, p.alpha)
    # per-action (marginal) margins for the OpenTwin-style baseline policy: each action certified with its own
    # calibrated quantile, no gate (same calibration workloads)
    pa_opt = Options(gate=False, prune=False, per_action=True)
    sc_a = {}
    for (w, _), u in cal.items():
        i0, cand, _, _ = candidates(w, u["none"], actions, pred, p, None, pa_opt)
        for x in cand:
            sc_a.setdefault(x, []).append(unit_score(w, u, pred, [x], scales, [i for i in SERVICES if i != i0]))
    q_pa = {x: quantile(v, p.alpha) for x, v in sc_a.items()}
    return {"frozen_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "actions": actions,
            "eta": {str(k): v for k, v in pred.eta.items()}, "cam_base": pred.cam_base, "cam_scale": pred.cam_scale,
            "ran_effects": pred.ran_effects,
            "scales": scales, "q": q, "q_per_action": q_pa, "n_cal_units": len(scores), "alpha": p.alpha, "epsilon": p.epsilon,
            "gamma": p.gamma, "options": {"top_k": opt.top_k, "gate": opt.gate, "prune": opt.prune},
            "gate_shares_in_calibration": bool(shares),
            "train_workloads": sorted({w.label() for (w, _) in train}), "cal_workloads": sorted(w.label() for w in cal_w)}


def load_frozen(path=None):
    with open(path or ROOT / "config/frozen_model.json") as fh:
        d = json.loads(fh.read())
    if any(a in RAN_CATALOGUE for a in d["actions"]):
        enable_ran_actions()
    pred = Predictor({int(k): v for k, v in d["eta"].items()}, d["cam_base"], d["cam_scale"], d.get("ran_effects"))
    return d, pred


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("csv", nargs="+"); ap.add_argument("--out", default=str(ROOT / "config/frozen_model.json"))
    ap.add_argument("--top-k", type=int, default=1); ap.add_argument("--all-actions", action="store_true")
    ap.add_argument("--with-ran", action="store_true", help="also freeze the RAN actions (needs campaign rows for them)")
    ap.add_argument("--epsilon", type=float); ap.add_argument("--alpha", type=float)
    ap.add_argument("--run-dir", help="R4 run directory (telemetry segment shares for the gate in calibration)")
    a = ap.parse_args()
    rows = load_rows(a.csv)
    from .actions import R4_MODE
    actions = list(CATALOGUE) if (a.all_actions or R4_MODE) else list(R2_ACTIONS)
    if a.with_ran and not R4_MODE:
        actions += [x for x in enable_ran_actions() if x not in actions]
    over = {}
    if a.epsilon is not None:
        over["epsilon"] = {i: a.epsilon for i in SERVICES}
    if a.alpha is not None:
        over["alpha"] = a.alpha
    # R4: no regime pruning (Proposition 1 moved to an appendix)
    shares = None
    if a.run_dir:
        from .data import load_segment_shares_r4
        shares = load_segment_shares_r4(a.run_dir, rows)
    d = freeze(rows, actions, Params(**over), Options(top_k=a.top_k, prune=not R4_MODE), shares=shares)
    open(a.out, "w").write(json.dumps(d, indent=1))
    print(json.dumps({k: d[k] for k in ("q", "n_cal_units", "alpha", "epsilon", "eta", "cam_base", "cam_scale")}, indent=1))


if __name__ == "__main__":
    main()
