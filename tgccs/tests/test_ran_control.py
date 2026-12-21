"""RAN control in the TG-CCS decision loop: catalogue, calibrated RAN effect, selection safety, wiring.
Run: python -m unittest discover -s tests -v  (from tgccs/)."""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tgccs import SERVICES
from tgccs.actions import CATALOGUE, RAN_CATALOGUE, enable_ran_actions
from tgccs.data import Outcome, Workload
from tgccs.freeze import load_frozen

RAN_DOMINANT = {"control": {"RAN": 0.99, "UPF": 0.005, "N6": 0.005}}


def _ctl(ran_effects, q=None, camera=18, parent=22):
    from tgccs.controller import Controller
    from tgccs.actuators import Actuators
    enable_ran_actions()
    frozen, pred = load_frozen()
    frozen = dict(frozen)
    frozen["actions"] = list(frozen["actions"]) + [a for a in RAN_CATALOGUE if a not in frozen["actions"]]
    if q is not None:
        frozen["q"] = q
    pred.ran_effects = dict(ran_effects)
    return Controller("tgccs", frozen, pred, Actuators(camera, dry_run=True), parent, camera, hold=0)


class TestRanCatalogue(unittest.TestCase):
    def test_registered_on_demand_only(self):
        names = enable_ran_actions()
        self.assertTrue(set(names) <= set(CATALOGUE))
        self.assertEqual(CATALOGUE["ran_ctrl_grant"].kind, "ran")
        self.assertEqual(CATALOGUE["cam_rate_60_ran_ctrl_grant"].kind, "ran")
        self.assertTrue(CATALOGUE["cam_rate_60_ran_ctrl_grant"].uses_app)

    def test_ran_items_are_valid_actuator_input(self):
        from tgccs.ran_e2 import normalize
        for a in RAN_CATALOGUE.values():
            normalize(a.ran)          # raises on a malformed item


class TestRanSelection(unittest.TestCase):
    K = {"y": {"control": 0.3, "camera": 0.0, "sensors": 0.0}, "breaches": 3, "shares": RAN_DOMINANT, "load": {"n_sensors": 25}}

    def test_uncalibrated_ran_actions_are_never_candidates(self):
        d, _ = _ctl({}).step(self.K, 0)
        self.assertEqual(d["gate"], "RAN")
        self.assertFalse([a for a in d["candidates"] if CATALOGUE[a].ran])
        self.assertFalse(CATALOGUE[d["action"]].ran)

    def test_calibrated_helpful_ran_action_is_selected(self):
        eff = {"ran_ctrl_grant": {"control": -0.25, "camera": 0.0, "sensors": 0.0, "n_units": 30}}
        d, lat = _ctl(eff, q=0.0).step(self.K, 0)
        self.assertEqual(d["gate"], "RAN")
        self.assertEqual(d["action"], "ran_ctrl_grant")
        self.assertIn("ran_s", lat)

    def test_ran_action_harming_another_service_is_not_certified(self):
        eff = {"ran_cam_ul40": {"control": -0.25, "camera": 0.6, "sensors": 0.0, "n_units": 30}}
        ctl = _ctl(eff, q=0.0, camera=10, parent=26)          # camera healthy here, so +0.6 is real harm
        w = ctl.workload(self.K)
        y0 = Outcome(dict(self.K["y"]), 3.0, {})
        self.assertLess(ctl.pred.predict(w, "none", y0)["camera"], 0.3)
        d, _ = ctl.step(self.K, 0)
        self.assertNotIn("ran_cam_ul40", d["safe"])
        self.assertNotEqual(d["action"], "ran_cam_ul40")


class TestRanN6Combination(unittest.TestCase):
    def test_ran_gate_admits_ran_n6_combinations_only_with_a_ran_part(self):
        from tgccs.gate import admissible
        enable_ran_actions()
        acts = ["none", "realloc_s_small", "headdrop_20", "cam_rate_60", "ran_ctrl_grant", "ran_ctrl_grant_realloc_s_small"]
        adm, seg = admissible(acts, "control", RAN_DOMINANT["control"], 0.5)
        self.assertEqual(seg, "RAN")
        self.assertEqual(set(adm), {"none", "cam_rate_60", "ran_ctrl_grant", "ran_ctrl_grant_realloc_s_small"})

    def test_combination_keeps_the_n6_fix_when_the_robot_needs_the_ran(self):
        """Robot RAN-limited while the sensor reallocation is active: the calibrated RAN+N6 combination keeps the
        sensor fix (no collateral change for sensors), whereas the RAN-only action would undo it."""
        eff = {"ran_ctrl_grant": {"control": -0.5, "camera": 0.0, "sensors": 0.0, "n_units": 30},
               "ran_ctrl_grant_realloc_s_small": {"control": -0.5, "camera": 0.0, "sensors": 0.0, "n_units": 30}}
        ctl = _ctl(eff, q=0.0, camera=10, parent=26)
        ctl.current = "realloc_s_small"
        k = {"y": {"control": 0.6, "camera": 0.0, "sensors": 0.0}, "breaches": 4, "shares": RAN_DOMINANT, "load": {"n_sensors": 25}}
        w, y0 = ctl.workload(k), Outcome(dict(k["y"]), 4.0, {})
        self.assertGreater(ctl.pred.predict(w, "ran_ctrl_grant", y0)["sensors"] - ctl.pred.predict(w, "realloc_s_small", y0)["sensors"], 0.5)
        d, _ = ctl.step(k, 10)
        self.assertNotIn("ran_ctrl_grant", d["safe"])                # would undo the sensor fix
        self.assertEqual(d["gate"], "RAN")
        self.assertEqual(d["action"], "ran_ctrl_grant_realloc_s_small")
        self.assertEqual(CATALOGUE[d["action"]].q3, CATALOGUE["realloc_s_small"].q3)


