"""Regime classification of Proposition prop:regimes (plenty / contested / infeasible) and action pruning."""
from .actions import CATALOGUE
from .config import value

B_SENS = 1000 * 8                    # update size b in bits (profiles.json payload_bytes)


def classify(workload, cap_n6, cam_req, L=20, aoi_target=None, ctrl_load=80_000):
    """Return (regime, quantities). cap_n6 = effective N6 capacity (bit/s); cam_req = camera required rate."""
    A_s = (aoi_target or value("services", "process_sensors", "aoi_target_ms")) / 1000
    T_s = value("services", "process_sensors", "update_interval_ms") / 1000
    lam_s = workload.n_sensors * B_SENS / T_s
    S = cap_n6 - ctrl_load - cam_req
    rho_hd = (L + workload.n_sensors + 1) * B_SENS / A_s
    if S >= lam_s:
        regime = "plenty"
    elif S >= rho_hd:
        regime = "contested"
    else:
        regime = "infeasible"
    return regime, {"S": S, "lambda_s": lam_s, "rho_hd": rho_hd}


def prune(actions, regime):
    """Actions that can be optimal in the regime (always with inaction)."""
    keep = {
        "plenty": lambda a: a.uses_realloc and not a.uses_discard and not a.uses_app,
        "contested": lambda a: a.uses_discard and not a.uses_app,
        "infeasible": lambda a: a.uses_app,
    }[regime]
    return [n for n in actions if n == "none" or keep(CATALOGUE[n])]
