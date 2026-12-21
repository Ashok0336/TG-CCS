#!/usr/bin/env python3
"""Offline tests for the RAN actuator (ran_e2.py) and per-slice KPM (ran_kpm.py); no gNB needed.

A fake slice-ctrl xApp server implements the same UDP protocol and echoes installed policies the way
the gNB does (label rrm:min,max,ded,sst,sd,per,prb), so RanActuator's diffing, verification and
validation are exercised end to end.   python -m unittest discover -s tests -v  (from tgccs/)
"""
import json, socket, sys, threading, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tgccs import ran_e2 as ra  # noqa: E402
from tgccs import ran_kpm as rk  # noqa: E402


class FakeXapp(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.bind(("127.0.0.1", 0))
        self.port = self.s.getsockname()[1]
        self.pol = {"dl": {}, "ul": {}}
        self.log = []

    def run(self):
        while True:
            data, addr = self.s.recvfrom(4096)
            cmd = data.decode(); self.log.append(cmd)
            verb, _, rest = cmd.partition(" ")
            if verb == "ping":
                rep = "pong"
            elif verb == "get":
                rep = json.dumps({"dl": [{"id": i, "label": l} for i, l in sorted(self.pol["dl"].items())],
                                  "ul": [{"id": i, "label": l} for i, l in sorted(self.pol["ul"].items())],
                                  "ues": [{"rnti": "4601", "dl": 1, "ul": 1}, {"rnti": "4602", "dl": -1, "ul": 2}]})
            else:
                d, _, arg = rest.partition(" ")
                dirs = ("dl", "ul") if d == "both" else (d,)
                for dd in dirs:
                    if verb == "del":
                        for i in arg.split(","):
                            self.pol[dd].pop(int(i), None)
                    else:
                        for item in arg.split(";"):
                            i, p = item.split(":")
                            self.pol[dd][int(i)] = "rrm:" + p
                rep = "ok"
            self.s.sendto(rep.encode(), addr)


class TestActuator(unittest.TestCase):
    def setUp(self):
        self.x = FakeXapp(); self.x.start()
        self.r = ra.RanActuator(f"127.0.0.1:{self.x.port}")

    def test_set_quota_both_returns_seconds(self):
        dt = self.r.set_quota(2, 20, 80, 10)
        self.assertIsInstance(dt, float)
        self.assertEqual(self.x.pol["dl"][2], "rrm:20,80,10,2,112233,0,0")
        self.assertEqual(self.x.pol["ul"][2], "rrm:20,80,10,2,112233,0,0")

    def test_grant_and_quota_compose(self):
        self.r.set_ul_grant(2, 10, 10)
        self.r.set_quota(2, 0, 50, 0, direction="ul")
        self.assertEqual(self.x.pol["ul"][2], "rrm:0,50,0,2,112233,10,10")   # grant kept
        self.r.set_quota(1, 0, 30, 0, direction="ul")
        self.assertEqual(set(self.x.pol["ul"]), {1, 2})                        # other slice kept
        self.assertEqual(self.x.pol["dl"], {})

    def test_apply_is_absolute_and_clear(self):
        self.r.apply(((1, "ul", 0, 30, 0), (2, "ul", 0, 100, 0, 10, 10), (2, "dl", 10, 100, 0)))
        self.assertEqual(self.x.pol["ul"], {1: "rrm:0,30,0,1,ffffff,0,0", 2: "rrm:0,100,0,2,112233,10,10"})
        self.assertEqual(self.x.pol["dl"], {2: "rrm:10,100,0,2,112233,0,0"})
        self.r.apply([[3, "both", 0, 20, 0]])                                  # JSON lists too
        self.assertEqual(set(self.x.pol["ul"]), {3}); self.assertEqual(set(self.x.pol["dl"]), {3})
        self.r.clear()
        self.assertEqual(self.x.pol, {"dl": {}, "ul": {}})

    def test_sync_keeps_foreign_policies(self):
        self.x.pol["ul"][1] = "rrm:0,40,0,1,ffffff,0,0"                        # installed by someone else
        r2 = ra.RanActuator(f"127.0.0.1:{self.x.port}")
        r2.set_quota(2, 0, 60, 0, direction="ul")
        self.assertIn(1, self.x.pol["ul"])

    def test_validation(self):
        for bad in [[(2, "ul", 50, 20, 0)], [(2, "ul", 0, 101, 0)], [(9, "ul", 0, 50, 0)], [(2, "up", 0, 50, 0)],
                    [(2, "ul", 0, 50)], [(2, "ul", 0.5, 50, 0)], [(2, "ul", 0, 50, 60)],
                    [(2, "ul", 0, 50, 0), (2, "both", 0, 40, 0)], [(2, "ul", 0, 50, 0, -1, 0)]]:
            with self.assertRaises(ValueError, msg=bad):
                self.r.apply(bad)

    def test_dry_run_and_ue_slices(self):
        self.assertLess(ra.RanActuator(dry_run=True).set_quota(2, 0, 50), 0.01)
        self.assertEqual(self.r.ue_slices(), {"4601": (1, 1), "4602": (-1, 2)})
        self.assertTrue(self.r.ping())

    def test_unreachable(self):
        r = ra.RanActuator("127.0.0.1:9", timeout=0.2, retries=0, ctrl_timeout=0.2)
        self.assertFalse(r.ping())
        with self.assertRaises(ra.RanError):
            r.apply([(2, "ul", 0, 50, 0)])


SAMPLE = """
      1 KPM ind_msg latency = 123 [us]
UE ID type = gNB, amf_ue_ngap_id = 3
ran_ue_id = 3
RRU.PrbTotDl = 99999 [PRBs]
DRB.UEThpDl = 99999.00 [kbps]
      2 KPM ind_msg latency = 123 [us]
UE ID type = gNB, amf_ue_ngap_id = 3
ran_ue_id = 3
DRB.UEThpDl = 8000.00 [kbps]
DRB.UEThpUl = 1000.00 [kbps]
RRU.PrbTotDl = 11000 [PRBs]
RRU.PrbTotUl = 2000 [PRBs]
UE ID type = gNB, amf_ue_ngap_id = 4
ran_ue_id = 4
DRB.UEThpDl = 2000.00 [kbps]
RRU.PrbTotDl = 1000 [PRBs]
      3 KPM ind_msg latency = 123 [us]
UE ID type = gNB, amf_ue_ngap_id = 3
ran_ue_id = 3
DRB.UEThpDl = 6000.00 [kbps]
RRU.PrbTotDl = 9000 [PRBs]
"""


class TestActuatorsIntegration(unittest.TestCase):
    def test_actuators_apply_ran_action_dry_run(self):
        from tgccs.actions import Action, CATALOGUE
        from tgccs.actuators import Actuators
        CATALOGUE["_t_ran"] = Action("_t_ran", ran=((2, "ul", 0, 100, 0, 10, 10), (1, "ul", 0, 40, 0)))
        try:
            act = Actuators(18.0, dry_run=True)
            act.ran = ra.RanActuator(dry_run=True)
            class W:
                def as_dict(self): return {"camera_mbps": 18, "n_sensors": 50, "parent_mbps": 22}
            t = act.apply(W(), "_t_ran")
            self.assertIn("ran_s", t)
            self.assertEqual(act.ran._want["ul"], {2: (0, 100, 0, 10, 10), 1: (0, 40, 0, 0, 0)})
            act.apply(W(), "none")
            self.assertEqual(act.ran._want, {"dl": {}, "ul": {}})
        finally:
            del CATALOGUE["_t_ran"]


class TestKpm(unittest.TestCase):
    def test_parse_and_aggregate(self):
        got, clock = [], iter([10.0, 11.0, 12.0])
        rk.parse_stream(SAMPLE.splitlines(), 2, lambda *a: got.append(a), clock=lambda: next(clock))
        self.assertEqual([g[2] for g in got], [1, 2, 2, 3])
        w = rk.aggregate(got, 10.5, 13)                 # indications 2 and 3; first (cumulative) dropped
        self.assertEqual(w[2]["n_ind"], 2)
        self.assertEqual(w[2]["n_ue"], 2)
        self.assertAlmostEqual(w[2]["prb_dl"], (12000 + 9000) / 2)
        self.assertAlmostEqual(w[2]["thp_dl"], (10.0 + 6.0) / 2)        # Mbit/s, summed over UEs
        self.assertAlmostEqual(w[2]["prb_ul"], 2000 / 2)
        self.assertEqual(rk.aggregate(got, 20, 30), {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
