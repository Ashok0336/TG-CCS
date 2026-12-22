"""Action catalogue and the N6 / camera configuration each action produces for a workload.

Mirrors campaign.apply_cell (base profile per workload; actions override parts of it).
"""
from dataclasses import dataclass, field

MBIT = 1_000_000


@dataclass(frozen=True)
class Action:
    name: str
    q3: tuple = None            # sensor queue (r_min, r_max) in bit/s
    q1_delta: tuple = None      # camera queue change (d_min, d_max) in bit/s
    q3_leaf: int = None         # head-drop limit L (None = FIFO)
    cam_rate_factor: float = 1.0
    ran: tuple = None           # RAN slice policies: ((sst, direction, min_ratio, max_ratio, dedicated_ratio), ...)
                                # direction "dl" | "ul" | "both"; ratios in percent (3GPP TS 28.541 RRMPolicyRatio)

    @property
    def kind(self):
        """'none', 'app' (application only), 'ran' (RAN slice policy, possibly with the application),
        or 'n6' (changes N6, possibly with the application or the RAN)."""
        if self.name == "none":
            return "none"
        if self.q3 is None and self.q1_delta is None and self.q3_leaf is None:
            return "ran" if self.ran else "app"
        return "n6"

    @property
    def uses_discard(self):
        return self.q3_leaf is not None

    @property
    def uses_app(self):
        return self.cam_rate_factor < 1.0

    @property
    def uses_ran(self):
        return bool(self.ran)

    @property
    def uses_realloc(self):
        return self.q3 is not None or self.q1_delta is not None

    @property
    def knobs(self):
        return sum(x is not None for x in (self.q3, self.q1_delta, self.q3_leaf)) + (self.cam_rate_factor < 1.0) + len(self.ran or ())


CATALOGUE = {a.name: a for a in [
    Action("none"),
    Action("realloc_s_small", q3=(3 * MBIT, 4 * MBIT)),
    Action("realloc_s_large", q3=(6 * MBIT, 8 * MBIT)),
    Action("headdrop_5", q3_leaf=5),
    Action("headdrop_20", q3_leaf=20),
    Action("headdrop_100", q3_leaf=100),
    Action("realloc_s_small_headdrop_20", q3=(3 * MBIT, 4 * MBIT), q3_leaf=20),
    Action("tighten_camera", q1_delta=(-4 * MBIT, -4 * MBIT)),
    Action("tighten_camera_realloc_s_large", q1_delta=(-4 * MBIT, -4 * MBIT), q3=(6 * MBIT, 8 * MBIT)),
    Action("cam_rate_60", cam_rate_factor=0.6),
    Action("cam_rate_60_headdrop_20", cam_rate_factor=0.6, q3_leaf=20),
]}

# RAN actions over O-RAN E2 (ran_e2.RanActuator): per-slice PRB quota (TS 28.541 RRMPolicyRatio) and per-slice
# proactive UL grant. Slices: SST 1 = camera (eMBB), 2 = motion control (URLLC), 3 = sensors (mMTC).
# ran item: (sst, "dl"|"ul"|"both", min %, max %, ded % [, ul_grant_period_slots, ul_grant_prb]).
# Registered into CATALOGUE only by enable_ran_actions() (controller --ran-xapp, freeze --with-ran), so N6-only
# freezes/evaluations and their unit construction are unchanged. A RAN action is only selectable once its effect
# is calibrated from counterfactual data (Predictor.fit_ran); until then the selector excludes it.
GRANT = (2, "ul", 0, 100, 0, 10, 10)            # URLLC: proactive UL grant every TDD period (10 slots), 10 PRB
RAN_CATALOGUE = {a.name: a for a in [
    Action("ran_ctrl_grant", ran=(GRANT,)),
    Action("ran_cam_ul40", ran=((1, "ul", 0, 40, 0),)),
    Action("ran_ctrl_grant_cam_ul40", ran=(GRANT, (1, "ul", 0, 40, 0))),
    Action("ran_sens_ul_min20", ran=((3, "ul", 20, 100, 0),)),
    Action("cam_rate_60_ran_ctrl_grant", cam_rate_factor=0.6, ran=(GRANT,)),
    # RAN + N6 combinations: a RAN-limited robot and an N6-limited sensor gateway at the same time need one
    # configuration that keeps both fixes (actions are absolute, so switching to an N6-only action drops the grant)
    Action("ran_ctrl_grant_realloc_s_small", q3=(3 * MBIT, 4 * MBIT), ran=(GRANT,)),
    Action("ran_ctrl_grant_headdrop_20", q3_leaf=20, ran=(GRANT,)),
    Action("ran_ctrl_grant_realloc_s_small_headdrop_20", q3=(3 * MBIT, 4 * MBIT), q3_leaf=20, ran=(GRANT,)),
]}


# Finer levels of the same RAN knobs, used ONLY to check that the coarse catalogue does not limit the results
# (paper Sec. 7, action-grid sensitivity; campaign_r3_ran_grid.json, python -m tgccs.grid). Never registered into
# CATALOGUE, so freezing, evaluation and the controller are unchanged by it.
RAN_GRID_CATALOGUE = {a.name: a for a in [
    Action("grid_cam_ul20", ran=((1, "ul", 0, 20, 0),)),
    Action("grid_cam_ul30", ran=((1, "ul", 0, 30, 0),)),
    Action("grid_cam_ul50", ran=((1, "ul", 0, 50, 0),)),
    Action("grid_cam_ul60", ran=((1, "ul", 0, 60, 0),)),
    Action("grid_ctrl_grant_p10_g5", ran=((2, "ul", 0, 100, 0, 10, 5),)),
    Action("grid_ctrl_grant_p10_g20", ran=((2, "ul", 0, 100, 0, 10, 20),)),
    Action("grid_ctrl_grant_p20_g10", ran=((2, "ul", 0, 100, 0, 20, 10),)),
    Action("grid_sens_ul_min10", ran=((3, "ul", 10, 100, 0),)),
    Action("grid_sens_ul_min30", ran=((3, "ul", 30, 100, 0),)),
]}

