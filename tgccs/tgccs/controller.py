#!/usr/bin/env python3
"""Live closed-loop TG-CCS controller (Algorithm alg:tgccs on the testbed).

  python -m tgccs.controller --duration 60 --policy tgccs --camera 18 --parent 22 [--window 1.0] [--log run.jsonl] [--dry-run]

Every window W it reads the live telemetry (LiveTelemetry), forms the observed state (violation ratios,
breaches, segment shares, loads), runs the selected policy and applies the chosen action with the
actuators. An applied action is held for at least `hold` windows (no flapping); the controller returns to
the base configuration when the model predicts that the base configuration no longer threatens any
service. Every window is logged as one JSON line.

Policies: tgccs (frozen model + gate + conformal test), model (no gate, no test), rule (intuitive rule),
none (observe only).

RAN (optional): --ran-xapp HOST:PORT enables RAN actions (per-slice PRB quota / proactive UL grant over E2; selected
only if calibrated in the frozen model); --ran-kpm-network NET --ran-kpm-conf FILE adds per-slice KPM to every
window (logged as "ran").
"""
import argparse, json, time

from . import SERVICES
from .actions import CATALOGUE, enable_ran_actions
from .config import Params
from .data import Outcome, Workload
from .freeze import load_frozen
from .selector import select, rule, threatened_service, Options
from .live import LiveTelemetry
from .actuators import Actuators


class Controller:
    def __init__(self, policy, frozen, predictor, actuators, parent_mbps, nominal_camera_mbps, hold=3, p=None):
        self.policy, self.f, self.pred, self.act = policy, frozen, predictor, actuators
        self.parent, self.nominal = parent_mbps, nominal_camera_mbps
        self.hold = hold
        self.p = p or Params(alpha=frozen["alpha"], epsilon=frozen["epsilon"], gamma=frozen["gamma"])
        self.current, self.since = "none", -10**9
        if policy == "tgccs":
            self.opt = Options(top_k=frozen["options"]["top_k"], prune=frozen["options"].get("prune", True))
        elif policy == "per_action":     # OpenTwin-style baseline: per-action calibrated margins, no gate
            self.opt = Options(gate=False, prune=False, per_action=True)
        else:
            self.opt = Options(gate=False, prune=False, conformal=False)

    def workload(self, k):
        n_s = max(1, k["load"].get("n_sensors", 1))
        return Workload(float(self.nominal), int(n_s), float(self.parent))

    def step(self, k_now, i):
        """One decision epoch. Returns (decision dict, actuation latency or None)."""
        y0 = Outcome(dict(k_now["y"]), float(k_now["breaches"]), {})
        w = self.workload(k_now)
        if self.policy == "none":
            return {"action": self.current, "threatened": threatened_service(y0, self.p), "reason": "observe"}, None
        if i - self.since < self.hold:
            return {"action": self.current, "threatened": threatened_service(y0, self.p), "reason": "hold"}, None
        if self.policy == "rule":
            d = rule(w, y0, self.f["actions"], self.p)
        else:
            q = self.f["q_per_action"] if self.policy == "per_action" else self.f["q"]
            d = select(w, y0, self.f["actions"], self.pred, self.p, q, self.f["scales"],
                       k_now["shares"] if self.policy == "tgccs" else None, self.opt, current=self.current)
        target = d.action
        # return to the base configuration when the model says the base no longer threatens anyone
        if self.current != "none" and d.threatened is None:
            base = self.pred.predict(w, "none", y0)
            if all(base[s] <= self.p.threat[s] for s in SERVICES if s != "control"):
                target = "none"
        lat = None
        if target != self.current:
            lat = self.act.apply(w, target)
            self.current, self.since = target, i
        return {"action": target, "threatened": d.threatened, "reason": d.reason, "gate": d.gate, "regime": d.regime,
                "candidates": d.candidates, "safe": d.safe}, lat


