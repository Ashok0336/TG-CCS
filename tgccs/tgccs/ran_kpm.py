"""Per-slice E2SM-KPM observation for the TG-CCS live controller (stdlib only).

    kpm = SliceKpm(network="rfsim5g-oai-public-net", conf="/path/flexric.conf", image="oai-gnb:e2-slicequota")
    kpm.start()                     # one long-lived KPM xApp per slice (do NOT restart per window)
    ...
    kpm.window(t0, t1)  -> {sst: {"prb_dl", "prb_ul", "thp_dl", "thp_ul", "n_ue", "n_ind"}}
    kpm.stop()
  or, preferred for experiments, from the long-running slice-ctrl xApp (SQ_KPM set; no subscription churn):
    kpm = XappSliceKpm("192.168.71.171:7000")

window() aggregates the 1 s KPM indications (REPORT style 4, S-NSSAI condition) whose arrival time is in
[t0, t1): per indication it sums over the slice's UEs, then averages over the indications.
  prb_dl / prb_ul  PRBs allocated to the slice per KPM period (RRU.PrbTotDl/Ul delta; per 1 s period)
  thp_dl / thp_ul  Mbit/s (DRB.UEThpDl/Ul, RLC PDU volume / period)
Slices without indications in the window are omitted. The first indication of each subscription
(cumulative since attach) is dropped. Requires the gNB KPM fixes from ran_slice_quota.patch.

Why long-lived: repeated subscribe/unsubscribe from several short-lived xApps stalled FlexRIC 2.0.0 in
testing (docs/ran_feasibility_2026-12.md, Sec. 6).
"""
import json, re, socket, subprocess, threading, time
from collections import defaultdict
from pathlib import Path

SST_SD = {1: "ffffff", 2: "112233", 3: "334455"}
_LINE = re.compile(r"^(DRB\.\w+|RRU\.\w+) = (-?[\d.]+)")
_FIELDS = {"RRU.PrbTotDl": "prb_dl", "RRU.PrbTotUl": "prb_ul", "DRB.UEThpDl": "thp_dl", "DRB.UEThpUl": "thp_ul"}


def parse_stream(lines, sst, emit, clock=time.time):
    """xapp_kpm_slice stdout -> emit(sst, t_arrival, indication_index, {field: value}) per UE record"""
    ind, rec, t = 0, None, None
    for raw in lines:
        line = raw.strip()
        if "KPM ind_msg latency" in line:
            if rec is not None:
                emit(sst, t, ind, rec)
                rec = None
            ind += 1
            t = clock()
            continue
        if line.startswith("UE ID type"):
            if rec is not None:
                emit(sst, t, ind, rec)
            rec = {}
            continue
        m = _LINE.match(line)
        if m and rec is not None and m.group(1) in _FIELDS:
            v = float(m.group(2))
            rec[_FIELDS[m.group(1)]] = v / 1000.0 if m.group(1).startswith("DRB.UEThp") else v
    if rec is not None:
        emit(sst, t, ind, rec)


def aggregate(samples, t0, t1):
    """samples: list of (sst, t, ind, rec). Sum per (sst, ind) over UEs, then mean over indications."""
    per = defaultdict(lambda: defaultdict(float))
    ues = defaultdict(int)
    for sst, t, ind, rec in samples:
        if ind <= 1 or t is None or not (t0 <= t < t1):
            continue
        for k, v in rec.items():
            per[(sst, ind)][k] += v
        ues[(sst, ind)] += 1
    out = {}
    for sst in sorted({k[0] for k in per}):
        inds = [k for k in per if k[0] == sst]
        out[sst] = {f: round(sum(per[i].get(f, 0.0) for i in inds) / len(inds), 3)
                    for f in ("prb_dl", "prb_ul", "thp_dl", "thp_ul")}
        out[sst]["n_ue"] = max(ues[i] for i in inds)
        out[sst]["n_ind"] = len(inds)
    return out