# R4 campaign (healthy start, one controlled disturbance per workload; campaign_r4.json). The robot's proactive
# uplink grant is part of the base configuration of every R4 cell (Configured-Grant-style provisioning), so it is
# not an action. Base N6 queues: camera [P-4, P-1], robot [1, 2], sensors [3, 6] Mbit/s. SST 1 camera, 3 sensors.
R4_BASE_Q3 = (3 * MBIT, 6 * MBIT)
MMTC_UL40 = (3, "ul", 0, 40, 0)
R4_CATALOGUE = {a.name: a for a in [
    Action("none"),
    Action("realloc_cam", q1_delta=(2 * MBIT, 1 * MBIT), q3=(1 * MBIT, 3 * MBIT)),
    Action("realloc_s_small", q1_delta=(-2 * MBIT, -2 * MBIT), q3=(5 * MBIT, 8 * MBIT)),
    Action("realloc_s_large", q1_delta=(-5 * MBIT, -4 * MBIT), q3=(8 * MBIT, 12 * MBIT)),
    Action("headdrop_20", q3_leaf=20),
    Action("realloc_s_small_headdrop_20", q1_delta=(-2 * MBIT, -2 * MBIT), q3=(5 * MBIT, 8 * MBIT), q3_leaf=20),
    Action("cam_rate_60", cam_rate_factor=0.6),
    Action("ran_mmtc_ul40", ran=(MMTC_UL40,)),
    Action("ran_embb_ul60", ran=((1, "ul", 60, 100, 0),)),
    Action("ran_mmtc_ul40_cam_rate_60", cam_rate_factor=0.6, ran=(MMTC_UL40,)),
    Action("realloc_cam_cam_rate_60", q1_delta=(2 * MBIT, 1 * MBIT), q3=(1 * MBIT, 3 * MBIT), cam_rate_factor=0.6),
    Action("ran_mmtc_ul40_headdrop_20", q3_leaf=20, ran=(MMTC_UL40,)),
]}
# intuitive rule in R4: give the threatened service more N6 capacity (the robot is provisioned with its grant)
RULE_R4 = {"sensors": "realloc_s_large", "camera": "realloc_cam", "control": None}
_BASE_Q3 = [1 * MBIT, 2 * MBIT]


def enable_r4_actions():
    """Switch the module to the R4 campaign: R4 catalogue, R4 base sensor queue, R4 rule (idempotent)."""
    CATALOGUE.clear()
    CATALOGUE.update(R4_CATALOGUE)
    _BASE_Q3[:] = list(R4_BASE_Q3)
    RULE.clear(); RULE.update(RULE_R4)
    return list(R4_CATALOGUE)


def enable_ran_actions():
    """Register the RAN actions in CATALOGUE (idempotent); returns their names. No-op in R4 mode, whose catalogue
    already contains its RAN actions (the R3 RAN actions assume a robot without its provisioned grant)."""
    if R4_MODE:
        return [a for a in CATALOGUE if CATALOGUE[a].ran]
    CATALOGUE.update(RAN_CATALOGUE)
    return list(RAN_CATALOGUE)


def affects(action, service):
    """Can `action` change `service`'s outcome? Motion control has strict priority and a guaranteed N6 rate
    above its load, so N6 actions cannot change it (verified: permutation test on the R2 campaign); the
    application action (radio-uplink contention) and RAN slice policies can. Every non-trivial action can
    affect the others."""
    if action.kind == "none":
        return False
    if service == "control":
        return action.uses_app or action.uses_ran
    return True


# the intuitive rule: give the threatened service more N6 capacity
RULE = {"sensors": "realloc_s_large", "camera": None, "control": None}
# Intuitive rule with RAN control: the same "give the threatened service more resources" logic, where the
# robot (motion control, strict priority at N6) gets the obvious RAN fix, a proactive uplink grant for its slice.
RULE_RAN = {"sensors": "realloc_s_large", "camera": None, "control": "ran_ctrl_grant"}


def configure(workload, action):
    """Queue configuration of `action` under `workload` (dict with camera_mbps, n_sensors, parent_mbps)."""
    parent = int(workload["parent_mbps"] * MBIT)
    q1 = [parent - 4 * MBIT, parent - 1 * MBIT]
    q3 = list(_BASE_Q3)
    if action.q1_delta:
        q1 = [q1[0] + action.q1_delta[0], q1[1] + action.q1_delta[1]]
    if action.q3:
        q3 = list(action.q3)
    q1 = [max(1 * MBIT, q1[0]), max(2 * MBIT, q1[1])]
    return {"q1_min": q1[0], "q1_max": q1[1], "q3_min": q3[0], "q3_max": q3[1],
            "q3_leaf": action.q3_leaf, "cam_rate_factor": action.cam_rate_factor, "ran": action.ran}


# R4 mode for every tool (controller, actuators, freeze, analyses): TGCCS_CAMPAIGN=r4 in the environment.
import os as _os
R4_MODE = _os.environ.get("TGCCS_CAMPAIGN", "").lower() == "r4"
# base RAN policy of every R4 configuration: the robot's Configured-Grant-style proactive uplink grant
R4_BASE_RAN = (GRANT,)
if R4_MODE:
    enable_r4_actions()
