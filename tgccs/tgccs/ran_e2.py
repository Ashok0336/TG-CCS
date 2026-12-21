"""RanActuator for TG-CCS: per-slice PRB quota (3GPP TS 28.541 RRMPolicyRatio) and per-slice proactive UL
grant on the OAI gNB over O-RAN E2. Drop-in replacement for the stub in tgccs/tgccs/actuators.py
(stdlib only; no other TG-CCS import needed).

Path: RanActuator --UDP--> slice-ctrl xApp server (xapp_slice_quota, SQ_SERVER_PORT=7000)
      --E42/E2 (FlexRIC SLICE SM)--> gNB ran_func_slice.c --> nr_slice_quota.c --> pf_dl / pf_ul.
The gNB resolves each UE's slice from the S-NSSAI of its DRB (no RNTI mapping).

RAN part of an action (catalogue field `ran`, and the campaign action key "ran"):
    ran = ((sst, direction, min, max, ded), ...)                         # quota only
    ran = ((sst, direction, min, max, ded, grant_period_slots, grant_prb), ...)   # + proactive UL grant
  sst        1 (eMBB, camera), 2 (URLLC, motion control), 3 (mMTC, sensors); SD per SST in SST_SD
  direction  "dl" | "ul" | "both"
  min/max/ded  RRMPolicyRatio in % of the carrier PRBs (integers 0..100, ded <= max, min <= max)
  grant_period_slots / grant_prb  (UL only) schedule a grant to every UE of the slice if it was not
             scheduled for this many slots (10 = one 5 ms TDD period at 30 kHz), of this many PRBs;
             0 = gNB default (ulsch_max_frame_inactivity = 10 frames, min_grant_prb = 5)
  JSON (campaign config) uses lists instead of tuples.

Every call returns the wall-clock seconds it took (actuation latency), like the other actuators.
apply() and set_quota() verify that the gNB echoes the installed policy (slice indication) before
returning; a mismatch raises RanError.
"""
import json, os, socket, time

# SST -> SD (hex) as configured in the CN (mini_nonrf_config.yaml snssais) and in the gNB snssaiList.
# The E2 slice id is the SST itself.
SST_SD = {1: "ffffff", 2: "112233", 3: "334455"}
DEFAULT_ADDR = os.environ.get("TGCCS_RAN_XAPP", "192.168.71.171:7000")
DIRS = ("dl", "ul")


class RanError(RuntimeError):
    pass


