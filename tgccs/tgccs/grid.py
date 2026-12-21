#!/usr/bin/env python3
"""Does the coarse action catalogue limit the results? (paper Sec. 7, action-grid sensitivity)

  python -m tgccs.grid <results_r3_ran.csv> <results_r3_ran_grid.csv> [--out grid.md]

campaign_r3_ran_grid.json measures finer levels of the RAN knobs (tgccs.actions.RAN_GRID_CATALOGUE) on the test
workloads. Per workload (mean over repetitions), with the reference production cost J:
  catalogue loss = min J over the catalogue actions - min J over catalogue + grid actions  (>= 0)
A small loss means that regret measured against the catalogue's best action is close to regret against the best
action of the finer action space, i.e. the conclusions do not depend on the granularity of the catalogue.
"""
import argparse, statistics as st
from collections import defaultdict

from .actions import CATALOGUE, RAN_GRID_CATALOGUE, enable_ran_actions
from .config import Params
from .data import load_rows, build_units


def catalogue_loss(rows, p, catalogue, grid):
    """{workload label: (best catalogue action, J_cat, best overall action, J_all)} from mean outcomes."""
    acc = defaultdict(lambda: defaultdict(list))
    for (w, _), u in build_units(rows).items():
        for a, o in u.items():
            if a in catalogue or a in grid:
                f = (catalogue.get(a) or grid.get(a)).cam_rate_factor
                acc[w][a].append(o.cost(p, f))
    out = {}
    for w, by in acc.items():
        J = {a: st.mean(v) for a, v in by.items()}
        cat = {a: j for a, j in J.items() if a in catalogue}
        if not cat or not any(a in grid for a in J):
            continue
        bc = min(cat, key=cat.get); ba = min(J, key=J.get)
        out[w.label()] = (bc, cat[bc], ba, J[ba])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", nargs="+"); ap.add_argument("--out")
    a = ap.parse_args()
    enable_ran_actions()
    p = Params()
    res = catalogue_loss(load_rows(a.csv), p, dict(CATALOGUE), RAN_GRID_CATALOGUE)
    L = ["| workload | best catalogue action | J | best action incl. finer grid | J | catalogue loss |", "|---|---|---|---|---|---|"]
    for wl, (bc, jc, ba, ja) in sorted(res.items()):
        L.append(f"| {wl} | {bc} | {jc:.3f} | {ba} | {ja:.3f} | {jc - ja:.3f} |")
    if res:
        losses = [jc - ja for (_, jc, _, ja) in res.values()]
        L.append(f"\nmean catalogue loss {st.mean(losses):.3f}, max {max(losses):.3f} over {len(res)} workloads "
                 f"(compare with the regret differences between methods)")
    text = "# Action-grid sensitivity\n\n" + "\n".join(L)
    print(text)
    if a.out:
        open(a.out, "w").write(text + "\n")


if __name__ == "__main__":
    main()
