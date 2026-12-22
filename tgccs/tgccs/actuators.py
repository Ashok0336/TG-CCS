"""Actuators: apply a TG-CCS action to the testbed (paper Sec. 3.4).

  N6Actuator   N6 queue configuration through OVSDB + Linux tc (via the ovs container), as in the campaign
  AppActuator  camera rate command written into the camera UE (/tmp/camera_rate_mbps, read by gen.py
               at every frame boundary)
  RanActuator  per-slice PRB quota (DL/UL) and per-slice proactive UL grant over O-RAN E2 (ran_e2.py)

Every apply() returns the wall-clock time it took, which the paper reports as the actuation latency.
"""
import importlib.util, subprocess, time
from .actions import CATALOGUE, R4_MODE, R4_BASE_RAN
from .config import HARNESS


def _harness(name):
    spec = importlib.util.spec_from_file_location(f"harness_{name}", HARNESS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    import sys
    sys.path.insert(0, str(HARNESS))          # campaign.py imports taps.py from its own folder
    spec.loader.exec_module(mod)
    return mod


class N6Actuator:
    def __init__(self, dry_run=False):
        self.dry_run = dry_run
        self._campaign = None if dry_run else _harness("campaign")
        if R4_MODE and not dry_run:            # R4 base queues (campaign_r4.json "base_queues")
            import json
            r4 = _harness("campaign_r4")
            cfg = json.loads((HARNESS / "campaign_r4.json").read_text())
            self._campaign.apply_cell = r4.patched_apply_cell(cfg["base_queues"])

    @staticmethod
    def action_dict(action):
        d = {}
        if action.q3 is not None:
            d["q3"] = list(action.q3)
        if action.q1_delta is not None:
            d["q1_delta"] = list(action.q1_delta)
        if action.q3_leaf is not None:
            d["q3_leaf"] = action.q3_leaf
        return d

    def apply(self, workload, action_name):
        t0 = time.time()
        d = self.action_dict(CATALOGUE[action_name])
        if not self.dry_run:
            self._campaign.apply_cell(workload.as_dict(), d)
        return time.time() - t0, d

    def restore_baseline(self):
        if not self.dry_run:
            self._campaign.restore_baseline()


class AppActuator:
    def __init__(self, camera_ue=None, dry_run=False):
        import os
        camera_ue = camera_ue or os.environ.get("TESTBED_PREFIX", "rfsim5g-") + "oai-nr-ue2"
        self.ue, self.dry_run = camera_ue, dry_run

    def set_rate(self, mbps):
        t0 = time.time()
        if not self.dry_run:
            subprocess.run(["docker", "exec", self.ue, "sh", "-c", f"echo {mbps:.3f} > /tmp/camera_rate_mbps"],
                           check=True, capture_output=True, timeout=10)
        return time.time() - t0

    def clear(self):
        if not self.dry_run:
            subprocess.run(["docker", "exec", self.ue, "rm", "-f", "/tmp/camera_rate_mbps"], capture_output=True, timeout=10)


# Per-slice PRB quota (TS 28.541 RRMPolicyRatio, DL/UL) + per-slice proactive UL grant over O-RAN E2:
# RanActuator -> slice-ctrl xApp (FlexRIC) -> E2 SLICE SM -> gNB pf_dl/pf_ul (branch ran-feasibility).
from .ran_e2 import RanActuator, RanError  # noqa: E402,F401


class Actuators:
    """Applies a full TG-CCS action (N6 part and application part) relative to the base configuration."""

    def __init__(self, nominal_camera_mbps, dry_run=False, ran_xapp=None):
        """ran_xapp: "host:port" of the slice-ctrl xApp (default $TGCCS_RAN_XAPP or 192.168.71.171:7000)."""
        self.n6, self.app = N6Actuator(dry_run), AppActuator(dry_run=dry_run)
        self.ran = RanActuator(ran_xapp, dry_run=dry_run)
        self.nominal = nominal_camera_mbps
        self.ran_active = False

    def apply(self, workload, action_name):
        a = CATALOGUE[action_name]
        t_n6, _ = self.n6.apply(workload, action_name)
        t_app = self.app.set_rate(self.nominal * a.cam_rate_factor)
        t_ran = 0.0
        ran = tuple(R4_BASE_RAN) + tuple(a.ran or ()) if R4_MODE else a.ran
        if ran or self.ran_active:
            # absolute, like the N6 part: install exactly the policy (5-tuples = quota, 7-tuples = quota + proactive
            # UL grant); slices not listed lose their policy. One diffed update (no window without the other
            # slices' policies); returns after the gNB echoed the new policy. R4: the base grant is always kept.
            try:
                t_ran = self.ran.apply(ran) if ran else self.ran.clear()
                self.ran_active = bool(ran)
            except RanError as e:                 # N6/app parts are applied; the RAN part is reported as failed
                return {"n6_s": round(t_n6, 3), "app_s": round(t_app, 3), "ran_s": None, "ran_error": str(e)[:200]}
        return {"n6_s": round(t_n6, 3), "app_s": round(t_app, 3), "ran_s": round(t_ran, 3)}

    def reset(self):
        self.app.clear()
        self.n6.restore_baseline()
        if R4_MODE:                       # R4 base configuration: the robot's grant only
            self.ran.apply(tuple(R4_BASE_RAN)); self.ran_active = True
        elif self.ran_active:
            self.ran.clear(); self.ran_active = False
