"""Telemetry gate (paper eq. gate): which actions can help, given where the threatened service's delay arises."""
from .actions import CATALOGUE


def dominant_segment(shares):
    return max(("RAN", "UPF", "N6"), key=lambda s: shares.get(s, 0.0))


def admissible(actions, threatened, shares, gamma, backlog_growing=True):
    """Admissible subset of `actions` for threatened service `threatened`.

    shares: {"RAN": .., "UPF": .., "N6": ..} of the threatened service, or None if no telemetry
            (then every action is admissible, i.e. the no-gate ablation).
    """
    if shares is None:
        return list(actions), "no-telemetry"
    if shares.get("N6", 0.0) >= gamma and backlog_growing:
        return list(actions), "N6"
    seg = dominant_segment(shares)
    if seg == "RAN":
        # RAN-caused: N6 actions are futile; the application action (less uplink load) and RAN slice
        # policies (PRB quota, proactive UL grant via E2) can help
        # (an action with a RAN part is admissible even if it also changes N6: a RAN+N6 combination keeps an
        # N6 correction for another service while adding the RAN correction for this one)
        return [a for a in actions if CATALOGUE[a].kind in ("none", "app", "ran") or CATALOGUE[a].uses_ran], "RAN"
    return [a for a in actions if CATALOGUE[a].kind == "none"], seg
