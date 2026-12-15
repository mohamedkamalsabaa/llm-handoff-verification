"""Estimate instance-level contrasts for the initial and additional SWE-bench issues."""

import os
import sys

import numpy as np
import pandas as pd

os.environ["T0_KIT_RESULTS"] = sys.argv[1] if len(sys.argv) > 1 else "results_kits"
from swe_shared import OUT, boot, hold, ind, lines, load, p, per_task

rng = np.random.default_rng(0)
old, new = load(r"swe_"), load(r"swe2[ab]_")
for nm, d in (("old", old), ("new", new)):
    if len(d):
        d["task_id"] = d["task_id"].astype(str)
p("# Kit SWE extension (prereg-v25)")
p(f"old rows {len(old)}, new rows {len(new)}")
for nm, d in (("old", old), ("new", new)):
    if len(d) and "too_long" in d:
        p(f"{nm}: runs excluded for too_long {int(d.too_long.astype(bool).sum())} of {len(d)}")


def inj(d):
    if not len(d):
        return d
    d = d[d.cond == "inject"]
    return d[~d.too_long.astype(bool)] if "too_long" in d else d


oi, ni = inj(old), inj(new)
for m in ("q7", "l8", "c14"):
    p(
        f"\n== {m}: instances old {oi[oi.m == m].task_id.nunique() if len(oi) else 0}, new {ni[ni.m == m].task_id.nunique() if len(ni) else 0}"
    )
    for a, b in (("A1", "A2"), ("A1", "A3"), ("A1", "A4")):
        do = per_task(oi[oi.m == m], "final_survival", a, b) if len(oi) else pd.Series(dtype=float)
        dn = per_task(ni[ni.m == m], "final_survival", a, b) if len(ni) else pd.Series(dtype=float)
        da = pd.concat([do, dn])
        eo, en, ea = boot(do.values, rng), boot(dn.values, rng), boot(da.values, rng)
        s = ind(do.values, dn.values, rng) if len(do) and len(dn) else (np.nan,) * 3
        p(
            f"  {a}-{b}: old {eo[0]:+5.1f} [{eo[1]:+5.1f},{eo[2]:+5.1f}] n={len(do)} | new {en[0]:+5.1f} [{en[1]:+5.1f},{en[2]:+5.1f}] n={len(dn)} {hold(*en)} | ALL {ea[0]:+5.1f} [{ea[1]:+5.1f},{ea[2]:+5.1f}] n={len(da)} {hold(*ea)} | old-new {s[0]:+5.1f} [{s[1]:+5.1f},{s[2]:+5.1f}]"
        )
if len(old) or len(new):
    al = pd.concat([oi, ni])
    t = al.groupby(["m", "arch"]).final_survival.mean().unstack().mul(100).round(1)
    p("\nfinal survival % (all instances, inject):")
    p(t.to_string())
    allr = pd.concat([old, new])
    q = (
        allr.groupby(["m", "cond", "arch"])[
            [c for c in ("changed", "compiles", "touches_gold", "blocks_failed") if c in allr]
        ]
        .mean()
        .round(3)
    )
    p("\nedit validity (all):")
    p(q.to_string())
ce = load(r"ce_.*_clean")
if len(ce):
    p("\n# ClassEval clean task pass (task_pass mean %, per model x arch, tasks)")
    t = ce.groupby(["m", "arch"]).agg(
        task_pass=("task_pass", lambda x: round(x.astype(float).mean() * 100, 1)),
        tasks=("task_id", "nunique"),
        runs=("task_id", "size"),
    )
    p(t.to_string())
open(os.path.join(OUT, "swe2_readout.txt"), "w").write("\n".join(lines))
