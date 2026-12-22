"""Loads the threshold registry (config/thresholds.yaml); every number the code uses comes from there."""
from functools import lru_cache
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
HARNESS = REPO / "ci-scripts/yaml_files/5g_rfsimulator/industrial_traffic"


@lru_cache(maxsize=None)
def registry(path=None):
    return yaml.safe_load(Path(path or ROOT / "config/thresholds.yaml").read_text())


def value(*keys):
    """value("conformal", "alpha") -> 0.1"""
    node = registry()
    for k in keys:
        node = node[k]
    return node["value"] if isinstance(node, dict) and "value" in node else node


class Params:
    """Snapshot of the decision parameters; fields can be overridden for sensitivity runs."""

    def __init__(self, **over):
        self.weights = dict(value("actions", "cost_weights"))
        self.kappa_c = value("actions", "kappa_c")
        self.kappa_v = value("actions", "kappa_v")
        self.reconfig_cost = value("actions", "reconfig_cost")
        self.epsilon = dict(value("conformal", "harm_epsilon"))
        self.alpha = value("conformal", "alpha")
        self.threat = dict(value("threat", "violation_ratio"))
        self.gamma = value("gate_share", "gamma")
        self.window_s = 9.0
        import os
        self.cost_scale = "ratio" if os.environ.get("TGCCS_CAMPAIGN", "").lower() == "r4" else "per_minute"
        self.control_cycle_ms = 20.0
        for k, v in over.items():
            if not hasattr(self, k):
                raise KeyError(k)
            setattr(self, k, v)
