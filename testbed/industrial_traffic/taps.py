#!/usr/bin/env python3
"""Start and collect the four segment-telemetry taps (UE, N3, N6, E) around one run.

  import taps
  h = taps.start(tag, seconds)        # before the generators start
  ...run...
  files = taps.collect(h, outdir)     # after the run; returns {"UE": path, "N3": ..., "N6": ..., "E": ...}

Tap points (Section 3.2 of the paper):
  UE  each UE's tunnel interface oaitun_ue1, outgoing   (three UE files merged into one)
  N3  UPF eth0, incoming GTP-U from the gNB              (--gtp)
  N6  UPF n6ovs0, outgoing toward the SDN switch
  E   Ext-DN (edge server) dn0, incoming
"""
import json, subprocess, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
import sys
sys.path.insert(0, str(HERE))
import testbed_env as te          # container names / profiles (env-overridable)
UPF, EDN = te.UPF, te.EDN
UES = [s["ue"] for s in te.load_profiles()["services"].values()]
POINTS = (
    [("UE", ue, "oaitun_ue1", "--dir out") for ue in UES]
    + [("N3", UPF, "eth0", "--gtp --dir in"), ("N6", UPF, "n6ovs0", "--dir out"), ("E", EDN, "dn0", "--dir in")]
)

def _sh(cmd, timeout=60):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)

def deploy():
    for c in sorted({c for _, c, _, _ in POINTS}):
        _sh(f"docker cp {HERE / 'telem_capture.py'} {c}:/tmp/telem_capture.py")

def start(tag, seconds):
    """Launch every tap detached; returns a handle for collect()."""
    handle = []
    for point, c, iface, flags in POINTS:
        remote = f"/tmp/telem_{tag}_{point}_{c}.jsonl"
        _sh(f"docker exec -d {c} python3 /tmp/telem_capture.py {iface} {point} {seconds} {remote} {flags}")
        handle.append((point, c, remote))
    time.sleep(0.5)  # sockets bound before traffic starts
    return {"tag": tag, "taps": handle, "end": time.time() + seconds}

def collect(handle, outdir):
    """Wait for the taps to finish, copy their files, merge the UE files; returns paths per point."""
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    time.sleep(max(0.0, handle["end"] - time.time()) + 1.5)
    parts = {}
    for point, c, remote in handle["taps"]:
        local = outdir / Path(remote).name
        r = _sh(f"docker cp {c}:{remote} {local}")
        _sh(f"docker exec {c} rm -f {remote}")
        if r.returncode == 0:
            parts.setdefault(point, []).append(local)
    files = {}
    for point, paths in parts.items():
        if len(paths) == 1:
            files[point] = str(paths[0])
            continue
        merged = outdir / f"telem_{handle['tag']}_{point}.jsonl"
        with merged.open("w") as out:
            out.write(json.dumps({"point": point, "merged_from": [p.name for p in paths]}) + "\n")
            for p in paths:
                with p.open() as f:
                    f.readline()
                    for line in f:
                        out.write(line)
                p.unlink()
        files[point] = str(merged)
    return files