class XappSliceKpm:
    """Per-slice KPM from the long-running slice-ctrl xApp (started with SQ_KPM): no extra xApps, no
    subscription churn. Same interface as SliceKpm: start() / window(t0, t1) / stop()."""

    def __init__(self, xapp="192.168.71.171:7000", timeout=3.0):
        host, port = xapp.rsplit(":", 1)
        self.addr, self.timeout = (host, int(port)), timeout
        self.ready = []

    def _query(self, since_us):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(self.timeout)
            s.sendto(f"kpm {int(since_us)}".encode(), self.addr)
            rep = s.recvfrom(65535)[0].decode()
        if not rep.startswith("{"):
            raise RuntimeError(f"slice-ctrl xApp: {rep}")
        return json.loads(rep)

    def start(self, duration_s=None, ready_timeout_s=10):
        """Wait until every subscribed slice has reported (the xApp subscribes at its own start)."""
        deadline = time.time() + ready_timeout_s
        while time.time() < deadline:
            try:
                d = self._query(0)
                self.ready = sorted(int(k) for k, v in d["slices"].items() if v)
                if d["slices"] and len(self.ready) == len(d["slices"]):
                    break
            except (OSError, RuntimeError, ValueError):
                pass
            time.sleep(0.5)
        return self.ready

    def window(self, t0, t1):
        """{sst: {prb_dl, prb_ul, thp_dl, thp_ul (Mbit/s), n_ue, n_ind}} averaged over the 1 s indications that
        arrived in [t0, t1); {} if the xApp cannot be reached (observation must never break the control loop)."""
        try:
            d = self._query((t0 - 1.0) * 1e6)
        except (OSError, RuntimeError, ValueError):
            return {}
        out = {}
        for sst, rows in d["slices"].items():
            rows = [r for r in rows if t0 * 1e6 <= r[0] < t1 * 1e6]
            if not rows:
                continue
            n = len(rows)
            out[int(sst)] = {"prb_dl": round(sum(r[2] for r in rows) / n, 3), "prb_ul": round(sum(r[3] for r in rows) / n, 3),
                             "thp_dl": round(sum(r[4] for r in rows) / n / 1000, 3), "thp_ul": round(sum(r[5] for r in rows) / n / 1000, 3),
                             "n_ue": max(r[1] for r in rows), "n_ind": n}
        return out

    def stop(self):
        pass


class SliceKpm:
    def __init__(self, network, conf, image="oai-gnb:e2-slicequota", slices=(1, 2, 3), keep_s=300):
        self.network, self.conf, self.image = network, str(Path(conf).resolve()), image
        self.slices, self.keep_s = tuple(slices), keep_s
        self.samples, self.lock = [], threading.Lock()
        self.procs, self.threads, self.names = [], [], []
        self.ready, self.end = [], 0.0

    def _emit(self, sst, t, ind, rec):
        with self.lock:
            self.samples.append((sst, t, ind, rec))
            cut = time.time() - self.keep_s
            if len(self.samples) > 5000:
                self.samples = [s for s in self.samples if s[1] is None or s[1] >= cut]

    def start(self, duration_s=86400, ready_timeout_s=30):
        """Start one KPM xApp per slice and return once every slice has delivered an indication (or after
        ready_timeout_s): subscription set-up must not overlap the first E2 controls (FlexRIC queues them)."""
        for sst in self.slices:
            name = f"tgccs-kpm-sst{sst}-{int(time.time())}"
            env = ["-e", f"XAPP_DURATION={int(duration_s)}", "-e", f"KPM_SST={sst}"]
            if SST_SD[sst] != "ffffff":
                env += ["-e", f"KPM_SD={SST_SD[sst]}"]
            # --entrypoint: oai-gnb:e2-slicequota carries the gNB entrypoint (drop-in for the testbed gNB)
            cmd = ["docker", "run", "--rm", "--name", name, "--network", self.network, "--entrypoint", "stdbuf", *env,
                   "-v", f"{self.conf}:/conf/flexric.conf:ro", self.image,
                   "-o0", "xapp_kpm_slice", "-c", "/conf/flexric.conf"]
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
            th = threading.Thread(target=parse_stream, args=(p.stdout, sst, self._emit), daemon=True)
            th.start()
            self.procs.append(p); self.threads.append(th); self.names.append(name)
        self.end = time.time() + duration_s
        deadline = time.time() + ready_timeout_s
        while time.time() < deadline:
            with self.lock:
                seen = {s for s, _, ind, _ in self.samples if ind >= 1}
            if seen >= set(self.slices) or all(p.poll() is not None for p in self.procs):
                break
            time.sleep(0.2)
        with self.lock:
            self.ready = sorted({s for s, _, ind, _ in self.samples if ind >= 1})
        return self.ready

    def window(self, t0, t1):
        with self.lock:
            s = list(self.samples)
        return aggregate(s, t0, t1)

    def stop(self, grace_s=8):
        """Let the xApps end on their own (XAPP_DURATION: clean E42 unsubscribe), then force the rest.
        An abrupt stop leaves the nearRT-RIC retrying SCTP sends to the gone xApp, which delays E2 controls."""
        deadline = time.time() + grace_s
        for p in self.procs:
            try:
                p.wait(timeout=max(0.1, deadline - time.time()))
            except subprocess.TimeoutExpired:
                pass
        for n, p in zip(self.names, self.procs):
            if p.poll() is None:
                subprocess.run(["docker", "stop", "-t", "15", n], capture_output=True)   # SIGTERM -> the xApp unsubscribes cleanly
                try:
                    p.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    p.kill()
