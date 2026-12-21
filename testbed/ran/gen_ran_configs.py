#!/usr/bin/env python3
"""Generate the RAN deployment configs from ue_slices.yaml (single source of truth).

  gen_ran_configs.py [--testbed DIR]      DIR = ci-scripts/yaml_files/5g_rfsimulator (default: the parent dir)

READS (never writes) the live testbed files:
  DIR/docker-compose.yaml, DIR/mini_nonrf_config.yaml, DIR/oai_db.sql, DIR/../../conf_files/gnb.sa.band78.106prb.rfsim.yaml
WRITES ran/gen/:
  gnb.ran.yaml                   gNB config + snssaiList from `slices` + e2_agent (RIC)
  cn_config.ran.yaml, .diff      CN config with SMF local_subscription_infos for the service UEs (others kept)
  flexric.conf                   nearRT-RIC / xApp config
  docker-compose.ran.override.yaml  overlay: gNB/UE images, UE slice options, start-up policies, RIC + xApp
  services_ran.json              per service: UE, slice, expected UE address pool, KPI targets (for TG-CCS)
"""
import argparse, difflib, json, re, sys
from pathlib import Path
import yaml

HERE = Path(__file__).resolve().parent


def die(msg):
    sys.exit(f"gen_ran_configs: {msg}")


