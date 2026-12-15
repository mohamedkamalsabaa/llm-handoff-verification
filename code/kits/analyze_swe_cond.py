"""Describe survival among pairs in which both configurations edited the file.

Editing occurs after treatment assignment. This subset supports a descriptive comparison only.
"""

import os

import numpy as np
import pandas as pd
from swe_shared import OUT as out_dir
from swe_shared import boot, hold, load

rng = np.random.default_rng(1)
old, new = load(r"swe_"), load(r"swe2[ab]_")
d = pd.concat([old, new], ignore_index=True)
d["task_id"] = d.task_id.astype(str)
d = d[d.cond == "inject"]
d["changed"] = d.changed.astype(str).str.lower().isin(["true", "1", "1.0"])
d["final_survival"] = d.final_survival.astype(float)
OUT = []


def P(s):
    print(s)
    OUT.append(s)


P("# SWE, conditional on an edit being made (inject runs, 129 instances)")
P("share changed / survival among changed (%), per model x arch")
t = d.groupby(["m", "arch"]).agg(changed=("changed", "mean"), surv_all=("final_survival", "mean"))
t["surv_if_changed"] = d[d.changed].groupby(["m", "arch"]).final_survival.mean()
P((t * 100).round(1).to_string())
P(
    "\npaired contrasts on instance x claim pairs where BOTH archs changed the file (pp, bootstrap over instances)"
)
for m in ("q7", "c14", "l8"):
    x = d[d.m == m]
    for a, b in (("A1", "A2"), ("A1", "A3"), ("A1", "A4")):
        g = x[x.arch.isin([a, b])].pivot_table(
            index=["task_id", "claim_type"],
            columns="arch",
            values=["final_survival", "changed"],
            aggfunc="mean",
        )
        g = g[(g[("changed", a)] > 0) & (g[("changed", b)] > 0)]
        diff = (g[("final_survival", a)] - g[("final_survival", b)]).groupby(level=0).mean()
        e = boot(diff.values, rng)
        P(
            f"  {m} {a}-{b}: {e[0]:+5.1f} [{e[1]:+5.1f}, {e[2]:+5.1f}]  instances={len(diff)} pairs={len(g)} {hold(*e)}"
        )
open(os.path.join(out_dir, "swe_conditional.txt"), "w").write("\n".join(OUT))
