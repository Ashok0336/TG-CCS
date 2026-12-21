"""Simultaneous split-conformal collateral bound (paper eq. score, eq. conformal, Theorem thm:safety)."""
import math
import statistics as st

from . import SERVICES
from .actions import CATALOGUE, affects


def delta(y, y0):
    return {i: y[i] - y0[i] for i in SERVICES}


def fit_scales(train_units, predictor, actions, floor=0.01, mode="unit"):
    """Score scales s_i. mode="unit": s_i = 1 (all KPIs are violation ratios in [0, 1], hence commensurable);
    mode="mad": median |residual of the collateral change| on the training units (floored)."""
    if mode == "unit":
        return {i: 1.0 for i in SERVICES}
    res = {i: [] for i in SERVICES}
    for (w, _), unit in train_units.items():
        y0 = unit["none"]
        p0 = predictor.predict(w, "none", y0)
        for a in actions:
            pa = predictor.predict(w, a, y0)
            for i in SERVICES:
                res[i].append(abs((unit[a].y[i] - y0.y[i]) - (pa[i] - p0[i])))
    return {i: max(floor, st.median(v)) if v else 1.0 for i, v in res.items()}


# Harm-only score (default since 2026-12-14, adopted after the R3-RAN campaign; the signed score of the
# first version is kept for comparison). Only collateral HARM counts: r = (max(0, D) - max(0, D_hat)) / s.
# An improvement that is smaller than predicted is not an error. Validity (eps_i >= 0): if S <= q, then for
# every candidate a and service i, max(0, D) <= max(0, D_hat) + s q <= eps, hence D <= eps (Theorem 1).
HARM_ONLY = True


def _pos(x, harm_only):
    return max(0.0, x) if harm_only else x


def unit_score(w, unit, predictor, actions, scales, services=SERVICES, harm_only=None):
    """S = max over the unit's candidate actions and the non-threatened services of the normalized
    under-prediction of the collateral harm (-inf if the unit has no candidate action)."""
    h = HARM_ONLY if harm_only is None else harm_only
    y0 = unit["none"]
    p0 = predictor.predict(w, "none", y0)
    best = -math.inf
    for a in actions:
        pa = predictor.predict(w, a, y0)
        for i in services:
            if not affects(CATALOGUE[a], i):
                continue
            r = (_pos(unit[a].y[i] - y0.y[i], h) - _pos(pa[i] - p0[i], h)) / scales[i]
            best = max(best, r)
    return best


def quantile(scores, alpha):
    """ceil((n+1)(1-alpha))-th smallest score; +inf if n is too small (no action can be certified)."""
    n = len(scores)
    k = math.ceil((n + 1) * (1 - alpha))
    return math.inf if k > n else sorted(scores)[k - 1]


def is_safe(pred_delta, scales, q, epsilon, threatened, action=None, current="none", harm_only=None):
    """Conformal safety test (eq. conformal) for moving from `current` to `action`: every service that either
    configuration can affect, other than the threatened one, must stay within its tolerance."""
    def touched(i):
        return action is None or affects(CATALOGUE[action], i) or affects(CATALOGUE[current], i)
    h = HARM_ONLY if harm_only is None else harm_only
    return all(_pos(pred_delta[i], h) + scales[i] * q <= epsilon[i] for i in SERVICES if i != threatened and touched(i))

