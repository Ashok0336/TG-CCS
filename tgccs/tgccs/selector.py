"""TG-CCS decision (Algorithm alg:tgccs) and the baselines/ablations it is compared with."""
from dataclasses import dataclass, field

from . import SERVICES
from .actions import CATALOGUE, RULE, RULE_RAN
from .conformal import is_safe
from .gate import admissible
from . import regimes


@dataclass
class Decision:
    action: str
    threatened: str = None
    reason: str = ""
    candidates: list = field(default_factory=list)
    safe: list = field(default_factory=list)
    gate: str = ""
    regime: str = ""


def base_state(y0, current, predictor):
    """Observed state with the effect of the active RAN policy removed. The control prediction is taken from the
    observed state (paper: m_c = p_c from telemetry); while a RAN policy is active that state already contains
    its effect, so predicting any other configuration from it would silently assume the RAN effect persists
    (e.g. dropping a robot grant would look harmless). Identity when the current configuration has no RAN part."""
    if current == "none" or not CATALOGUE[current].ran:
        return y0
    eff = predictor.ran_effects.get(current)
    if not eff:
        return y0
    from .data import Outcome
    y = dict(y0.y)
    y["control"] = min(1.0, max(0.0, y["control"] - eff["control"]))
    return Outcome(y, y0.breaches, y0.row)


def threatened_services(y0, p):
    """Services whose violation exceeds their threat threshold, by decreasing weighted violation."""
    over = [i for i in SERVICES if y0.y[i] > p.threat[i]]
    return sorted(over, key=lambda i: -p.weights[i] * y0.y[i])


def threatened_service(y0, p):
    """The most important threatened service, or None."""
    t = threatened_services(y0, p)
    return t[0] if t else None


@dataclass
class Options:
    gate: bool = True
    prune: bool = True
    conformal: bool = True
    discard: bool = True
    app: bool = True
    cam_delay_outside_n6_s: float = 0.03     # d_v^0 (measured camera RAN delay, telemetry validation)
    top_k: int = None                        # certify only the k actions with the lowest predicted cost
    per_action: bool = False                 # baseline: separate (marginal) conformal margin per action, q = {action: q_a}


def candidates(w, y0, actions, predictor, p, shares=None, opt=Options(), current="none"):
    """Candidate set of a unit: threat detection, action-family options, telemetry gate, regime pruning.

    Threatened services are considered by decreasing weighted violation; the decision addresses the first
    one for which the gate leaves an action other than the current configuration (a service whose cause
    lies outside every action's reach, e.g. a RAN-limited service with the application action already
    applied, does not block the others). Depends only on the observed state and the frozen predictor, never
    on per-action predictions, so the conformal score can be computed over it (Theorem thm:safety).
    Returns (threatened service, candidate actions without 'none'/current, gate segment, regime).
    """
    threatened = threatened_services(y0, p)
    if not threatened:
        return None, [], "", ""
    first = None
    for i0 in threatened:
        res = _candidates_for(i0, w, y0, actions, predictor, p, shares, opt, current)
        first = first or res
        if res[1]:
            return res
    return first


def _candidates_for(i0, w, y0, actions, predictor, p, shares, opt, current):
    cand = [a for a in actions if a != "none"
            and (opt.discard or not CATALOGUE[a].uses_discard) and (opt.app or not CATALOGUE[a].uses_app)]
    gate_seg = "off"
    if opt.gate:
        cand, gate_seg = admissible(cand, i0, (shares or {}).get(i0) if shares is not None else None, p.gamma)
    regime = ""
    if opt.prune and i0 == "sensors":
        cap = w.parent_mbps * 1e6 * predictor.eta.get(0, 1.0)
        cam_req = w.camera_mbps * 1e6 / max(0.05, 1 - 10 * predictor.cam_base)
        regime, _ = regimes.classify(w, cap, cam_req)
        cand = regimes.prune(cand, regime)
    cand = [a for a in cand if a not in ("none", current)]
    # RAN actions without a calibrated effect cannot be predicted, hence not certified: excluded before ranking
    # (a function of the frozen model only, so the conformal exchangeability argument is unchanged)
    cand = [a for a in cand if predictor.ran_calibrated(a)]
    if opt.top_k:
        # ranking uses the frozen model and the observed state only, so the set stays a function of the
        # state and the conformal score over it remains exchangeable (Theorem thm:safety)
        yb = base_state(y0, current, predictor)
        cost = {a: predictor.predicted_cost(predictor.predict(w, a, yb), a, p, y0.breaches, y0.y["control"]) + p.reconfig_cost * CATALOGUE[a].knobs
                for a in cand}
        cand = sorted(cand, key=cost.get)[:opt.top_k]
    return i0, cand, gate_seg, regime


def select(w, y0, actions, predictor, p, q=None, scales=None, shares=None, opt=Options(), current="none"):
    """Return the TG-CCS decision for workload w with observed state y0 (the outcome under the `current`
    configuration; "none" = base configuration, as in the counterfactual campaign). Collateral changes are
    predicted relative to the current configuration; keeping it is always allowed."""
    i0, cand, gate_seg, regime = candidates(w, y0, actions, predictor, p, shares, opt, current)
    if i0 is None:
        return Decision(current, None, "no service threatened")
    yb = base_state(y0, current, predictor)
    preds = {a: predictor.predict(w, a, yb) for a in cand + ["none", current]}
    p0 = preds[current]
    if opt.conformal:
        if opt.per_action:      # each action certified with its own margin (no simultaneity across actions)
            safe = [a for a in cand if is_safe({i: preds[a][i] - p0[i] for i in SERVICES}, scales,
                                               q.get(a, float("inf")), p.epsilon, i0, a, current)]
        else:
            safe = [a for a in cand if is_safe({i: preds[a][i] - p0[i] for i in SERVICES}, scales, q, p.epsilon, i0, a, current)]
    else:
        safe = [a for a in cand if all(preds[a][i] - p0[i] <= p.epsilon[i] for i in SERVICES if i != i0)]
    safe += ["none"] if current == "none" else [current]
    cost = {a: predictor.predicted_cost(preds[a], a, p, y0.breaches, y0.y["control"]) + p.reconfig_cost * CATALOGUE[a].knobs
            for a in safe}
    best = min(cost, key=cost.get)
    return Decision(best, i0, "min predicted cost among safe actions", cand, safe, gate_seg, regime)


def rule(w, y0, actions, p, table=None):
    """Intuitive rule: give the threatened service more N6 capacity (table=RULE_RAN: the robot gets a RAN grant)."""
    i0 = threatened_service(y0, p)
    a = (table or RULE).get(i0) if i0 else None
    return Decision(a if a in actions else "none", i0, "intuitive rule")