def policy_env(pols, slices):
    """{slice: {min,max,ded,ul_grant_period_slots,ul_grant_prb}} -> "sst:min,max,ded,sst,sd,per,prb;..." """
    items = []
    for name, p in (pols or {}).items():
        s = slices[name]
        mn, mx, de = int(p.get("min", 0)), int(p.get("max", 100)), int(p.get("ded", 0))
        if not (0 <= mn <= mx <= 100 and de <= mx):
            die(f"bad start-up policy for {name}: {p}")
        items.append(f"{s['sst']}:{mn},{mx},{de},{s['sst']},{s['sd']},"
                     f"{int(p.get('ul_grant_period_slots', 0))},{int(p.get('ul_grant_prb', 0))}")
    return ";".join(items)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--testbed", default=str(HERE.parent))
    a = ap.parse_args()
    tb = Path(a.testbed).resolve()
    cfg = yaml.safe_load((HERE / "ue_slices.yaml").read_text())
    slices, ues, rc = cfg["slices"], cfg["ues"], cfg["ran_control"]
    out = HERE / "gen"
    out.mkdir(exist_ok=True)

    compose = yaml.safe_load((tb / "docker-compose.yaml").read_text())
    cn_src = (tb / "mini_nonrf_config.yaml").read_text()
    cn = yaml.safe_load(cn_src)
    db = (tb / "oai_db.sql").read_text()
    gnb_src_path = (tb / "../../conf_files/gnb.sa.band78.106prb.rfsim.yaml").resolve()
    gnb_src = gnb_src_path.read_text()

    # ---- consistency checks against the live testbed -------------------------------------------
    cn_snssai = {(int(s["sst"]), str(s.get("sd", "FFFFFF")).lower()) for s in cn["snssais"]}
    cn_dnns = {d["dnn"] for d in cn["dnns"]}
    for name, s in slices.items():
        if (int(s["sst"]), s["sd"].lower()) not in cn_snssai:
            die(f"slice {name} (SST {s['sst']} SD {s['sd']}) is not in the CN snssais")
        if s["dnn"] not in cn_dnns:
            die(f"slice {name}: DNN {s['dnn']} is not in the CN dnns")
    for svc, u in ues.items():
        if u["slice"] not in slices:
            die(f"{svc}: unknown slice {u['slice']}")
        if u["compose_service"] not in compose["services"]:
            die(f"{svc}: compose service {u['compose_service']} not in docker-compose.yaml")
        if compose["services"][u["compose_service"]].get("container_name") != u["container"]:
            die(f"{svc}: container name mismatch")
        if f"'{u['imsi']}'" not in db:
            die(f"{svc}: IMSI {u['imsi']} not in oai_db.sql users")
        opts = compose["services"][u["compose_service"]]["environment"]["USE_ADDITIONAL_OPTIONS"]
        if f"--uicc0.imsi {u['imsi']}" not in opts:
            die(f"{svc}: compose starts {u['compose_service']} with a different IMSI")

    # ---- gNB config: snssaiList from slices + e2_agent ----------------------------------------------
    m = re.search(r"(\n(\s+)snssaiList:\n)((?:\2  .*\n)+)", gnb_src)
    if not m:
        die("snssaiList not found in the gNB config")
    ind = m.group(2) + "  "
    lst = "".join(f"{ind}- sst: {s['sst']}\n{ind}  sd: 0x{s['sd'].lower()}\n"
                  for s in sorted(slices.values(), key=lambda s: s["sst"]))
    gnb = gnb_src[:m.start(3)] + lst + gnb_src[m.end(3):]
    if "e2_agent" in gnb:
        die("the live gNB config already has an e2_agent section")
    gnb += f'\ne2_agent:\n  near_ric_ip_addr: "{rc["ric_ip"]}"\n  sm_dir: "/usr/local/lib/flexric/"\n'
    (out / "gnb.ran.yaml").write_text(gnb)

    # ---- CN config: SMF local_subscription_infos (YAML anchors kept: text edit of that block only) ---
    anchors = {}
    for am in re.finditer(r"- &(\w+)\n\s+sst: (\d+)\n\s+sd: \"?([0-9A-Fa-f]+)\"?", cn_src):
        anchors[(int(am.group(2)), am.group(3).lower())] = am.group(1)
    bm = re.search(r"\n  local_subscription_infos:\n(.*?)(?=\n\S|\nupf:)", cn_src, re.S)
    if not bm:
        die("smf.local_subscription_infos not found")
    entries = re.findall(r"(    - supi: imsi-(\d+)\n(?:      .*\n|        .*\n|\s*\n)*)", bm.group(1) + "\n")
    keep = {imsi: txt.rstrip() + "\n" for txt, imsi in entries}
    for svc, u in ues.items():
        s = slices[u["slice"]]
        anchor = anchors.get((int(s["sst"]), s["sd"].lower()))
        if not anchor:
            die(f"no YAML anchor for SST {s['sst']} SD {s['sd']} in the CN config")
        q = u["qos"]
        keep[u["imsi"]] = (f"    - supi: imsi-{u['imsi']}            # {svc}\n"
                           f"      single_nssai: *{anchor}\n      dnn: \"{s['dnn']}\"\n      qos_profile:\n"
                           f"        5qi: {q['5qi']}\n        session_ambr_ul: \"{q['session_ambr_ul']}\"\n"
                           f"        session_ambr_dl: \"{q['session_ambr_dl']}\"\n")
    block = "\n".join(keep[k] for k in sorted(keep)) + "\n"
    cn_new = cn_src[:bm.start(1)] + block + cn_src[bm.end(1):]
    chk = yaml.safe_load(cn_new)["smf"]["local_subscription_infos"]
    for svc, u in ues.items():
        e = next(x for x in chk if x["supi"] == f"imsi-{u['imsi']}")
        assert e["single_nssai"]["sst"] == slices[u["slice"]]["sst"] and e["dnn"] == slices[u["slice"]]["dnn"]
    (out / "cn_config.ran.yaml").write_text(cn_new)
    (out / "cn_config.diff").write_text("".join(difflib.unified_diff(
        cn_src.splitlines(True), cn_new.splitlines(True), "mini_nonrf_config.yaml (live)", "gen/cn_config.ran.yaml")))

    # ---- RIC config --------------------------------------------------------------------------------
    (out / "flexric.conf").write_text(f"[NEAR-RIC]\nNEAR_RIC_IP = {rc['ric_ip']}\n\n[XAPP]\nDB_DIR = /tmp/\n")

    # ---- compose overlay ---------------------------------------------------------------------------
    pol = cfg.get("ran_startup_policies") or {}
    ov = {"services": {
        "oai-gnb": {
            "image": rc["image_gnb"],
            "environment": {"NR_SLICE_QUOTA_DL": policy_env(pol.get("dl"), slices),
                            "NR_SLICE_QUOTA_UL": policy_env(pol.get("ul"), slices)},
            "volumes": [f"{out / 'gnb.ran.yaml'}:/opt/oai-gnb/etc/gnb.yaml:ro"],
            "depends_on": ["nearRT-RIC"]},
        "nearRT-RIC": {
            "container_name": "rfsim5g-nearrt-ric", "image": rc["image_gnb"], "entrypoint": ["/tini", "--"],
            "command": ["stdbuf", "-o0", "nearRT-RIC", "-c", "/conf/flexric.conf"],
            "volumes": [f"{out / 'flexric.conf'}:/conf/flexric.conf:ro"],
            "networks": {"public_net": {"ipv4_address": rc["ric_ip"]}}},
        "slice-ctrl": {
            "container_name": "rfsim5g-slice-ctrl", "image": rc["image_gnb"], "entrypoint": ["/tini", "--"],
            "command": ["stdbuf", "-o0", "xapp_slice_quota", "-c", "/conf/flexric.conf"],
            # SQ_KPM: per-slice E2SM-KPM subscriptions kept for the xApp's lifetime (TG-CCS reads them: --ran-kpm)
            "environment": {"SQ_SERVER_PORT": str(rc["xapp_port"]),
                            "SQ_KPM": ";".join(f"{s['sst']},{s['sd'].lower()}"
                                               for s in sorted(slices.values(), key=lambda s: s["sst"]))},
            "volumes": [f"{out / 'flexric.conf'}:/conf/flexric.conf:ro"],
            "depends_on": ["nearRT-RIC", "oai-gnb"],
            "networks": {"public_net": {"ipv4_address": rc["xapp_ip"]}}},
    }}
    for svc, u in ues.items():
        s = slices[u["slice"]]
        opts = compose["services"][u["compose_service"]]["environment"]["USE_ADDITIONAL_OPTIONS"]
        sl = f"--uicc0.nssai_sst {s['sst']}"
        if s["sd"].lower() != "ffffff":
            sl += f" --uicc0.nssai_sd {int(s['sd'], 16)}"
        sl += f" --uicc0.dnn {s['dnn']}"
        opts = opts.replace(f"--uicc0.imsi {u['imsi']}", f"--uicc0.imsi {u['imsi']} {sl}", 1)
        ov["services"][u["compose_service"]] = {"image": rc["image_ue"], "environment": {"USE_ADDITIONAL_OPTIONS": opts}}
    for svc in rc.get("other_ues", []):           # deploy restarts them with the gNB: they need the matching image
        ov["services"][svc] = {"image": rc["image_ue"]}
    (out / "docker-compose.ran.override.yaml").write_text(
        "# GENERATED by gen_ran_configs.py from ue_slices.yaml - do not edit; use only via deploy_ran.sh\n"
        + yaml.safe_dump(ov, sort_keys=False, width=250))

    # ---- service table for TG-CCS / harness ----------------------------------------------------------
    svc_tab = {svc: {"ue": u["container"], "imsi": u["imsi"], "slice": u["slice"], "sst": slices[u["slice"]]["sst"],
                     "sd": slices[u["slice"]]["sd"], "dnn": slices[u["slice"]]["dnn"],
                     "ue_pool": slices[u["slice"]]["ue_pool"], "qos": u["qos"], **u["kpi"]}
               for svc, u in ues.items()}
    (out / "services_ran.json").write_text(json.dumps({
        "_comment": "generated from ran/ue_slices.yaml; src_ip of each UE is assigned by the SMF from ue_pool",
        "ran_xapp": f"{rc['xapp_ip']}:{rc['xapp_port']}", "services": svc_tab}, indent=1))
    print(f"generated in {out}:", ", ".join(sorted(p.name for p in out.iterdir())))


if __name__ == "__main__":
    main()