def _pct(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or x != int(x) or not 0 <= x <= 100:
        raise ValueError(f"{name} must be an integer percentage 0..100, got {x!r}")
    return int(x)


def normalize(ran):
    """((sst, dir, min, max, ded[, per, prb]), ...) -> {dir: {sst: (min, max, ded, per, prb)}};
    validates every field. Lists (JSON) are accepted."""
    out = {d: {} for d in DIRS}
    for item in ran or ():
        if len(item) not in (5, 7):
            raise ValueError(f"RAN item needs 5 or 7 fields (sst, dir, min, max, ded[, per, prb]): {item!r}")
        sst, d, mn, mx, de = item[:5]
        per, prb = (item[5], item[6]) if len(item) == 7 else (0, 0)
        if sst not in SST_SD:
            raise ValueError(f"unknown SST {sst!r} (known {sorted(SST_SD)})")
        if d not in ("dl", "ul", "both"):
            raise ValueError(f"direction must be dl|ul|both, got {d!r}")
        mn, mx, de = _pct(mn, "min"), _pct(mx, "max"), _pct(de, "ded")
        if mn > mx or de > mx:
            raise ValueError(f"need min <= max and ded <= max: {item!r}")
        if not (isinstance(per, int) and 0 <= per <= 10240 and isinstance(prb, int) and 0 <= prb <= 275):
            raise ValueError(f"grant_period_slots 0..10240 and grant_prb 0..275 (integers): {item!r}")
        for dd in (DIRS if d == "both" else (d,)):
            if dd in out and sst in out[dd]:
                raise ValueError(f"SST {sst} given twice for {dd}")
            out[dd][sst] = (mn, mx, de, per if dd == "ul" else 0, prb if dd == "ul" else 0)
    return out


def _policy(sst, p):
    """xApp/gNB policy string for one slice: <id>:<min>,<max>,<ded>,<sst>,<sd>,<per>,<prb>"""
    return f"{sst}:{p[0]},{p[1]},{p[2]},{sst},{SST_SD[sst]},{p[3]},{p[4]}"


class RanActuator:
    """Per-slice PRB quota + proactive UL grant over E2 (see module doc)."""

    def __init__(self, xapp_cmd=None, dry_run=False, timeout=5.0, retries=2, verify=True, ctrl_timeout=15.0):
        # xapp_cmd: "host:port" of the slice-ctrl xApp server (default $TGCCS_RAN_XAPP or 192.168.71.171:7000)
        host, port = (xapp_cmd or DEFAULT_ADDR).rsplit(":", 1)
        self.addr, self.dry_run = (host, int(port)), dry_run
        self.timeout, self.retries, self.verify = timeout, retries, verify
        # E2 control is synchronous in the xApp and FlexRIC queues it behind subscription set-up: allow longer
        self.ctrl_timeout = ctrl_timeout
        self.xapp_cmd = f"{host}:{port}"
        self._want = {d: {} for d in DIRS}      # policies installed in the gNB: {dir: {sst: policy tuple}}
        self._synced = dry_run

    # ---- transport -------------------------------------------------------------------------------
    def _cmd(self, cmd):
        # only read-only commands are re-sent on timeout; a re-sent set/del would be queued behind the
        # first one in the server (E2 control is synchronous there) and only add latency
        last = None
        read_only = cmd.split(" ", 1)[0] in ("get", "ping")
        tries = self.retries + 1 if read_only else 1
        for _ in range(tries):
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.settimeout(self.timeout if read_only else self.ctrl_timeout)
                try:
                    s.sendto(cmd.encode(), self.addr)
                    return s.recvfrom(16384)[0].decode()
                except socket.timeout as e:
                    last = e
        raise RanError(f"no reply from slice-ctrl xApp at {self.xapp_cmd} for '{cmd}' ({last})")

    def _ok(self, cmd):
        r = self._cmd(cmd)
        if r != "ok":
            raise RanError(f"'{cmd}' -> {r}")

    # ---- observation -----------------------------------------------------------------------------
    def ping(self):
        if self.dry_run:
            return True
        try:
            return self._cmd("ping") == "pong"
        except RanError:
            return False

    def state(self):
        """latest E2 slice indication: {"dl": [{"id", "label"}], "ul": [...], "ues": [{"rnti", "dl", "ul"}]}
        (label = rrm:min,max,ded,sst,sd,per,prb as installed in the gNB)"""
        if self.dry_run:
            return {"dl": [], "ul": [], "ues": []}
        return json.loads(self._cmd("get"))

    def ue_slices(self):
        """rnti -> (dl SST, ul SST) resolved by the gNB from each UE's S-NSSAI; -1 = no policy for its slice"""
        return {u["rnti"]: (u["dl"], u["ul"]) for u in self.state().get("ues", [])}

    def sync(self):
        """load the policies currently installed in the gNB (e.g. set by an earlier run), so that
        set_quota / set_ul_grant modify them instead of replacing them"""
        want = {d: {} for d in DIRS}
        for d in DIRS:
            for s in self.state().get(d, []):
                f = s["label"][4:].split(",")          # rrm:min,max,ded,sst,sd,per,prb
                want[d][int(s["id"])] = (int(f[0]), int(f[1]), int(f[2]), int(f[5]), int(f[6]))
        self._want, self._synced = want, True
        return want

    # ---- actuation (each returns wall-clock seconds) ---------------------------------------------
    def _push(self, want):
        """make the gNB's policies equal to `want` ({dir: {sst: policy}}): delete stale ids, set the rest
        (set is add-or-modify, so there is no moment without the other slices' policies)"""
        cur = self.state()
        for d in DIRS:
            have = {s["id"] for s in cur.get(d, [])}
            stale = sorted(have - set(want[d]))
            if stale:
                self._ok(f"del {d} {','.join(map(str, stale))}")
            if want[d]:
                self._ok(f"set {d} {';'.join(_policy(sst, p) for sst, p in sorted(want[d].items()))}")
        if self.verify:
            self._check(want)
        self._want = {d: dict(want[d]) for d in DIRS}
        self._synced = True

    def _check(self, want, wait_s=1.5):
        deadline = time.time() + wait_s
        while True:
            cur = self.state()
            bad = []
            for d in DIRS:
                got = {s["id"]: s["label"] for s in cur.get(d, [])}
                exp = {sst: "rrm:" + _policy(sst, p).split(":", 1)[1] for sst, p in want[d].items()}
                if got != exp:
                    bad.append(f"{d}: want {exp} got {got}")
            if not bad:
                return
            if time.time() > deadline:
                raise RanError("gNB did not confirm the RAN policy: " + "; ".join(bad))
            time.sleep(0.05)  # slice indications come every 10 ms

    def set_quota(self, sst, min_ratio, max_ratio, dedicated_ratio=0, direction="both"):
        """RRMPolicyRatio for one slice in DL, UL or both; keeps the slice's UL grant setting and the
        other slices' policies."""
        t0 = time.time()
        upd = normalize([(sst, direction, min_ratio, max_ratio, dedicated_ratio)])
        if not self._synced:
            self.sync()
        want = {d: dict(self._want[d]) for d in DIRS}
        for d in DIRS:
            if sst in upd[d]:
                old = want[d].get(sst, (0, 100, 0, 0, 0))
                want[d][sst] = upd[d][sst][:3] + old[3:]
        if not self.dry_run:
            self._push(want)
        else:
            self._want = want
        return time.time() - t0

    def set_ul_grant(self, sst, period_slots, prb=0):
        """proactive UL grant for the UEs of one slice (keeps its UL quota); period_slots=0 -> gNB default"""
        t0 = time.time()
        normalize([(sst, "ul", 0, 100, 0, period_slots, prb)])     # validation only
        if not self._synced:
            self.sync()
        want = {d: dict(self._want[d]) for d in DIRS}
        old = want["ul"].get(sst, (0, 100, 0, 0, 0))
        want["ul"][sst] = old[:3] + (period_slots, prb)
        if not self.dry_run:
            self._push(want)
        else:
            self._want = want
        return time.time() - t0

    def apply(self, ran):
        """install exactly the RAN part of an action (absolute, like the N6 part: slices not listed get
        no policy); ran=None/() -> clear()."""
        t0 = time.time()
        want = normalize(ran)
        if not self.dry_run:
            self._push(want)
        else:
            self._want = want
        return time.time() - t0

    def clear(self):
        """remove every slice policy in DL and UL (stock PF scheduler, gNB-default UL grants)"""
        t0 = time.time()
        if not self.dry_run:
            cur = self.state()
            for d in DIRS:
                ids = [s["id"] for s in cur.get(d, [])]
                if ids:
                    self._ok(f"del {d} {','.join(map(str, ids))}")
            if self.verify:
                self._check({d: {} for d in DIRS})
        self._want = {d: {} for d in DIRS}
        return time.time() - t0

    restore = clear
