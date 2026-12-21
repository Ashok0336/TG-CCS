"""Counterfactual campaign data: units of (workload, repetition) with the measured outcome of every action."""
import csv, json, math, re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from . import SERVICES

KPI_COL = {"control": "ctrl_miss", "camera": "cam_late", "sensors": "fresh_viol"}


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return math.nan


@dataclass(frozen=True)
class Workload:
    camera_mbps: float
    n_sensors: int
    parent_mbps: float

    def as_dict(self):
        return {"camera_mbps": self.camera_mbps, "n_sensors": self.n_sensors, "parent_mbps": self.parent_mbps}

    def label(self):
        return f"cam{self.camera_mbps:g}_s{self.n_sensors}_p{self.parent_mbps:g}"


@dataclass
class Outcome:
    y: dict             # violation ratio per service (control miss, camera late, sensor AoI violation)
    breaches: float     # control survival breaches in the analysis window
    row: dict           # raw CSV row

    def cost(self, p, cam_rate_factor=1.0):
        """Measured production cost J (paper eq. cost)."""
        w = p.weights
        breaches_per_min = self.breaches / (p.window_s / 60)
        q_v = 1.0 - cam_rate_factor
        return (w["control"] * (self.y["control"] + p.kappa_c * breaches_per_min)
                + w["camera"] * (self.y["camera"] + p.kappa_v * q_v)
                + w["sensors"] * self.y["sensors"])


def load_rows(paths):
    rows = []
    for path in paths:
        with open(path) as f:
            rows += [r for r in csv.DictReader(f) if r.get("status") == "ok"]
    return rows


def workload_of(r):
    return Workload(float(r["camera_mbps"]), int(float(r["n_sensors"])), float(r["parent_mbps"]))


def outcome_of(r):
    return Outcome({s: fnum(r[c]) for s, c in KPI_COL.items()}, fnum(r["ctrl_breaches"]), r)


def build_units(rows):
    """{(workload, rep): {action: Outcome}}; keeps the last row if a cell was repeated."""
    units = defaultdict(dict)
    for r in rows:
        units[(workload_of(r), int(r["rep"]))][r["action"]] = outcome_of(r)
    return dict(units)


def common_actions(units):
    """Actions measured in every unit (the counterfactual action set)."""
    sets = [set(u) for u in units.values()]
    return sorted(set.intersection(*sets)) if sets else []


def split(units, rule):
    """rule = {"test": {field: [values]}, "calibration": {...}} -> {"train"|"calibration"|"test": {key: unit}}"""
    def match(w, cond):
        return all(getattr(w, k) in [float(v) if k != "n_sensors" else int(v) for v in vals] for k, vals in cond.items())
    out = {"train": {}, "calibration": {}, "test": {}}
    for key, u in units.items():
        w = key[0]
        part = "test" if match(w, rule["test"]) else "calibration" if match(w, rule["calibration"]) else "train"
        out[part][key] = u
    return out


TAG = re.compile(r"cam(?P<c>[\d.]+)_s(?P<s>\d+)_p(?P<p>[\d.]+)_(?P<a>.+)_r(?P<r>\d+)_segments\.json$")


def load_segment_shares(telemetry_dir):
    """{(workload, action): {service: {"RAN": share, "UPF": share, "N6": share}}} averaged over repetitions."""
    acc = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    name = {"motion_control": "control", "camera_inspection": "camera", "process_sensors": "sensors"}
    for f in Path(telemetry_dir).glob("*_segments.json"):
        m = TAG.match(f.name)
        if not m:
            continue
        w = Workload(float(m["c"]), int(m["s"]), float(m["p"]))
        d = json.loads(f.read_text())
        for svc_long, svc in name.items():
            if svc_long in d and d[svc_long].get("share"):
                for seg, v in d[svc_long]["share"].items():
                    if v is not None:
                        acc[(w, m["a"])][svc][seg].append(v)
    return {k: {svc: {seg: sum(v) / len(v) for seg, v in segs.items()} for svc, segs in by.items()}
            for k, by in acc.items()}
