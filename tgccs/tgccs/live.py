"""Live segment telemetry and per-window KPIs for the closed-loop controller (paper Sec. 3.2, 4.1).

Streams the four taps (UE, N3, N6, E; see industrial_traffic/taps.py) from the containers in real time and
computes, for every window of W seconds, the observed state the controller needs:
  - per-service violation ratios (control deadline misses, late/incomplete camera frames, sensor AoI
    violations) and control survival breaches,
  - per-service segment delay shares sigma (RAN, UPF, N6),
  - the offered loads (camera Mbit/s, number of active sensors).
The KPI functions are pure (window_kpis) and unit-tested; LiveTelemetry only feeds them.
"""
import json, subprocess, threading, time
from collections import defaultdict

from . import SERVICES
from .config import value

KIND = {1: "control", 2: "camera", 3: "sensors"}
FRAG_BITS = 1200 * 8


def _pct_share(seg):
    tot = sum(seg.values())
    return {k: (v / tot if tot > 0 else 0.0) for k, v in seg.items()}


def window_kpis(ue, n3, n6, e, t0, t1, now=None, D_c=0.020, D_v=0.100, A_s=0.200, step=0.010):
    """KPIs for the packets SENT in [t0, t1) (UE timestamps). Dicts map key (kind, k1, k2) -> timestamp.

    A message not yet received by `now` counts as missed (lost or late), as in the offline metrics.
    """
    now = now if now is not None else max(e.values(), default=t1)
    sent = {k: t for k, t in ue.items() if t0 <= t < t1}
    out = {"y": {}, "breaches": 0, "shares": {}, "load": {}, "n": {}}
    # motion control: deadline misses and survival breaches (2 consecutive misses)
    ctrl = sorted((k[1], t) for k, t in sent.items() if k[0] == 1)
    miss = [(e.get((1, seq, 0)) is None or e[(1, seq, 0)] - t > D_c) for seq, t in ctrl]
    out["y"]["control"] = sum(miss) / len(miss) if miss else 0.0
    out["breaches"] = sum(1 for a, b in zip(miss, miss[1:]) if a and b)
    out["n"]["control"] = len(ctrl)
    # camera: a frame is on time if all fragments sent arrived within D_v of its first fragment
    frames = defaultdict(list)
    for k, t in sent.items():
        if k[0] == 2:
            frames[k[1]].append((k, t))
    late = 0
    for fr, frags in frames.items():
        g = min(t for _, t in frags)
        arr = [e.get(k) for k, _ in frags]
        late += any(a is None or a - g > D_v for a in arr)
    out["y"]["camera"] = late / len(frames) if frames else 0.0
    out["n"]["camera"] = len(frames)
    nfr = sum(len(v) for v in frames.values())
    out["load"]["camera_mbps"] = nfr * FRAG_BITS / max(1e-9, t1 - t0) / 1e6
    # sensors: AoI on a 10 ms grid; AoI(t) = t - generation time of the newest update received by t
    sids = {k[1] for k in sent if k[0] == 3}
    out["load"]["n_sensors"] = len(sids)
    deliveries = defaultdict(list)
    for k, ta in e.items():
        if k[0] == 3 and k[1] in sids and k in ue and ta <= now:
            deliveries[k[1]].append((ta, ue[k]))
    viol = tot = 0
    grid = [t0 + i * step for i in range(int((t1 - t0) / step))]
    for sid in sids:
        dl = sorted(deliveries[sid])
        j, newest = 0, None
        for t in grid:
            while j < len(dl) and dl[j][0] <= t:
                newest = dl[j][1] if newest is None else max(newest, dl[j][1]); j += 1
            tot += 1
            viol += newest is None or t - newest > A_s
    out["y"]["sensors"] = viol / tot if tot else 0.0
    out["n"]["sensors"] = len(sids)
    # segment shares over packets seen at all four points
    for kind, svc in KIND.items():
        seg = {"RAN": 0.0, "UPF": 0.0, "N6": 0.0}; m = 0
        for k, t in sent.items():
            if k[0] != kind or k not in n3 or k not in n6 or k not in e:
                continue
            seg["RAN"] += n3[k] - t; seg["UPF"] += n6[k] - n3[k]; seg["N6"] += e[k] - n6[k]; m += 1
        if m:
            out["shares"][svc] = _pct_share({s: max(0.0, v) for s, v in seg.items()})
            out["shares"][svc]["_matched"] = m
    return out


class LiveTelemetry:
    """Streams the four taps from the containers (telem_capture.py with output '-')."""

    def __init__(self, points=None, ran_kpm=None):
        """ran_kpm: optional ran_kpm.SliceKpm (per-slice E2SM-KPM); window() then also returns out["ran"]."""
        self.ran_kpm = ran_kpm
        if points is None:
            import importlib.util
            from .config import HARNESS
            spec = importlib.util.spec_from_file_location("harness_taps", HARNESS / "taps.py")
            mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
            points = mod.POINTS
        self.points = points
        self.store = {p: {} for p in ("UE", "N3", "N6", "E")}
        self.lock = threading.Lock()
        self.procs, self.threads = [], []

    def _reader(self, point, proc):
        for line in proc.stdout:
            if not line.startswith("["):
                continue
            ts, kind, k1, k2 = json.loads(line)
            key = (kind, k1, k2)
            with self.lock:
                self.store[point].setdefault(key, ts)

    def start(self, seconds):
        for point, c, iface, flags in self.points:
            cmd = ["docker", "exec", c, "python3", "-u", "/tmp/telem_capture.py", iface, point, str(seconds), "-"] + flags.split()
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
            th = threading.Thread(target=self._reader, args=(point, proc), daemon=True); th.start()
            self.procs.append(proc); self.threads.append(th)
        if self.ran_kpm is not None:
            self.ran_kpm.start(seconds)
        time.sleep(0.5)

    def snapshot(self, keep_after=None):
        with self.lock:
            if keep_after is not None:            # bound memory: drop old packets
                old = {k for k, t in self.store["UE"].items() if t < keep_after}
                for p in self.store:
                    for k in old:
                        self.store[p].pop(k, None)
            return {p: dict(d) for p, d in self.store.items()}

    def window(self, t0, t1, now=None):
        s = self.snapshot(keep_after=t0 - 30)
        A_s = value("services", "process_sensors", "aoi_target_ms") / 1000
        D_c = value("services", "motion_control", "deadline_ms") / 1000
        D_v = value("services", "camera_inspection", "frame_deadline_ms") / 1000
        out = window_kpis(s["UE"], s["N3"], s["N6"], s["E"], t0, t1, now or time.time(), D_c, D_v, A_s)
        # RAN observation (E2SM-KPM, 1 s indications): {sst: {prb_dl, prb_ul, thp_dl, thp_ul, n_ue, n_ind}}
        out["ran"] = self.ran_kpm.window(t0, t1) if self.ran_kpm is not None else {}
        return out

    def stop(self):
        if self.ran_kpm is not None:
            self.ran_kpm.stop()
        for p in self.procs:
            if p.poll() is None:
                p.terminate()
