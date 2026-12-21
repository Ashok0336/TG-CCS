#!/usr/bin/env python3
"""Where the harness finds the testbed: container names, edge address, service profiles.

All defaults are the live testbed; override with environment variables to target another stack (e.g. the isolated
replica) or another service mapping (e.g. UEs in their 3GPP slices) without editing any script:
  TESTBED_PREFIX   container name prefix of the 5G stack       (default "rfsim5g-"; replica: "rr-")
  OVS_CONTAINER    OVS container (N6 switch)                    (default "ovs")
  ONOS_CONTAINER   ONOS container                               (default "onos")
  EDGE_N6_IP       edge (Ext-DN) address on N6                  (default 192.168.72.135)
  PROFILES_JSON    service profiles file                        (default profiles.json next to this file;
                   with RAN slices: a copy whose src_ip are the UE addresses from the slice pools)
Profiles name UEs with the default prefix ("rfsim5g-oai-nr-ue"); the prefix is substituted on load.
A profile may set "src_ip": "auto" (+ "ue_pool": "12.1.2.0/24"): the address is then read from the UE's tunnel
interface at load time. The SMF does not reuse an address when a UE is recreated without detaching, so fixed
addresses break after UE restarts; testbed_ready.sh checks the address is inside ue_pool.

Python:  import testbed_env as te; te.EDN, te.OVS, te.load_profiles()
Shell:   eval "$(python3 "$HERE/testbed_env.py" sh)"   ->  PFX OVS ONOS DST EDN UPF UE_MC UE_CAM UE_SENS
                                                          IP_MC IP_CAM IP_SENS UES=(ue:ip ...) CONTAINERS=(...)
"""
import ipaddress, json, os, shlex, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_PREFIX = "rfsim5g-"
PREFIX = os.environ.get("TESTBED_PREFIX", DEFAULT_PREFIX)
OVS = os.environ.get("OVS_CONTAINER", "ovs")
ONOS = os.environ.get("ONOS_CONTAINER", "onos")
DST = os.environ.get("EDGE_N6_IP", "192.168.72.135")
PROFILES_PATH = Path(os.environ.get("PROFILES_JSON", str(HERE / "profiles.json")))


def cname(name):
    """container name of a 5G-stack service, e.g. cname("oai-ext-dn")"""
    return PREFIX + name


EDN, UPF = cname("oai-ext-dn"), cname("oai-upf")


def ue_address(ue, iface="oaitun_ue1"):
    """IPv4 address of the UE's PDU session interface ('' if none)."""
    r = subprocess.run(["docker", "exec", ue, "ip", "-4", "-o", "addr", "show", iface], capture_output=True, text=True)
    f = r.stdout.split()
    return f[3].split("/")[0] if r.returncode == 0 and len(f) > 3 else ""


def in_pool(ip, pool):
    try:
        return ipaddress.ip_address(ip) in ipaddress.ip_network(pool)
    except ValueError:
        return False


def load_profiles(path=None):
    d = json.loads(Path(path or PROFILES_PATH).read_text())
    for s in d["services"].values():
        if s["ue"].startswith(DEFAULT_PREFIX):
            s["ue"] = PREFIX + s["ue"][len(DEFAULT_PREFIX):]
        if s.get("src_ip") == "auto":
            s["src_ip"] = ue_address(s["ue"])
    return d


def _sh():
    p = load_profiles()["services"]
    mc, cam, sens = p["motion_control"], p["camera_inspection"], p["process_sensors"]
    v = {"PFX": PREFIX, "OVS": OVS, "ONOS": ONOS, "DST": DST, "EDN": EDN, "UPF": UPF,
         "UE_MC": mc["ue"], "UE_CAM": cam["ue"], "UE_SENS": sens["ue"],
         "IP_MC": mc["src_ip"], "IP_CAM": cam["src_ip"], "IP_SENS": sens["src_ip"]}
    out = [f"{k}={shlex.quote(x)}" for k, x in v.items()]
    out.append("UES=(" + " ".join(shlex.quote(f"{s['ue']}:{s['src_ip']}") for s in (mc, cam, sens)) + ")")
    # expected address pool per UE (slice deployment) - empty when the profile has fixed addresses
    out.append("POOLS=(" + " ".join(shlex.quote(f"{s['ue']}:{s.get('ue_pool', '')}") for s in (mc, cam, sens)) + ")")
    core = [cname(x) for x in ("mysql", "oai-amf", "oai-smf", "oai-upf", "oai-ext-dn")]
    out.append("CONTAINERS=(" + " ".join(core + [ONOS, OVS, cname("oai-gnb"), mc["ue"], cam["ue"], sens["ue"]]) + ")")
    return "\n".join(out)


if __name__ == "__main__":
    if sys.argv[1:] == ["sh"]:
        print(_sh())
    else:
        print(__doc__)
