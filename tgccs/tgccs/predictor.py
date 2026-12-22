"""What-if predictor F(x, a; eta): calibrated HTB rate sharing + per-service KPI models (paper Sec. 5.1-5.3).

Wraps the harness model (industrial_traffic/model.py) and adds what the paper's predictor needs:
the camera-rate (application) action, and the observed state for motion control.
"""
import importlib.util
import statistics as st

from . import SERVICES
from .actions import CATALOGUE, configure
from .config import HARNESS


def _load_model():
    spec = importlib.util.spec_from_file_location("htb_model", HARNESS / "model.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


MODEL = _load_model()


class Predictor:
    def __init__(self, eta=None, cam_base=0.03, cam_scale=0.01, ran_effects=None):
        self.eta = eta or {0: 1.0, 1: 1.0, 3: 1.0}
        self.cam_base, self.cam_scale = cam_base, cam_scale
        # RAN action -> {"control": d, "camera": d, "sensors": d, "n_units": n}: measured change of each violation
        # ratio caused by the action's RAN part (beyond what the N6/application model predicts). Fitted by fit_ran.
        self.ran_effects = dict(ran_effects or {})

    def ran_calibrated(self, action_name):
        """A RAN action can be predicted (and hence certified/selected) only once its effect was calibrated."""
        return not CATALOGUE[action_name].ran or action_name in self.ran_effects

    def fit_ran(self, train_units, ran_actions, min_units=5):
        """RAN effect per action = mean over training units of (measured change vs. 'none') minus (change the
        N6/application model predicts for the action's non-RAN part). Needs >= min_units units with the action."""
        for a in ran_actions:
            d = {i: [] for i in SERVICES}
            for (w, _), u in train_units.items():
                if a not in u or "none" not in u:
                    continue
                y0 = u["none"]
                pb, p0 = self._predict_base(w, a, y0), self._predict_base(w, "none", y0)
                for i in SERVICES:
                    d[i].append((u[a].y[i] - y0.y[i]) - (pb[i] - p0[i]))
            n = len(d["control"])
            if n >= min_units:
                self.ran_effects[a] = {**{i: st.mean(v) for i, v in d.items()}, "n_units": n}
        return self

    def fit(self, train_rows):
        """Fit on training rows only: HTB efficiencies eta (measured per-queue bytes), then the camera
        frame-delay offset d_v^0 and sigmoid scale by least squares on the measured late-frame ratio."""
        self.eta = MODEL.fit_eta(train_rows)
        best = None
        for base in [x / 1000 for x in range(0, 81, 5)]:
            for scale in (0.002, 0.005, 0.01, 0.02, 0.04):
                err = 0.0
                for r in train_rows:
                    row = dict(r); row["camera_mbps"] = float(r.get("cam_sent_mbps") or r["camera_mbps"])
                    err += (MODEL.predict(row, self.eta, base, scale)["cam_late"] - float(r["cam_late"])) ** 2
                if best is None or err < best[0]:
                    best = (err, base, scale)
        _, self.cam_base, self.cam_scale = best
        return self

    def predict(self, workload, action_name, state):
        """Predicted violation ratios {control, camera, sensors} of `action_name`.

        state: observed outcome under the current configuration (no action), used for the control
        service, whose outcome is set outside N6 (paper: m_c = p_c from telemetry). For a RAN action the
        calibrated RAN effect is added; an uncalibrated RAN action is flagged (`_ran_uncalibrated`).
        """
        y = self._predict_base(workload, action_name, state)
        a = CATALOGUE[action_name]
        if a.ran:
            eff = self.ran_effects.get(action_name)
            if eff is None:
                y["_ran_uncalibrated"] = True
            else:
                for i in SERVICES:
                    y[i] = min(1.0, max(0.0, y[i] + eff[i]))
        return y

    def _predict_base(self, workload, action_name, state):
        """N6 + application part of the action (the RAN part is ignored here)."""
        a = CATALOGUE[action_name]
        cfg = configure(workload.as_dict(), a)
        row = {"parent_mbps": workload.parent_mbps, "camera_mbps": workload.camera_mbps * a.cam_rate_factor,
               "n_sensors": workload.n_sensors, "q1_min": cfg["q1_min"], "q1_max": cfg["q1_max"],
               "q3_min": cfg["q3_min"], "q3_max": cfg["q3_max"], "q3_leaf": "" if cfg["q3_leaf"] is None else cfg["q3_leaf"]}
        k = MODEL.predict(row, self.eta, self.cam_base, self.cam_scale)
        return {"control": state.y["control"], "camera": k["cam_late"], "sensors": k["fresh_viol"],
                "_rates": {"cam": k["r1"], "sens": k["r3"], "cap_cam": k["cap1"], "cap_sens": k["cap3"]}}

    def predicted_cost(self, y, action_name, p, breaches=0.0, control0=None):
        """Predicted production cost (eq. cost). breaches: survival breaches observed in the current window.
        With control0 (observed control miss ratio) the breaches are scaled by the predicted change of the
        control miss ratio (first-order model: breaches are runs of consecutive misses; R3-RAN: corr. 0.90,
        no misses -> no breaches), so an action that removes the misses also removes the breaches."""
        a = CATALOGUE[action_name]
        w = p.weights
        if control0 is not None and control0 > 0:
            breaches = breaches * y["control"] / control0
        from .data import breach_term
        return (w["control"] * (y["control"] + p.kappa_c * breach_term(breaches, p))
                + w["camera"] * (y["camera"] + p.kappa_v * (1 - a.cam_rate_factor))
                + w["sensors"] * y["sensors"])