def run(args):
    frozen, pred = load_frozen(args.model)
    if args.ran_xapp:
        enable_ran_actions()      # RAN actions can be applied; they are selected only if calibrated in the frozen model
    act = Actuators(args.camera, dry_run=args.dry_run, ran_xapp=args.ran_xapp)
    if args.ran_xapp and not args.dry_run and not act.ran.ping():
        raise SystemExit(f"slice-ctrl xApp not reachable at {args.ran_xapp}")
    ctl = Controller(args.policy, frozen, pred, act, args.parent, args.camera, hold=args.hold)
    kpm = None
    if args.ran_kpm:                         # per-slice KPM from the slice-ctrl xApp (SQ_KPM): no extra xApps
        from .ran_kpm import XappSliceKpm
        kpm = XappSliceKpm(args.ran_xapp or "192.168.71.171:7000")
    elif args.ran_kpm_network:               # fallback: one KPM xApp container per slice
        from .ran_kpm import SliceKpm
        kpm = SliceKpm(args.ran_kpm_network, args.ran_kpm_conf, image=args.ran_kpm_image)
    tel = LiveTelemetry(ran_kpm=kpm); tel.start(args.duration + 2)
    log = open(args.log, "w") if args.log else None
    t_start = time.time(); i = 0
    try:
        time.sleep(args.window + args.grace)
        while time.time() - t_start < args.duration:
            t1 = time.time() - args.grace; t0 = t1 - args.window
            k = tel.window(t0, t1)
            t_dec = time.time()
            try:
                d, lat = ctl.step(k, i)
            except Exception as e:               # a failed step must not end the closed loop
                d, lat = {"action": ctl.current, "reason": f"step error: {e!r}"[:200]}, None
            rec = {"i": i, "t": round(t1 - t_start, 3), "y": {s: round(v, 4) for s, v in k["y"].items()}, "breaches": k["breaches"],
                   "shares": k["shares"], "load": k["load"], "ran": k.get("ran", {}),
                   "decision": d, "decide_ms": round((time.time() - t_dec) * 1000, 2),
                   "actuation": lat}
            if log:
                log.write(json.dumps(rec) + "\n"); log.flush()
            if args.verbose:
                print(f"[{rec['t']:6.1f}s] y={rec['y']} thr={d.get('threatened')} -> {d['action']} ({d.get('reason')}) {lat or ''}", flush=True)
            i += 1
            time.sleep(max(0.0, t_start + args.window * (i + 1) + args.grace - time.time()))
    finally:
        tel.stop()
        if args.reset:
            act.reset()
        if log:
            log.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--duration", type=float, default=60); ap.add_argument("--window", type=float, default=1.0)
    ap.add_argument("--grace", type=float, default=0.3, help="delay before a window is evaluated (late packets count as misses)")
    ap.add_argument("--policy", default="tgccs", choices=["tgccs", "model", "rule", "none", "per_action"])
    ap.add_argument("--camera", type=float, required=True, help="nominal camera rate (Mbit/s)")
    ap.add_argument("--parent", type=float, required=True, help="N6 capacity C (Mbit/s) of the base profile")
    ap.add_argument("--hold", type=int, default=3); ap.add_argument("--model"); ap.add_argument("--log")
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--no-reset", dest="reset", action="store_false")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--ran-xapp", help="enable RAN actions: slice-ctrl xApp HOST:PORT (e.g. 192.168.71.171:7000)")
    ap.add_argument("--ran-kpm", action="store_true", help="observe the RAN: per-slice E2SM-KPM from the --ran-xapp server (preferred)")
    ap.add_argument("--ran-kpm-network", help="fallback: KPM xApp containers on this docker network (churn-prone)")
    ap.add_argument("--ran-kpm-conf", help="flexric.conf for the KPM xApps (ran/gen/flexric.conf)")
    ap.add_argument("--ran-kpm-image", default="oai-gnb:e2-slicequota")
    run(ap.parse_args())


if __name__ == "__main__":
    main()
