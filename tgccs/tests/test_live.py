"""Tests for the live window KPIs and the controller logic (no testbed needed)."""
import sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tgccs.live import window_kpis


def seg_path(ue, key, t, ran, upf, n6, n3, n6p, e):
    ue[key] = t; n3[key] = t + ran; n6p[key] = t + ran + upf; e[key] = t + ran + upf + n6


class TestWindowKpis(unittest.TestCase):
    def setUp(self):
        self.ue, self.n3, self.n6, self.e = {}, {}, {}, {}

    def test_control_misses_and_breaches(self):
        # 10 control messages every 20 ms; messages 3 and 4 late (2 consecutive = 1 breach), 7 lost
        for s in range(10):
            t = 100 + s * 0.02
            d = 0.030 if s in (3, 4) else 0.005
            self.ue[(1, s, 0)] = t
            if s != 7:
                self.e[(1, s, 0)] = t + d
        k = window_kpis(self.ue, self.n3, self.n6, self.e, 100, 100.2, now=101)
        self.assertAlmostEqual(k["y"]["control"], 0.3)
        self.assertEqual(k["breaches"], 1)

    def test_camera_frame_late_if_any_fragment_late_or_missing(self):
        for fr in range(4):
            for fg in range(3):
                t = 100 + fr * 0.1
                self.ue[(2, fr, fg)] = t
                if not (fr == 1 and fg == 2):                       # frame 1 incomplete
                    self.e[(2, fr, fg)] = t + (0.15 if fr == 2 else 0.02)   # frame 2 late
        k = window_kpis(self.ue, self.n3, self.n6, self.e, 100, 100.4, now=101)
        self.assertAlmostEqual(k["y"]["camera"], 0.5)
        self.assertAlmostEqual(k["load"]["camera_mbps"], 12 * 1200 * 8 / 0.4 / 1e6)

    def test_sensor_aoi_violation(self):
        # one sensor updated every 100 ms with 50 ms delay: AoI in [50, 150] ms -> never above 200 ms
        for s in range(30):
            t = 99 + s * 0.1
            self.ue[(3, 0, s)] = t; self.e[(3, 0, s)] = t + 0.05
        k = window_kpis(self.ue, self.n3, self.n6, self.e, 100, 101, now=102)
        self.assertEqual(k["y"]["sensors"], 0.0)
        # same sensor but delivery stops at t=100.5: AoI exceeds 200 ms from about 100.65 on
        for s in range(15, 30):
            self.e.pop((3, 0, s), None)
        k = window_kpis(self.ue, self.n3, self.n6, self.e, 100, 101, now=102)
        self.assertGreater(k["y"]["sensors"], 0.3)
        self.assertLess(k["y"]["sensors"], 0.4)

    def test_segment_shares(self):
        for s in range(5):
            seg_path(self.ue, (1, s, 0), 100 + s * 0.02, 0.016, 0.0001, 0.0001, self.n3, self.n6, self.e)
            seg_path(self.ue, (3, 0, s), 100 + s * 0.1, 0.006, 0.0002, 0.03, self.n3, self.n6, self.e)
        k = window_kpis(self.ue, self.n3, self.n6, self.e, 100, 101, now=102)
        self.assertGreater(k["shares"]["control"]["RAN"], 0.98)
        self.assertGreater(k["shares"]["sensors"]["N6"], 0.8)


class TestController(unittest.TestCase):
    def test_ran_dominated_control_threat_never_triggers_n6_action(self):
        from tgccs.controller import Controller
        from tgccs.freeze import load_frozen
        from tgccs.actuators import Actuators
        frozen, pred = load_frozen()
        ctl = Controller("tgccs", frozen, pred, Actuators(18, dry_run=True), 22, 18, hold=0)
        k = {"y": {"control": 0.2, "camera": 0.0, "sensors": 0.0}, "breaches": 2,
             "shares": {"control": {"RAN": 0.99, "UPF": 0.005, "N6": 0.005}}, "load": {"n_sensors": 25}}
        d, _ = ctl.step(k, 0)
        self.assertEqual(d["threatened"], "control")
        self.assertEqual(d["gate"], "RAN")
        self.assertFalse(any(a for a in d["candidates"] if a not in ("cam_rate_60", "cam_rate_60_headdrop_20")))
        self.assertIn(d["action"], ("none", "cam_rate_60"))


class TestMultipleThreats(unittest.TestCase):
    def test_ran_limited_robot_does_not_block_sensor_correction(self):
        """Smoke-run regression: robot threatened by the RAN (application action already applied) and sensors
        threatened at N6 -> the decision must address the sensors with an N6 action."""
        from tgccs.controller import Controller
        from tgccs.freeze import load_frozen
        from tgccs.actuators import Actuators
        frozen, pred = load_frozen()
        frozen = dict(frozen); frozen["actions"] = list(frozen["actions"]) + [a for a in ("cam_rate_60", "cam_rate_60_headdrop_20") if a not in frozen["actions"]]
        ctl = Controller("tgccs", frozen, pred, Actuators(18, dry_run=True), 22, 18, hold=0)
        ctl.current = "cam_rate_60"
        k = {"y": {"control": 0.4, "camera": 0.0, "sensors": 1.0}, "breaches": 0,
             "shares": {"control": {"RAN": 0.99, "UPF": 0.005, "N6": 0.005}, "sensors": {"RAN": 0.01, "UPF": 0.0, "N6": 0.99}},
             "load": {"n_sensors": 75}}
        d, _ = ctl.step(k, 10)
        self.assertEqual(d["threatened"], "sensors")
        self.assertEqual(d["gate"], "N6")
        self.assertTrue(d["candidates"])


if __name__ == "__main__":
    unittest.main()
