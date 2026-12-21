"""Unit tests for TG-CCS components.  Run: python -m unittest discover -s tests -v  (from tgccs/)."""
import math, random, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tgccs.actions import CATALOGUE, configure, affects, MBIT
from tgccs.conformal import quantile
from tgccs.data import Workload
from tgccs.gate import admissible
from tgccs import regimes


class TestConformal(unittest.TestCase):
    def test_quantile_rank(self):
        scores = list(range(1, 20))                 # n = 19
        self.assertEqual(quantile(scores, 0.1), 18)  # ceil(20 * 0.9) = 18th smallest
        self.assertEqual(quantile(scores, 0.5), 10)

    def test_quantile_too_few_units_is_infinite(self):
        self.assertTrue(math.isinf(quantile([0.1] * 8, 0.1)))   # needs n >= ceil(1/alpha) - 1 = 9
        self.assertFalse(math.isinf(quantile([0.1] * 9, 0.1)))

    def test_selected_action_guarantee_monte_carlo(self):
        """Theorem thm:safety: whatever the selection rule, P[selected action violates] <= alpha."""
        rnd = random.Random(7)
        alpha, eps, n, n_act, trials = 0.1, 0.2, 30, 6, 3000

        def unit():
            # true collateral change and a biased, noisy prediction for each action
            true = [rnd.uniform(-0.3, 0.4) for _ in range(n_act)]
            pred = [t - 0.1 + rnd.gauss(0, 0.15) for t in true]
            return true, pred

        def score(true, pred):
            return max(t - p for t, p in zip(true, pred))

        viol = 0
        for _ in range(trials):
            q = quantile([score(*unit()) for _ in range(n)], alpha)
            true, pred = unit()
            safe = [k for k in range(n_act) if pred[k] + q <= eps]
            if safe:
                k = min(safe, key=lambda j: pred[j])            # adversarial-looking rule: most optimistic prediction
                viol += true[k] > eps
        self.assertLessEqual(viol / trials, alpha + 0.02)

    def test_harm_only_score_guarantee_monte_carlo(self):
        """Harm-only score (max(0, D) - max(0, D_hat)) with test max(0, D_hat) + q <= eps keeps the guarantee
        under the same adversarial selection, and its quantile is never above the signed score's."""
        rnd = random.Random(11)
        alpha, eps, n, n_act, trials = 0.1, 0.2, 30, 6, 3000
        pos = lambda x: max(0.0, x)

        def unit():
            true = [rnd.uniform(-0.6, 0.4) for _ in range(n_act)]
            pred = [t - 0.1 + rnd.gauss(0, 0.15) for t in true]
            return true, pred

        viol = 0
        for _ in range(trials):
            cal = [unit() for _ in range(n)]
            q = quantile([max(pos(t) - pos(p) for t, p in zip(*u)) for u in cal], alpha)
            q_signed = quantile([max(t - p for t, p in zip(*u)) for u in cal], alpha)
            self.assertLessEqual(q, q_signed)
            true, pred = unit()
            safe = [k for k in range(n_act) if pos(pred[k]) + q <= eps]
            if safe:
                k = min(safe, key=lambda j: pred[j])
                viol += true[k] > eps
        self.assertLessEqual(viol / trials, alpha + 0.02)


class TestActions(unittest.TestCase):
    def test_configure_matches_campaign_base_profile(self):
        w = {"camera_mbps": 18, "n_sensors": 50, "parent_mbps": 22}
        c = configure(w, CATALOGUE["none"])
        self.assertEqual((c["q1_min"], c["q1_max"], c["q3_min"], c["q3_max"]), (18 * MBIT, 21 * MBIT, 1 * MBIT, 2 * MBIT))
        c = configure(w, CATALOGUE["tighten_camera_realloc_s_large"])
        self.assertEqual((c["q1_min"], c["q1_max"], c["q3_min"], c["q3_max"]), (14 * MBIT, 17 * MBIT, 6 * MBIT, 8 * MBIT))

    def test_kinds_and_affects(self):
        self.assertEqual(CATALOGUE["cam_rate_60"].kind, "app")
        self.assertEqual(CATALOGUE["headdrop_20"].kind, "n6")
        self.assertFalse(affects(CATALOGUE["realloc_s_large"], "control"))
        self.assertTrue(affects(CATALOGUE["cam_rate_60"], "control"))
        self.assertTrue(affects(CATALOGUE["headdrop_5"], "camera"))

    def test_ran_actions(self):
        from tgccs.actions import Action
        r = Action("ran_cap_camera_ul", ran=((1, "ul", 0, 20, 0),))
        self.assertEqual(r.kind, "ran")
        self.assertTrue(affects(r, "control"))
        self.assertEqual(r.knobs, 1)


class TestGate(unittest.TestCase):
    ACTS = ["none", "realloc_s_large", "headdrop_20", "cam_rate_60"]

    def test_n6_dominant_admits_all(self):
        adm, seg = admissible(self.ACTS, "sensors", {"RAN": 0.01, "UPF": 0.0, "N6": 0.99}, 0.5)
        self.assertEqual((set(adm), seg), (set(self.ACTS), "N6"))

    def test_ran_dominant_admits_only_application(self):
        adm, seg = admissible(self.ACTS, "control", {"RAN": 0.99, "UPF": 0.01, "N6": 0.0}, 0.5)
        self.assertEqual((set(adm), seg), ({"none", "cam_rate_60"}, "RAN"))

    def test_ran_dominant_admits_ran_actions(self):
        from tgccs.actions import Action
        CATALOGUE["_test_ran"] = Action("_test_ran", ran=((1, "ul", 0, 20, 0),))
        try:
            adm, seg = admissible(self.ACTS + ["_test_ran"], "control", {"RAN": 0.99, "UPF": 0.0, "N6": 0.01}, 0.5)
            self.assertEqual(set(adm), {"none", "cam_rate_60", "_test_ran"})
        finally:
            del CATALOGUE["_test_ran"]

    def test_no_telemetry_is_no_gate(self):
        adm, seg = admissible(self.ACTS, "control", None, 0.5)
        self.assertEqual(seg, "no-telemetry")
        self.assertEqual(set(adm), set(self.ACTS))


class TestRegimes(unittest.TestCase):
    def test_regime_boundaries(self):
        w = Workload(10, 50, 22)                 # lambda_s = 4 Mbit/s; rho_HD(20) = 71 * 8000 / 0.2 = 2.84 Mbit/s
        self.assertEqual(regimes.classify(w, 30e6, 10e6)[0], "plenty")       # S ~ 19.9 Mbit/s
        self.assertEqual(regimes.classify(w, 13.5e6, 10e6)[0], "contested")  # S ~ 3.4 Mbit/s
        self.assertEqual(regimes.classify(w, 12e6, 10e6)[0], "infeasible")   # S ~ 1.9 Mbit/s

    def test_prune_keeps_inaction(self):
        for r in ("plenty", "contested", "infeasible"):
            self.assertIn("none", regimes.prune(list(CATALOGUE), r))
        self.assertTrue(all(CATALOGUE[a].uses_app or a == "none" for a in regimes.prune(list(CATALOGUE), "infeasible")))


if __name__ == "__main__":
    unittest.main()
