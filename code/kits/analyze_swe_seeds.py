"""Compare SWE-bench estimates across recorded seeds and their pooled sample.

Aggregate within issue before comparing the paired configurations.
"""

import os

import numpy as np
import pandas as pd
from swe_shared import OUT as out_dir
from swe_shared import boot, hold, load, per_task

rng = np.random.default_rng(27)
OUT = []


def P(s):
    print(s)
    OUT.append(s)


s0 = pd.concat([load(r"swe_"), load(r"swe2[ab]_")], ignore_index=True)
s1 = load(r"swe3[oab]_")
for d in (s0, s1):
    d["task_id"] = d.task_id.astype(str)


def inj(d):
    d = d[d.cond == "inject"]
    return d[~d.too_long.astype(bool)] if "too_long" in d else d


s0, s1 = inj(s0), inj(s1)
s0["sd"] = 0
s1["sd"] = 1
al = pd.concat([s0, s1], ignore_index=True)
P("# SWE seeds 0+1 (prereg-v27 A)")
P("instances per model x seed: " + str(al.groupby(["m", "sd"]).task_id.nunique().to_dict()))
for m in ("q7", "c14", "l8"):
    P(f"\n== {m}")
    for a, b in (("A1", "A2"), ("A1", "A3"), ("A1", "A4")):
        e1 = boot(per_task(s1[s1.m == m], "final_survival", a, b).values, rng)
        both = al[(al.m == m) & al.task_id.isin(s1[s1.m == m].task_id.unique())]
        e2 = boot(per_task(both, "final_survival", a, b).values, rng)
        eall = boot(per_task(al[al.m == m], "final_survival", a, b).values, rng)
        P(
            f"  {a}-{b}: seed1 {e1[0]:+5.1f} [{e1[1]:+5.1f},{e1[2]:+5.1f}] {hold(*e1):5s} | s0+s1 on seed-1 instances {e2[0]:+5.1f} [{e2[1]:+5.1f},{e2[2]:+5.1f}] {hold(*e2):5s} | all instances (s0+s1 where present) {eall[0]:+5.1f} [{eall[1]:+5.1f},{eall[2]:+5.1f}] n={al[al.m == m].task_id.nunique()} {hold(*eall)}"
        )
P("\n== seed agreement: survival seed1 - seed0 per arch (instances with both seeds)")
for m in ("q7", "c14", "l8"):
    x = al[al.m == m]
    ids = set(s1[s1.m == m].task_id)
    row = []
    for a in ("A1", "A2", "A3", "A4"):
        g = (
            x[(x.arch == a) & x.task_id.isin(ids)]
            .groupby(["task_id", "sd"])
            .final_survival.mean()
            .unstack()
            .dropna()
        )
        e = boot((g[1] - g[0]).values, rng)
        row.append(f"{a} {e[0]:+5.1f} [{e[1]:+5.1f},{e[2]:+5.1f}]")
    P(f"  {m}: " + " | ".join(row))
P("\nsurvival % by seed (all instances present):")
P(al.groupby(["m", "sd", "arch"]).final_survival.mean().unstack().mul(100).round(1).to_string())
open(os.path.join(out_dir, "swe_seeds.txt"), "w").write("\n".join(OUT))