class TestFitRan(unittest.TestCase):
    def test_effect_is_measured_change_beyond_the_n6_model(self):
        enable_ran_actions()
        _, pred = load_frozen()
        units = {}
        for rep in range(6):
            w = Workload(18.0, 25, 22.0)
            y0 = Outcome({"control": 0.3, "camera": 0.1, "sensors": 0.0}, 0, {})
            ya = Outcome({"control": 0.05, "camera": 0.1, "sensors": 0.0}, 0, {})
            units[(w, rep)] = {"none": y0, "ran_ctrl_grant": ya}
        pred.fit_ran(units, ["ran_ctrl_grant", "ran_cam_ul40"])
        self.assertAlmostEqual(pred.ran_effects["ran_ctrl_grant"]["control"], -0.25, places=6)
        self.assertEqual(pred.ran_effects["ran_ctrl_grant"]["n_units"], 6)
        self.assertNotIn("ran_cam_ul40", pred.ran_effects)          # no data -> stays uncalibrated
        y = pred.predict(Workload(18.0, 25, 22.0), "ran_ctrl_grant", Outcome({"control": 0.3, "camera": 0.1, "sensors": 0.0}, 0, {}))
        self.assertAlmostEqual(y["control"], 0.05, places=6)
        self.assertTrue(pred.predict(Workload(18.0, 25, 22.0), "ran_cam_ul40", Outcome({s: 0.0 for s in SERVICES}, 0, {})).get("_ran_uncalibrated"))


class TestCampaignConsistency(unittest.TestCase):
    def test_campaign_ran_actions_match_the_catalogue(self):
        """campaign_r3_ran.json / campaign_ran_smoke.json must apply exactly what the controller will apply."""
        import json
        from tgccs.config import HARNESS
        for f in ("campaign_r3_ran.json", "campaign_ran_smoke.json"):
            acts = json.loads((HARNESS / f).read_text())["actions"]
            for name, a in RAN_CATALOGUE.items():
                self.assertIn(name, acts, f)
                self.assertEqual([tuple(x) for x in acts[name]["ran"]], list(a.ran), f"{f}:{name}")
                self.assertEqual(acts[name].get("q3_leaf"), a.q3_leaf, f"{f}:{name}")
                self.assertEqual(tuple(acts[name]["q3"]) if "q3" in acts[name] else None, a.q3, f"{f}:{name}")


class TestWiring(unittest.TestCase):
    def test_actuators_take_the_xapp_address(self):
        from tgccs.actuators import Actuators
        a = Actuators(18, dry_run=True, ran_xapp="10.0.0.1:7001")
        self.assertEqual(a.ran.xapp_cmd, "10.0.0.1:7001")

    def test_live_window_carries_ran_kpm(self):
        from tgccs.live import LiveTelemetry

        class FakeKpm:
            def window(self, t0, t1): return {2: {"prb_ul": 6000.0, "thp_ul": 0.08}}
            def start(self, s): pass
            def stop(self): pass
        tel = LiveTelemetry(points=[], ran_kpm=FakeKpm())
        self.assertEqual(tel.window(0, 1, now=2)["ran"][2]["prb_ul"], 6000.0)


if __name__ == "__main__":
    unittest.main()


class TestBaseStateUnderActiveRanPolicy(unittest.TestCase):
    """Regression (2026-12-14, closed loop): with a robot grant active the observed control miss is ~0; predictions
    must start from the state without the grant, otherwise dropping the grant looks harmless."""
    def test_base_state_removes_active_ran_effect(self):
        from tgccs.actions import enable_ran_actions
        from tgccs.data import Outcome
        from tgccs.selector import base_state
        enable_ran_actions()

        class P:
            ran_effects = {"ran_ctrl_grant": {"control": -0.79, "camera": 0.04, "sensors": 0.0}}
        y0 = Outcome({"control": 0.0, "camera": 0.7, "sensors": 1.0}, 0.0, {})
        self.assertAlmostEqual(base_state(y0, "ran_ctrl_grant", P).y["control"], 0.79)
        self.assertIs(base_state(y0, "none", P), y0)
        self.assertIs(base_state(y0, "headdrop_20", P), y0)
