"""Tests for the threats-to-validity analyses: learned baseline, coverage intervals, constrained regret,
gate robustness to clock offsets, action-grid sensitivity."""
import json, os, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tgccs.config import Params, HARNESS
from tgccs.data import Outcome, Workload
from tgccs.evaluate import clopper_pearson, safe_regret, KnnPolicy
from tgccs.gate_robustness import gate_class, perturb, evaluate as gate_eval
from tgccs.actions import RAN_GRID_CATALOGUE, CATALOGUE, enable_ran_actions
from tgccs import grid


def O(c, v, s, br=0.0):
    return Outcome({"control": c, "camera": v, "sensors": s}, br, {})


class TestStatistics(unittest.TestCase):
    def test_clopper_pearson(self):
        lo, hi = clopper_pearson(0, 90)
        self.assertEqual(lo, 0.0); self.assertAlmostEqual(hi, 0.0402, places=3)
        lo, hi = clopper_pearson(83, 90)
        self.assertLess(lo, 83 / 90); self.assertGreater(hi, 83 / 90)


class TestConstrainedRegret(unittest.TestCase):
    def test_unsafe_cheapest_action_is_not_the_oracle(self):
        p = Params()
        # sensors threatened; realloc_s_large is the cheapest (J = 3 x 0.31) but harms the camera by
        # 0.31 > epsilon 0.3; headdrop_20 is the cheapest SAFE action (J = 0.95)
        unit = {"none": O(0.0, 0.0, 1.0), "realloc_s_large": O(0.0, 0.31, 0.0), "headdrop_20": O(0.0, 0.0, 0.95)}
        # the oracle of the constrained problem is headdrop_20 (safe), not realloc_s_large
        self.assertAlmostEqual(safe_regret(unit, "headdrop_20", "sensors", p), 0.0)
        self.assertLess(safe_regret(unit, "realloc_s_large", "sensors", p), 0.0)   # bought by a violation
        self.assertGreater(safe_regret(unit, "none", "sensors", p), 0.0)


class TestKnnPolicy(unittest.TestCase):
    def test_picks_the_cheapest_measured_action_of_the_neighbours(self):
        p = Params()
        w1, w2 = Workload(10.0, 25, 18.0), Workload(18.0, 75, 26.0)
        train = {(w1, 1): {"none": O(0, 0, 1), "headdrop_20": O(0, 0, 0)},
                 (w2, 1): {"none": O(0, 1, 0), "headdrop_20": O(0, 1, 0.5)}}
        k = KnnPolicy(train, ["none", "headdrop_20"], p, k=1)
        self.assertEqual(k.decide(w1, O(0, 0, 1)), "headdrop_20")
        self.assertEqual(k.decide(w2, O(0, 1, 0)), "none")


class TestGateRobustness(unittest.TestCase):
    def test_classes_and_offsets(self):
        self.assertEqual(gate_class({"RAN": 20, "UPF": 0.3, "N6": 1}, 0.5), "RAN")
        self.assertEqual(gate_class({"RAN": 5, "UPF": 0.3, "N6": 30}, 0.5), "N6")
        self.assertEqual(perturb({"RAN": 1, "UPF": 0.2, "N6": 1}, 2, 0, 0), {"RAN": 3, "UPF": 0.0, "N6": 1})
        rows, _, n = gate_eval([("a", "control", {"RAN": 20.0, "UPF": 0.3, "N6": 0.5})], [0.0, 1.0], 0.5, trials=20)
        self.assertEqual(n, 1); self.assertEqual(rows[0]["all"], 1.0); self.assertEqual(rows[1]["all"], 1.0)


class TestActionGrid(unittest.TestCase):
    def test_grid_is_separate_from_the_catalogue(self):
        enable_ran_actions()
        self.assertFalse(set(RAN_GRID_CATALOGUE) & set(CATALOGUE))

    def test_grid_campaign_matches_the_grid_catalogue(self):
        acts = json.loads((HARNESS / "campaign_r3_ran_grid.json").read_text())["actions"]
        self.assertIn("none", acts)
        for name, a in RAN_GRID_CATALOGUE.items():
            self.assertEqual([tuple(x) for x in acts[name]["ran"]], list(a.ran))

    def test_catalogue_loss(self):
        enable_ran_actions()
        w = Workload(10.0, 50, 22.0)
        rows = []
        for rep in (1, 2):
            for act, (c, v, s) in {"none": (0.8, 0, 0), "ran_ctrl_grant": (0.1, 0, 0),
                                   "grid_ctrl_grant_p10_g20": (0.0, 0, 0)}.items():
                rows.append({"camera_mbps": "10", "n_sensors": "50", "parent_mbps": "22", "rep": str(rep), "action": act,
                             "ctrl_miss": str(c), "cam_late": str(v), "fresh_viol": str(s), "ctrl_breaches": "0"})
        res = grid.catalogue_loss(rows, Params(), dict(CATALOGUE), RAN_GRID_CATALOGUE)
        bc, jc, ba, ja = res[w.label()]
        self.assertEqual(bc, "ran_ctrl_grant"); self.assertEqual(ba, "grid_ctrl_grant_p10_g20"); self.assertGreater(jc, ja)


if __name__ == "__main__":
    unittest.main()
